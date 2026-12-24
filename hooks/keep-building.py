#!/usr/bin/env python3
"""Сторож непрерывности автономной стройки FURCA.

Ставится глобально на событие Stop и решает ровно один вопрос: имеет ли право
сессия закончить ход прямо сейчас. Если в проекте идёт стройка и в графе есть
работа, которую можно взять, — ход не отдаётся владельцу, а диспетчер получает
указание продолжать.

Зачем это существует. Ход в Claude Code заканчивается, как только модель выдаёт
текст без вызова инструмента; управление уходит владельцу, и стройка стоит,
пока он не напишет. Раньше её непрерывность держалась на побочном эффекте
харнесса — пробуждении сессии по завершении фонового агента, — и рвалась ровно
в стыке между волнами, где живых фоновых задач нет. Написать в скилле «не
останавливайся» недостаточно: система дважды ловила себя на том, что правило,
записанное прозой, не выполняется ни разу (модель роли агента, дробление на
исполнителя). Поэтому непрерывность сделана механизмом, который не зависит от
того, что диспетчер вспомнил.

Три вещи, которые сторож обязан делать безошибочно:

1. **Молчать везде, кроме активной стройки.** Он стоит глобально и срабатывает в
   каждой сессии на каждой машине, где установлен. Нет маркера стройки — выход
   без единого решения.
2. **Не мешать, когда стройка и так продолжится.** Живой фоновый агент разбудит
   сессию сам; удерживать ход в это время — гонять диспетчера вхолостую.
3. **Отпускать, когда стройка не движется.** Удержание без прогресса жжёт лимит
   запросов и прячет остановку от владельца, вместо того чтобы её показать.

Коды возврата — контракт харнесса: `2` удерживает ход и отдаёт модели текст из
stderr, `0` отпускает. Любой сбой внутри сторожа обязан быть отпуском: сломанный
сторож не должен превращаться в заклинившую сессию.
"""

import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Сколько ходов подряд сторож удерживает стройку, которая не сдвинулась. Движение
# — это изменение состояния проекта, а не сам факт хода: диспетчер может честно
# ответить текстом и не сделать ничего, и ловить надо именно это. Порог не ноль,
# потому что один холостой ход — норма (диспетчер осмотрелся и пошёл работать), а
# три подряд означают, что он буксует и указание продолжать ему не помогает.
MAX_IDLE_HOLDS = 3

# Файлы состояния стройки: всё, что диспетчер пишет и что после обрыва должно
# остаться. Список закрытый сознательно — код и доки продукта коммитят блоки по
# своим правилам, и подмешивать их сюда значило бы гнать диспетчера коммитить
# чужую работу.
STATE_FILES = (
    "tasks.md",
    "progress.md",
    "docs/furca/decisions.md",
    "docs/furca/questions.md",
)

# Сколько ходов подряд состояние может лежать незакоммиченным, прежде чем сторож
# потребует коммит. Единица — ход, а не минута: ход и есть единица работы, а
# время само по себе не отличает работу от простоя (см. докстринг fingerprint).
# Два — это «записал и пошёл дальше, не закоммитив»: первый ход прощается, чтобы
# не дёргать диспетчера посреди записи, второй уже считается забытым коммитом.
MAX_DIRTY_HOLDS = 2

# Потолки удержаний. Каждое удержание — это лишний ход модели с полным контекстом
# сессии, то есть настоящие деньги и настоящий лимит запросов. Поэтому у сторожа
# два независимых предела, и оба намеренно тесные: легитимной стройке они не
# мешают (между волнами хватает одного-двух удержаний), а любой сбой делают
# ограниченным по стоимости, а не бесконечным.
#
# Часовой предел ловит быстрый цикл: что-то заклинило прямо сейчас.
MAX_HOLDS_PER_HOUR = 12

# Доля порога автокомпакта, на которой стройка обязана записать состояние. Компакт
# — не потеря: у FURCA всё состояние в файлах, и диспетчер восстанавливает картину
# шагом 1. Опасно другое — компакт, пришедший в середине приёмки, когда результат
# прогона уже получен, а в tasks.md ещё ничего не записано: после него результата
# нет ни в контексте, ни в файле, и блок принимают заново. Поэтому за десятую долю
# до порога ход удерживается один раз — ровно ради записи.
COMPACT_PREP_SHARE = 0.9

# Ниже этой доли порога считается, что компакт уже прошёл и готовиться можно
# снова. Порог отпускания намеренно ниже порога срабатывания: контекст после
# компакта падает в разы, и любое значение между ними означало бы, что сторож
# готовится к одному и тому же компакту дважды.
COMPACT_DONE_SHARE = 0.6

# Общий предел на одну стройку ловит медленный: стройка, которая движется по
# графу, но не доходит до конца, могла бы удерживать ход сутками, обнуляя часовой
# счётчик каждый час. После этого предела сторож замолкает до следующей команды
# стройки — и это видно в маркере, а не молча.
MAX_HOLDS_TOTAL = 60

# Возраст, после которого маркер считается забытым, а не стройкой. Сессия,
# начатая месяц назад, не идёт — она брошена, и держать её наследника незачем.
MARKER_MAX_AGE = timedelta(days=7)

# Статусы задач, которые означают доступную работу. `blocked:Qnnn` ждёт владельца,
# `failed` уже видна ему в сводке, `done` закрыта — ни один из них не повод
# держать ход.
TASK_ROW = re.compile(r"^\|\s*(T\d{3})\s*\|([^|]*)\|([^|]*)\|([^|]*)\|")


# Единица времени в имени окна отличает настоящий лимит подписки от служебных
# записей под кодовыми именами, лежащих в том же снимке.
LIMIT_WINDOW_UNITS = ("hour", "day", "week", "month")

# Возраст, после которого снимок расхода считается воспоминанием, а не фактом.
# Харнесс переписывает его рывками — замерено 15.09.2026: раз в ~8 минут,
# 20.09.2026 он не двигался сутки, 25.09.2026 — двое суток.
#
# Порога, по которому стройка останавливалась бы, здесь больше нет: решение
# владельца 25.09.2026 — идти до отказа волны и сохранять прогресс по ходу.
# Снимок остаётся только справкой в `--check`, и возраст печатается рядом с
# числом, потому что без возраста число нечем перепроверить (#148).
USAGE_FRESH_SEC = 15 * 60


def usage_age():
    """Возраст снимка утилизации в секундах, или None, если его нет."""
    if os.environ.get("FURCA_RUNTIME") == "codex":
        return None
    try:
        with open(Path(os.path.expanduser("~")) / ".claude.json", encoding="utf-8") as fh:
            cached = json.load(fh).get("cachedUsageUtilization") or {}
        fetched = cached.get("fetchedAtMs")
    except Exception:
        return None
    if not isinstance(fetched, (int, float)):
        return None
    return max(0.0, datetime.now().timestamp() - fetched / 1000)


def window_reset(resets_at) -> bool:
    """True, если срок сброса окна уже прошёл — значит его расход недействителен.

    Время в снимке записано без пояса (`2026-09-17T03:10:00`) и означает UTC.
    Непонятное значение — не повод считать окно сброшенным: молчаливое обнуление
    расхода опаснее устаревшего числа, поэтому сомнение трактуется в пользу «не
    сброшено».
    """
    if not isinstance(resets_at, str) or not resets_at:
        return False
    try:
        moment = datetime.fromisoformat(resets_at.replace("Z", "+00:00"))
    except Exception:
        return False
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment <= datetime.now(timezone.utc)


def usage_windows():
    """Окна лимита подписки из снимка: имя → (процент, срок сброса).

    Один читатель файла на всех: и худшее окно, и решение об остановке смотрят в
    одни и те же поля, поэтому разойтись в том, что написано в снимке, они не
    могут. Служебные записи под кодовыми именами отсеиваются здесь же — любая из
    них на 100% остановила бы стройку без причины.
    """
    if os.environ.get("FURCA_RUNTIME") == "codex":
        return {}
    try:
        with open(Path(os.path.expanduser("~")) / ".claude.json", encoding="utf-8") as fh:
            cached = json.load(fh).get("cachedUsageUtilization") or {}
        raw = cached.get("utilization") or {}
    except Exception:
        return {}

    windows = {}
    for name, value in raw.items():
        if not isinstance(value, dict):
            continue
        if not any(unit in name for unit in LIMIT_WINDOW_UNITS):
            continue
        pct = value.get("utilization")
        if not isinstance(pct, (int, float)):
            continue
        windows[name] = (int(pct), value.get("resets_at"))
    return windows


def usage_worst():
    """Самое выбранное окно лимита подписки как (имя, процент), иначе None.

    Сырое значение нужно не только сторожу: ширина волны блок-агентов тоже
    считается от остатка, но по другим порогам. Один читатель снимка на всех —
    чтобы два механизма не расходились в том, сколько осталось.
    """
    worst = None
    for name, (pct, resets_at) in usage_windows().items():
        if window_reset(resets_at):
            # Окно, чей срок сброса уже прошёл, выбрано на 0% — что бы ни стояло
            # в снимке. Он обновляется рывками, и число живёт дольше окна:
            # 06.09.2026 ограничитель отменил уже запущенный блок по 85%, тогда
            # как окно сбросилось десятью минутами раньше и было пустым. Час
            # работы ушёл на перезапуск. Сравнение с часами не стоит ни одного
            # запроса — время сброса лежит в том же снимке.
            continue
        if worst is None or pct > worst[1]:
            worst = (name, pct)
    return worst


def usage_note():
    """Строка о расходе для `--check`: число, возраст снимка и срок сброса.

    Справка, а не основание для решения. Снимок в `~/.claude.json` описывает не
    эту сессию: работа идёт через оркестратор, подписки переключаются, и в файл
    пишут сессии разных учёток (`GarroV/dotfiles#22`), а харнесс обновляет его
    рывками — 25.09.2026 замерен возраст в двое суток. Поэтому цифра печатается
    вместе с возрастом и сроком сброса: без них её нечем перепроверить, а
    решения по ней принимались (#148).
    """
    worst = usage_worst()
    if not worst:
        return "лимит подписки: снимок расхода не читается — считать остаток нечем"
    age = usage_age()
    parts = [f"лимит подписки (справочно): окно {worst[0]} — {worst[1]}%"]
    if age is None:
        parts.append("возраст снимка неизвестен")
    elif age > USAGE_FRESH_SEC:
        parts.append(f"снимку {int(age // 3600)} ч {int(age % 3600 // 60)} мин")
    else:
        parts.append(f"снимку {int(age // 60)} мин")
    resets_at = usage_windows().get(worst[0], (None, None))[1]
    parts.append(f"сброс {resets_at}" if resets_at else "срок сброса не указан")
    return (
        ", ".join(parts)
        + ".\nСтройку это число не останавливает: идём до отказа волны, а прогресс "
        "держится коммитом по ходу (решение владельца 25.09.2026)."
    )


def autocompact_window() -> int:
    """Порог автокомпакта в токенах, как его видит харнесс, или 0, если он не задан.

    Читается там же, где его задаёт владелец: переменная окружения
    `CLAUDE_CODE_AUTO_COMPACT_WINDOW` перебивает ключ `autoCompactWindow` в
    `~/.claude/settings.json`. Ноль означает «неизвестно» — и тогда сторож про
    компакт молчит. Выдумывать здесь дефолт нельзя: он зависит от модели сессии
    (у моделей с окном в миллион токенов он около 967 тысяч), и ошибка в большую
    сторону сделала бы подготовку бесполезной, а в меньшую — навязчивой.
    """
    if os.environ.get("FURCA_RUNTIME") == "codex":
        return 0  # unknown; never read another runtime's settings
    raw = os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW")
    if raw:
        try:
            return max(0, int(raw))
        except Exception:
            return 0
    try:
        settings = json.loads((Path.home() / ".claude" / "settings.json").read_text(encoding="utf-8"))
        return max(0, int(settings.get("autoCompactWindow") or 0))
    except Exception:
        return 0


def context_size(payload: dict) -> int:
    """Текущий размер контекста сессии в токенах, или 0, если определить не вышло.

    Другого способа узнать его у хука нет: ни поля в payload, ни команды CLI не
    существует. Зато в транскрипте у каждого ответа модели лежит `usage`, и сумма
    входных полей последнего ответа — это ровно то, что уехало в API на последнем
    ходу. Файл читается с хвоста: на длинной стройке он весит мегабайты, а нужны
    последние строки.
    """
    if os.environ.get("FURCA_RUNTIME") == "codex":
        return 0  # Claude's transcript schema is not Codex telemetry
    transcript = payload.get("transcript_path")
    if not transcript:
        return 0
    try:
        path = Path(transcript)
        size = path.stat().st_size
        with path.open("rb") as fh:
            if size > 262_144:
                fh.seek(size - 262_144)
                fh.readline()  # первая строка после сдвига почти наверняка обрезана
            tail = fh.read().decode("utf-8", errors="ignore")
    except Exception:
        return 0
    for line in reversed(tail.splitlines()):
        if '"usage"' not in line:
            continue
        try:
            record = json.loads(line)
        except Exception:
            continue
        if record.get("type") != "assistant":
            continue
        usage = (record.get("message") or {}).get("usage") or {}
        total = (
            int(usage.get("input_tokens") or 0)
            + int(usage.get("cache_read_input_tokens") or 0)
            + int(usage.get("cache_creation_input_tokens") or 0)
        )
        if total:
            return total
    return 0


def builds_dir() -> Path:
    if os.environ.get("FURCA_RUNTIME_HOME"):
        return Path(os.environ["FURCA_RUNTIME_HOME"]) / "builds"
    return Path(os.path.expanduser("~")) / ".claude" / "furca" / "builds"


def project_root(start: str) -> Path:
    """Корень проекта: верхушка git-дерева, иначе сам каталог.

    Диспетчер работает из корня проекта, но может уйти в подкаталог; привязка к
    git-корню делает маркер одним и тем же в обоих случаях.
    """
    path = Path(start).resolve()
    try:
        out = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=5,
        )
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip())
    except Exception:
        pass
    return path


def marker_path(root: Path) -> Path:
    digest = hashlib.sha1(str(root).encode("utf-8")).hexdigest()[:16]
    return builds_dir() / f"{digest}.json"


def read_marker(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def write_marker(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def fingerprint(root: Path) -> str:
    """Отпечаток движения стройки: по нему видно, сдвинулась ли она.

    Берутся только граф задач и журнал стройки — то, что диспетчер меняет, когда
    действительно работает: взял задачу, закрыл задачу, записал событие.

    Коммитов здесь намеренно нет, хотя соблазн велик. В проекте с забытым маркером
    идёт обычная жизнь — правки, коммиты, чужие сессии, — и если считать её
    движением стройки, счётчик буксования обнуляется на каждом коммите. Сторож
    тогда удерживает ход снова и снова, пока не упрётся в часовой потолок, а
    владелец получает сессию, которая жжёт лимит на ровном месте. Проверено
    тестом: без этой оговорки посторонний коммит возобновляет удержания.

    Времени здесь нет по той же причине: отпечаток, меняющийся сам собой, не
    отличает работу от простоя.
    """
    parts = []
    for name in ("tasks.md", "progress.md"):
        f = root / name
        try:
            parts.append(f.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            parts.append("")
    return hashlib.sha1("\x00".join(parts).encode("utf-8")).hexdigest()


def uncommitted_state(root: Path):
    """Файлы состояния, которые разошлись с HEAD, или пустой список.

    Состояние стройки — решения владельца, статусы задач, журнал — живёт в
    рабочем дереве в единственном экземпляре, пока его не закоммитили. Любой
    обрыв уносит его вместе с сессией: 15.09.2026 в promus так едва не
    потерялись три решения владельца, записанные и не закоммиченные (#106).

    Ошибка git, отсутствие репозитория, таймаут — пустой список: сторож, который
    требует коммит по догадке, вреднее отсутствующего.
    """
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--", *STATE_FILES],
            capture_output=True, text=True, timeout=5,
        )
    except Exception:
        return []
    if out.returncode != 0:
        return []
    names = []
    for line in out.stdout.splitlines():
        name = line[3:].strip()
        if name:
            names.append(name)
    return names


def available_work(root: Path):
    """Задачи, которые можно взять прямо сейчас.

    Доступна задача `todo`, все зависимости которой `done`, и любая
    `in_progress`: во время стройки взятая и не закрытая задача без живого
    агента — это и есть остановка посреди работы.
    """
    tasks_file = root / "tasks.md"
    try:
        lines = tasks_file.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []

    rows = {}
    for line in lines:
        m = TASK_ROW.match(line.strip())
        if not m:
            continue
        tid, block, deps, status = (x.strip() for x in m.groups())
        rows[tid] = {"id": tid, "block": block, "deps": deps, "status": status}

    done = {tid for tid, r in rows.items() if r["status"] == "done"}
    ready = []
    for r in rows.values():
        if r["status"] == "in_progress":
            ready.append(r)
            continue
        if r["status"] != "todo":
            continue
        deps = [d.strip() for d in re.split(r"[,\s]+", r["deps"]) if re.fullmatch(r"T\d{3}", d.strip())]
        if all(d in done for d in deps):
            ready.append(r)
    return ready


# Сколько ждать ответа канала. Запрос идёт внутри хука, токенов не стоит и в
# контекст не попадает — дорога тут только задержка хода, поэтому ожидание
# короткое: канал либо рядом, либо его сегодня нет.
CHANNEL_TIMEOUT_SEC = 2

# Как часто вообще ходить в канал. Событие Stop случается на каждом ходу, а
# ответы владельца приходят раз в часы: запрос на каждый ход — это задержка без
# выгоды.
CHANNEL_RECHECK_SEC = 60

# Личный профиль канала: адрес и секрет. Читается только ради заголовка запроса
# и никуда не печатается — секрет, попавший в транскрипт, пришлось бы ротировать.
CHANNEL_PROFILE = (Path(os.environ["FURCA_RUNTIME_HOME"]) / "channel.env"
                   if os.environ.get("FURCA_RUNTIME_HOME") else
                   Path(os.path.expanduser("~")) / ".claude" / "furca" / "channel.env")


def channel_access():
    """Адрес канала и секрет — из окружения, иначе из личного профиля."""
    url = os.environ.get("CHANNEL_URL")
    secret = os.environ.get("FURCA_SECRET")
    if url and secret:
        return url, secret
    try:
        text = CHANNEL_PROFILE.read_text(encoding="utf-8")
    except Exception:
        return url, secret
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return url or values.get("CHANNEL_URL"), secret or values.get("FURCA_SECRET")


def channel_pending(project: str):
    """Id ответов владельца, которые лежат в канале неразобранными.

    Любая неудача — пустой список, а не догадка: канал, о котором ничего не
    известно, не повод мешать стройке. Ответы только читаются; пометка
    разобранного (`ack`) остаётся за диспетчером и ставится ПОСЛЕ применения —
    иначе обрыв между «прочитал» и «применил» съедает ответ молча.
    """
    url, secret = channel_access()
    if not url or not secret:
        return []
    query = f"{url.rstrip('/')}/inbox?project={urllib.parse.quote(project)}"
    # Секрет уходит в заголовок теми же байтами, что отправляет `curl`: заголовки
    # HTTP переносятся как latin-1, а секрет с не-ASCII закодирован в UTF-8. Без
    # этой пересборки запрос падал внутри на кодировке заголовка, и по правилу
    # «ошибка канала — молчание» сторож вёл себя ровно как при пустой очереди,
    # тогда как диспетчер тот же канал через `curl` читал успешно. Расхождение
    # двух читателей одного канала неотличимо от «ответов нет» (#120).
    authorization = f"Bearer {secret}".encode("utf-8").decode("latin-1")
    request = urllib.request.Request(query, headers={"Authorization": authorization})
    try:
        with urllib.request.urlopen(request, timeout=CHANNEL_TIMEOUT_SEC) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        return []
    pending = data.get("pending") if isinstance(data, dict) else None
    if not isinstance(pending, list):
        return []
    return [item.get("id") for item in pending
            if isinstance(item, dict) and item.get("id") is not None]


def unread_answers(root: Path, marker: dict, now_ts: float):
    """Ответы владельца, ради которых стоит поднять удержание.

    Ответы не приходят в сессию сами: канал лежит и ждёт, пока его спросят. Забор
    был привязан к приёмке блока, то есть к месту, где работа и так
    останавливается, — и пока блок идёт, спросить было некому: на прогоне
    meridius 17.09.2026 ответ пролежал 2.5 часа (#118). В тот раз он подтверждал
    уже сделанное; ответ, который отменяет работу, пролежал бы ровно так же.

    Цена удержания — один лишний ход владельца, поэтому платим за ответ один раз:
    набор, который уже поднимал удержание, второй раз его не поднимает.
    """
    last = marker.get("channel_checked_at")
    if isinstance(last, (int, float)) and now_ts - last < CHANNEL_RECHECK_SEC:
        return []
    marker["channel_checked_at"] = now_ts
    ids = channel_pending(root.name)
    if not ids:
        return []
    seen = marker.get("channel_seen")
    if isinstance(seen, list) and set(ids) <= set(seen):
        return []
    return ids


def has_live_background(payload: dict) -> bool:
    tasks = payload.get("background_tasks") or []
    if not isinstance(tasks, list):
        return False
    return any(
        isinstance(t, dict) and str(t.get("status", "")).lower() in ("running", "pending", "queued")
        for t in tasks
    )


def hold(reason: str) -> None:
    print(reason, file=sys.stderr)
    sys.exit(2)


def release(reason: str) -> None:
    """Отпустить ход, назвав причину.

    Причина печатается при `FURCA_HOOK_TRACE=1` и существует не ради удобства:
    без неё «сторож решил не мешать» и «сторож упал и потому не помешал»
    выглядят снаружи одинаково — как код возврата 0. Именно на этом попался
    первый вариант его тестов: испорченный сторож проходил проверку «в чужом
    каталоге молчит», хотя молчал он из-за исключения.
    """
    if os.environ.get("FURCA_HOOK_TRACE"):
        print(f"furca-hook: отпуск — {reason}", file=sys.stderr)
    sys.exit(0)


def decide(payload: dict) -> None:
    cwd = payload.get("cwd") or os.getcwd()
    root = project_root(cwd)
    path = marker_path(root)
    marker = read_marker(path)

    # Нет маркера — стройки здесь нет. Самый частый случай: обычная сессия в
    # обычном проекте, и сторож обязан быть в ней невидимым.
    if not marker:
        release("нет маркера стройки")

    try:
        started = datetime.fromisoformat(marker.get("started_at", ""))
    except Exception:
        started = datetime.now()
    if datetime.now() - started > MARKER_MAX_AGE:
        release("маркер стройки просрочен")

    # Маркер принадлежит той сессии, которая стройку ведёт. Чужую сессию сторож
    # не трогает: иначе окно владельца, открытое в том же проекте, оказалось бы
    # заперто чужой стройкой.
    session = str(payload.get("session_id") or "")
    owner = marker.get("session_id")
    if owner and owner != session:
        release("маркер принадлежит другой сессии")
    if not owner:
        # Владельца не записали при запуске (старый маркер или запуск не из
        # сессии). Присвоить его может только сессия, которая стройку уже
        # двигала: «первая дошедшая до Stop» — это как раз не диспетчер, он
        # занят. Маркеры, созданные до появления start_fingerprint, ведут себя
        # по-старому — правило, которого прогон не мог знать, не останавливает
        # работу.
        baseline = marker.get("start_fingerprint")
        if baseline is not None and fingerprint(root) == baseline:
            release("маркер ничей, а эта сессия стройку не двигала")
        marker["session_id"] = session
        write_marker(path, marker)

    # Останова по лимиту подписки здесь нет и не должно быть — решение владельца
    # 25.09.2026, дословно: «надо смириться что идем до отказа волны и сохранять
    # прогресс с какой-то регулярностью». Причина в том, что снимок расхода в
    # `~/.claude.json` не описывает эту сессию: работа идёт через оркестратор, а
    # подписки периодически переключаются, — поэтому число в снимке принадлежит
    # неизвестно какой учётке и неизвестно какой давности. Механизм, сворачивающий
    # стройку по такому числу, дважды ошибался в обе стороны: 20.09.2026 он молчал
    # на выбранном окне и волна дошла до отказа API (#151), 23.09.2026 свернул
    # стройку на пустом окне и предписал вернуть in_progress → todo при живых
    # агентах, то есть едва не отдал вторую сессию делать то же самое (#156).
    #
    # Защита от обрыва теперь одна и не зависит от цифр: состояние коммитится по
    # ходу (ниже), а блок пушит после каждой закрытой задачи. Тогда отказ волны
    # стоит последнего незакоммиченного шага, а не захода.

    # Контекст подошёл к порогу автокомпакта. Сам компакт для стройки безопасен:
    # состояние лежит в файлах, и шаг 1 восстанавливает картину целиком. Опасно
    # окно между «результат получен» и «результат записан» — компакт, пришедший в
    # него, уносит единственную копию: прогон был, а в tasks.md его нет, и блок
    # принимается заново. Поэтому удержание ровно одно и ровно ради записи, как на
    # исходе лимита. Порог известен только если владелец его задал; не задан —
    # сторож молчит и ничего не выдумывает.
    window = autocompact_window()
    ctx = context_size(payload)
    if window and ctx:
        if marker.get("compact_prep_ctx") and ctx < window * COMPACT_DONE_SHARE:
            marker["compact_prep_ctx"] = None
            write_marker(path, marker)
        elif not marker.get("compact_prep_ctx") and ctx >= window * COMPACT_PREP_SHARE:
            marker["compact_prep_ctx"] = ctx
            write_marker(path, marker)
            hold(
                f"🧭 Контекст сессии {ctx // 1000} тыс. токенов при пороге компакта "
                f"{window // 1000} тыс. Компакт сработает сам и там, где застанет.\n"
                "Он не потеря: состояние стройки лежит в файлах. Потеря — то, что "
                "уже получено, но ещё не записано. Запиши это сейчас, одним заходом, "
                "и продолжай работу:\n"
                "1. tasks.md — статусы всех задач, по которым есть результат.\n"
                "2. progress.md — чем закончилось то, что делаешь прямо сейчас.\n"
                "3. decisions.md и questions.md — решения и вопросы последних ходов.\n"
                "4. Закоммить записанное.\n"
                "После компакта картину не вспоминай — восстанови шагом 1: файлы "
                "остаются источником правды, память после компакта им не является."
            )

    # Состояние стройки разошлось с HEAD дольше отведённого. Это единственная
    # защита от обрыва, которая осталась: останова по лимиту нет, отказ приходит
    # без предупреждения, и незакоммиченное уезжает вместе с сессией (#106).
    #
    # Напоминание повторяется, а не гаснет после первого раза. Раньше оно было
    # одно на эпизод — из соображения «диспетчер мог не коммитить сознательно», —
    # и это соображение действовало, пока у стройки был останов по лимиту: он
    # ловил бы обрыв заранее. Теперь ловить нечем, поэтому сторож напоминает
    # каждые MAX_DIRTY_HOLDS ходов расхождения, пока состояние не окажется в
    # коммите. Цена — один ход раз в два хода буксующего диспетчера; цена
    # молчания — заход работы, которого нет нигде.
    dirty = uncommitted_state(root)
    if not dirty:
        if marker.get("dirty_holds"):
            marker["dirty_holds"] = 0
            write_marker(path, marker)
    else:
        marker["dirty_holds"] = marker.get("dirty_holds", 0) + 1
        write_marker(path, marker)
        if marker["dirty_holds"] >= MAX_DIRTY_HOLDS:
            marker["dirty_holds"] = 0
            write_marker(path, marker)
            hold(
                "📝 Состояние стройки не закоммичено уже "
                f"{MAX_DIRTY_HOLDS} хода подряд: {', '.join(dirty)}.\n"
                "Это единственная копия: решения владельца, статусы задач и журнал "
                "лежат в рабочем дереве, и любой обрыв — отказ по лимиту, компакт, "
                "закрытая крышка — уносит их вместе с сессией. Предупреждения не "
                "будет: волна идёт до отказа, и отказ приходит посреди действия.\n"
                "Закоммить состояние сейчас, одним коммитом, и продолжай работу."
            )

    # Живой фоновый агент разбудит сессию сам — держать её незачем и вредно.
    unread = unread_answers(root, marker, datetime.now().timestamp())
    if unread:
        marker["channel_seen"] = unread
        write_marker(path, marker)
        hold(
            f"В канале лежат необработанные ответы владельца: {len(unread)}. "
            "Забери их и примени, прежде чем продолжать — ответ мог отменить "
            "ровно то, что сейчас строится, и чем длиннее блок, тем дороже эта "
            "задержка.\n"
            "Забирай со своим именем проекта и помечай разобранным (`ack`) "
            "ТОЛЬКО после применения: протокол — "
            "`<forge_home>/templates/telegram-protocol.md`.\n"
            "(удержание поднимается один раз на набор ответов: следующий ход "
            "оно не отнимет)"
        )
    write_marker(path, marker)

    if has_live_background(payload):
        release("есть работающая фоновая задача — сессию разбудит её завершение")

    work = available_work(root)
    if not work:
        release("доступной работы в графе нет")

    now = datetime.now()
    bucket = now.strftime("%Y-%m-%dT%H")
    if marker.get("hour_bucket") != bucket:
        marker["hour_bucket"] = bucket
        marker["holds_this_hour"] = 0
    if marker.get("holds", 0) >= MAX_HOLDS_TOTAL:
        if not marker.get("released_reason"):
            marker["released_at"] = now.isoformat()
            marker["released_reason"] = (
                f"исчерпан общий потолок удержаний на стройку ({MAX_HOLDS_TOTAL})"
            )
            write_marker(path, marker)
        release(f"исчерпан общий потолок удержаний на стройку ({MAX_HOLDS_TOTAL})")
    if marker.get("holds_this_hour", 0) >= MAX_HOLDS_PER_HOUR:
        write_marker(path, marker)
        release(f"исчерпан потолок удержаний в час ({MAX_HOLDS_PER_HOUR})")

    current = fingerprint(root)
    if current == marker.get("last_fingerprint"):
        marker["idle_holds"] = marker.get("idle_holds", 0) + 1
    else:
        marker["idle_holds"] = 0
    marker["last_fingerprint"] = current

    # Стройка не движется дольше отведённого — отпускаем. Владелец увидит
    # остановку, а не молча крутящуюся сессию.
    if marker["idle_holds"] >= MAX_IDLE_HOLDS:
        marker["released_at"] = now.isoformat()
        marker["released_reason"] = "стройка не двигалась несколько ходов подряд"
        write_marker(path, marker)
        release("стройка не двигалась несколько ходов подряд")

    marker["holds"] = marker.get("holds", 0) + 1
    marker["holds_this_hour"] = marker.get("holds_this_hour", 0) + 1
    marker["last_hold_at"] = now.isoformat()
    # Сторож снова держит — значит прежний отпуск больше не факт. Старая причина,
    # оставленная в маркере, врала бы владельцу через сводку: он прочитал бы
    # «стройка отпущена, не двигалась», пока она идёт.
    marker["released_reason"] = None
    marker["released_at"] = None
    write_marker(path, marker)

    shown = ", ".join(f"{t['id']} ({t['block']}, {t['status']})" for t in work[:6])
    more = f" и ещё {len(work) - 6}" if len(work) > 6 else ""
    hold(
        f"Стройка не закончена: доступно задач — {len(work)}: {shown}{more}.\n"
        f"(удержание {marker['holds']} из {MAX_HOLDS_TOTAL}; каждое стоит владельцу "
        "лишнего хода, поэтому работай, а не отвечай текстом)\n"
        "Ход не отдаётся владельцу, пока есть работа, которую можно взять. "
        "Продолжай с шага 2 скилла fabrica: возьми готовые блоки и запусти их "
        "агентами, а не описывай словами, что собираешься сделать. Взял задачу — "
        "статус in_progress в tasks.md сразу.\n"
        "Если работать сейчас действительно нельзя (лимит запросов, всё ждёт "
        "ответа владельца, владелец велел остановиться) — сними стройку с "
        "непрерывного режима: python3 "
        f"{Path(__file__).resolve()} --stop {root}"
    )


def mutate_marker(args, target, path):
    """Serialize CLI ownership comparison and mutation of this project marker."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep the lock inode stable, including after stop; never unlink it.
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return mutate_owned_marker(args, target, path)


def mutate_owned_marker(args, target, path):
    mode = args[0]
    marker = read_marker(path) or {}
    if mode == "--stop" and not path.exists():
        print(f"непрерывный режим и не был включён для {target}")
        return 0
    explicit = (args[2] if len(args) > 2 else "").strip()
    source = ("CODEX_THREAD_ID" if os.environ.get("FURCA_RUNTIME") == "codex"
              else "CLAUDE_CODE_SESSION_ID")
    session = os.environ.get(source, "").strip()
    owner = explicit or session
    current = marker.get("session_id")
    ambiguous = len(args) > 3 or bool(explicit and session and explicit != session)
    if ambiguous or (current and current != owner):
        print(f"marker ownership refused: owner={current or 'unknown'}; "
              f"caller={owner or 'unknown'} (missing, ambiguous or different identity)",
              file=sys.stderr)
        return 1

    if mode == "--start":
        # Владелец маркера известен уже здесь: команду стройки зовёт сам
        # диспетчер, и харнесс кладёт id его сессии в окружение. Раньше владельцем
        # становилась «первая сессия, которая дошла до Stop-хука», а диспетчер
        # доходит до Stop последним — он занят и ходов не заканчивает. 15.09.2026
        # маркер перехватила соседняя сессия ремонта в том же проекте: стройка
        # потеряла непрерывный режим, сторож три хода подряд гнал строить проект
        # сессию, которая им не занималась, и требовал у неё закоммитить чужое
        # состояние (#108). Id можно передать и третьим аргументом — это путь для
        # тестов и для запуска не из сессии.
        marker.update({
            "project": str(target),
            # Каждая команда стройки — новый прогон, поэтому счётчики обнуляются.
            # Иначе исчерпанный на прошлом прогоне потолок остался бы навсегда, и
            # следующая стройка молча шла бы без сторожа — то есть механизм
            # выключился бы сам, а выглядело бы это как «он есть».
            "started_at": datetime.now().isoformat(),
            "session_id": owner or None,
            # Отпечаток на момент запуска: по нему видно, двигал ли стройку тот,
            # кто потом попытается присвоить ничей маркер.
            "start_fingerprint": fingerprint(target),
            "holds": 0,
            "holds_this_hour": 0,
            "hour_bucket": None,
            "idle_holds": 0,
            "dirty_holds": 0,
            "last_fingerprint": None,
            "released_reason": None,
            "released_at": None,
        })
        write_marker(path, marker)
        whose = f"\nвладелец: {owner}" if owner else (
            "\nвладелец: не определён — маркер присвоит первая сессия, "
            "которая сдвинет состояние стройки"
        )
        print(f"непрерывный режим включён для {target}\nмаркер: {path}{whose}")
        return 0

    if mode == "--stop":
        if path.exists():
            path.unlink()
            print(f"непрерывный режим выключен для {target}")
        else:
            print(f"непрерывный режим и не был включён для {target}")
        return 0


def cli(args) -> int:
    """Ручные режимы: их зовёт скилл стройки, а не харнесс."""
    mode = args[0]
    target = project_root(args[1] if len(args) > 1 else os.getcwd())
    path = marker_path(target)

    if mode in ("--start", "--stop"):
        return mutate_marker(args, target, path)

    if mode == "--marker-path":
        print(path)
        return 0

    if mode == "--off":
        # Полное выключение механизма: снимается регистрация в settings.json и
        # все маркеры стройки. Существует ради простого права владельца — иметь
        # одну команду, после которой сторож не может удержать ничего и нигде,
        # без разбирательств с JSON руками.
        removed = 0
        d = builds_dir()
        if d.exists():
            for f in d.glob("*.json"):
                f.unlink()
                removed += 1
        settings = Path(os.path.expanduser("~")) / ".claude" / "settings.json"
        # Выключаются оба механизма стройки: сторож непрерывности на `Stop` и
        # страж состава коммита на `PreToolUse`. Снятый наполовину механизм хуже
        # любого из двух целых состояний — владелец считает, что выключил
        # стройку, а её правила продолжают вмешиваться в его собственную работу.
        targets = [("Stop", "keep-building.py"),
                   ("PreToolUse", "guard-commit-scope.py"),
                   ("PreToolUse", "guard-wave-width.py")]
        unregistered = []
        try:
            data = json.loads(settings.read_text(encoding="utf-8"))
            for event, filename in targets:
                if event not in data.get("hooks", {}):
                    continue
                kept = []
                for group in data["hooks"][event]:
                    hooks_left = [h for h in group.get("hooks", [])
                                  if filename not in str(h.get("command", ""))]
                    if len(hooks_left) != len(group.get("hooks", [])):
                        unregistered.append(filename)
                    if hooks_left:
                        group["hooks"] = hooks_left
                        kept.append(group)
                if kept:
                    data["hooks"][event] = kept
                else:
                    data["hooks"].pop(event)
            if unregistered:
                settings.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            print(f"маркеры удалены ({removed}), но settings.json не поправлен: {exc}")
            return 1
        names = ", ".join(sorted(set(unregistered))) if unregistered else "ни одной"
        print(f"механизмы стройки выключены: маркеров удалено {removed}, снято регистраций — {names}")
        print("в уже открытых сессиях они перестанут вызываться только после перезапуска Claude Code")
        return 0

    if mode == "--check":
        # Файл сторожа в репозитории ничего не значит: держать ход он будет,
        # только если зарегистрирован в settings.json и сессия открыта после
        # регистрации. Диспетчер обязан уметь это проверить, а не предполагать.
        settings = Path(os.path.expanduser("~")) / ".claude" / "settings.json"
        try:
            data = json.loads(settings.read_text(encoding="utf-8"))
        except Exception:
            print("сторож НЕ зарегистрирован: ~/.claude/settings.json не читается — запусти install.sh")
            return 1
        commands = [h.get("command", "")
                    for group in data.get("hooks", {}).get("Stop", [])
                    for h in group.get("hooks", [])]
        mine = [c for c in commands if "keep-building.py" in c]
        if not mine:
            print("сторож НЕ зарегистрирован в settings.json — запусти install.sh системы")
            return 1
        if len(mine) > 1:
            print(f"сторож зарегистрирован {len(mine)} раза — это лишние удержания на каждом ходу, "
                  "почини settings.json")
            return 1
        print(f"сторож зарегистрирован: {mine[0]}")
        # Страж состава коммита проверяется здесь же: он тоже стоит установщиком
        # и тоже молча отсутствует, если стройку разворачивали до его появления.
        # Разница в том, что его отсутствие не видно по поведению — коммиты
        # продолжают проходить, просто уносят чужое.
        def registered(filename):
            return [h.get("command", "")
                    for group in data.get("hooks", {}).get("PreToolUse", [])
                    for h in group.get("hooks", [])
                    if filename in str(h.get("command", ""))]

        for filename, title, cost in (
            ("guard-commit-scope.py", "страж состава коммита",
             "сплошной `git add` не будет остановлен"),
            ("guard-wave-width.py", "сторож содержания волны",
             "волна из одних служебных задач уедет агентам вместо продукта"),
        ):
            found = registered(filename)
            if not found:
                print(f"{title} НЕ зарегистрирован — {cost}; запусти install.sh системы")
            elif len(found) > 1:
                print(f"{title} зарегистрирован {len(found)} раза — почини settings.json")
            else:
                print(f"{title} зарегистрирован")
        # Остаток лимита печатается справкой и только вместе с возрастом снимка:
        # ширина волны от него больше не считается, стройка по нему не
        # останавливается, а голое число трижды увело решение не туда (#148, #151,
        # #156).
        print(usage_note())
        print("в сессиях, открытых до регистрации, они не работают — нужен перезапуск Claude Code")
        return 0

    if mode == "--status":
        marker = read_marker(path)
        if not marker:
            print(f"непрерывный режим выключен для {target}")
            return 0
        print(json.dumps(marker, ensure_ascii=False, indent=2))
        return 0

    print(f"неизвестный режим: {mode}", file=sys.stderr)
    return 1


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1].startswith("--"):
        sys.exit(cli(sys.argv[1:]))
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            release("payload харнесса не является объектом")
        decide(payload)
    except SystemExit:
        raise
    except Exception as exc:
        # Сломанный сторож обязан быть незаметным, а не заклинившим ходом. Но
        # причина всё равно называется: сбой, выглядящий как штатное решение, —
        # это молчаливый отказ, а он дороже громкого.
        release(f"сбой сторожа: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
