#!/usr/bin/env python3
"""Сторож содержания волны: блок-агент не запускается на служебных задачах.

Ставится на событие PreToolUse и смотрит запуски блок-агентов, пока в проекте
идёт стройка. Отказов у него три. Первый не зависит от стройки: бриф блок-агента
(`artifex`) с незаполненным `{{…}}` (#155) — диспетчер заполняет шаблон руками, и
пропущенное поле молча доезжало до агента (`{{port range}}` вместо портов).
Второй: волна, все задачи которой помечены блоком
`chores`, — то есть заход, который построит оснастку вместо продукта. Общие и короткие
роли волной не считаются: они живут минуты, а `norma` ещё и
единственная, кем закрывается сверка экрана. Третий — потолок ширины волны и
сторож памяти (14.10.2026).

**Чего здесь больше нет.** До 25.09.2026 этот же хук считал ширину волны от
остатка лимита подписки: предупреждал с 70%, сужал до одного блока к 85%,
запрещал запуск за порогом останова; сами пороги были грубыми намеренно — снято
25.09.2026 вместе со всем механизмом ширины, решение владельца. Снят и останов
стройки по лимиту в `keep-building.py`. Причина не в том, что лимит перестал
существовать, а в том, что снимок расхода в `~/.claude.json` не описывает эту
сессию: работа идёт через оркестратор, подписки переключаются, в файл пишут
сессии разных учёток (`GarroV/dotfiles#22`), а харнесс обновляет его рывками —
замерены возраст в сутки (20.09) и в двое суток (25.09). Решения по такому числу
ошибались в обе стороны, и обе дорого: волна сужалась до одного блока при пустом
окне, а на выбранном окне механизм молчал, и волна доходила до отказа API
(#151, #156).

Решение владельца 25.09.2026, дословно: «надо смириться что идем до отказа волны
и сохранять прогресс с какой-то регулярностью». Поэтому защита от обрыва теперь
не в предсказании лимита, а в частоте сохранения: состояние диспетчера коммитится
по ходу (сторож непрерывности), блок коммитит и пушит после каждой закрытой
задачи (бриф блок-агента). Об этом хук и напоминает при запуске блока — это
единственное, что он говорит, когда не отказывает.
"""

from datetime import datetime
import importlib.util
import json
import subprocess
import os
import re
import sys
from pathlib import Path

# Инструменты запуска субагента: харнесс зовёт их по-разному в разных версиях.
AGENT_TOOLS = ("Agent", "Task")

# Реестр блок-ролей: artifex и его hard-вариант (docs/runtimes.md).
# Общие и неизвестные роли не являются экземплярами стройки.
BLOCK_ROLES = frozenset(("artifex", "artifex-hard"))


def load_keep_building():
    path = Path(__file__).resolve().parent / "keep-building.py"
    spec = importlib.util.spec_from_file_location("furca_keep_building", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DEFAULT_MAX_PARALLEL_BLOCKS = 2
# Ниже этой доли свободной памяти (по `memory_pressure`) новый блок не стартует.
MIN_FREE_MEMORY_PCT = 25


def setting(name: str):
    """Значение ключа из профиля, иначе из дефолтов системы; нет — None."""
    profile_home = (Path(os.environ["FURCA_RUNTIME_HOME"]) if os.environ.get("FURCA_RUNTIME_HOME")
                    else Path.home() / ".claude" / "furca")
    sources = [profile_home / "profile.md",
               Path(__file__).resolve().parent.parent / "config.defaults.md"]
    for src in sources:
        try:
            for line in src.read_text(encoding="utf-8").splitlines():
                key, sep, rest = line.partition(":")
                if sep and key.strip() == name:
                    value = rest.split("#", 1)[0].strip().strip('"')
                    if value:
                        return value
        except OSError:
            continue
    return None


def task_blocks(root):
    """Принятый граф: id → (блок, статус), первые четыре колонки стабильны."""
    try:
        text = (Path(root) / "tasks.md").read_text(encoding="utf-8")
    except OSError:
        return {}
    return {tid: (block.strip(), status.strip()) for tid, block, status in re.findall(
        r"^\|\s*(T\d{3,})\s*\|([^|]*)\|[^|]*\|([^|]*)\|", text, re.M)}


def live_block_copies(root):
    """Копии блоков текущей волны, подтверждённые графом и конвенцией fabrica.

    Само наличие git worktree (или совпадение префикса имени) не означает,
    что здесь идёт блок. Принятые/отменённые блоки граф больше не занимает.
    """
    active = {block for block, status in task_blocks(root).values()
              if status == "in_progress" and block != CHORES_BLOCK}
    out = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"],
                         capture_output=True, text=True, timeout=10)
    if out.returncode:
        return set()
    blocks = set()
    for entry in out.stdout.strip().split("\n\n"):
        fields = dict(line.split(" ", 1) for line in entry.splitlines() if " " in line)
        path = Path(fields.get("worktree", ""))
        branch = fields.get("branch", "").removeprefix("refs/heads/feat/")
        if (branch in active and fields.get("branch") == "refs/heads/feat/" + branch
                and path.resolve() != Path(root).resolve()
                and path.name == Path(root).name + "-" + branch and path.is_dir()):
            blocks.add(branch)
    return blocks


def active_project(kb, payload):
    """Только явный cwd и свежий маркер этой сессии; промпт не источник проекта."""
    cwd, session = payload.get("cwd"), payload.get("session_id")
    if not isinstance(cwd, str) or not cwd or not isinstance(session, str) or not session:
        return None
    root = kb.project_root(cwd)
    marker = kb.read_marker(kb.marker_path(root))
    if (not isinstance(marker, dict) or marker.get("session_id") != session
            or marker.get("project") != str(root) or marker.get("released_at")
            or marker.get("released_reason")):
        return None
    try:
        age = datetime.now() - datetime.fromisoformat(marker["started_at"])
        if age.total_seconds() < 0 or age > kb.MARKER_MAX_AGE:
            return None
    except (KeyError, TypeError, ValueError):
        return None
    return root


def free_memory_pct():
    """Свободная память по `memory_pressure` (macOS); не узнали — None."""
    try:
        out = subprocess.run(["memory_pressure"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    for line in out.splitlines():
        if "free percentage" in line:
            try:
                return int(line.rsplit(":", 1)[1].strip().rstrip("%"))
            except ValueError:
                return None
    return None


def launched_role(payload: dict) -> str:
    """Роль агента, которого запускают этим вызовом.

    Это не роль вызывающего (её знает `guard-image-reads.py`), а поле
    `subagent_type` в параметрах самого вызова: харнесс кладёт туда имя роли,
    которую просят поднять. Нет поля — пустая строка: принадлежность к стройке не доказана.
    """
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return ""
    role = tool_input.get("subagent_type")
    return role if isinstance(role, str) else ""


# Незаполненное поле шаблона брифа: `{{port range}}`, `{{language}}`.
PLACEHOLDER = re.compile(r"\{\{[^{}\n]*[^{}\n\W\d_][^{}\n]*\}\}")



def unfilled_placeholders(payload: dict):
    """Различные `{{…}}` в брифе, в порядке появления."""
    tool_input = payload.get("tool_input")
    prompt = tool_input.get("prompt") if isinstance(tool_input, dict) else None
    if not isinstance(prompt, str):
        return []
    return list(dict.fromkeys(PLACEHOLDER.findall(prompt)))


def deny(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }, ensure_ascii=False))


def inform(context: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "additionalContext": context,
        }
    }, ensure_ascii=False))


# В графе задач служебные дела помечены блоком `chores`: оснастка, форматы
# отчётов, журналы, переезды на новые правила системы. Правило «задачи с блоком
# chores агенту не отдаются» стоит в скилле стройки текстом — и текстом же было
# нарушено 17.09.2026: волна ушла на планку числа тестов, пока пять продуктовых
# задач стояли, а владелец обнаружил это сам и спросил, где работа. Отсюда
# проверка: не новое ограничение, а уже принятое правило, ставшее проверяемым.
CHORES_BLOCK = "chores"
TASK_ID = re.compile(r"\bT\d{3,}\b")
# Строка графа: | T012 | core | — | todo | ... |
TASK_ROW = re.compile(r"^\|\s*(T\d{3,})\s*\|\s*([^|]+?)\s*\|", re.M)


def brief_task_ids(payload: dict):
    """Идентификаторы задач, названные в брифе запускаемого агента."""
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return []
    prompt = tool_input.get("prompt")
    if not isinstance(prompt, str):
        return []
    seen, ids = set(), []
    for tid in TASK_ID.findall(prompt):
        if tid not in seen:
            seen.add(tid)
            ids.append(tid)
    return ids


def all_tasks_are_chores(payload: dict, root) -> bool:
    """Правда, когда все узнанные задачи брифа — служебные.

    Скупость здесь та же, что у всего сторожа: не нашли в брифе ни одного
    идентификатора, не нашли граф, не нашли в графе ни одной из названных задач —
    значит неизвестно, а неизвестное не запрещается.
    """
    ids = brief_task_ids(payload)
    if not ids:
        return False
    try:
        text = (Path(root) / "tasks.md").read_text(encoding="utf-8")
    except Exception:
        return False
    blocks = {tid: block for tid, block in TASK_ROW.findall(text)}
    known = [blocks[tid] for tid in ids if tid in blocks]
    if not known:
        return False
    return all(block.strip() == CHORES_BLOCK for block in known)


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:
        return 0
    if not isinstance(payload, dict) or payload.get("tool_name") not in AGENT_TOOLS:
        return 0
    if launched_role(payload) not in BLOCK_ROLES:
        return 0

    # Только блок-агент: в чужих запусках `{{…}}` может быть обычным текстом.
    if launched_role(payload) in BLOCK_ROLES:
        left = unfilled_placeholders(payload)
        if left:
            deny("В брифе блок-агента остались незаполненные поля: "
                 + ", ".join(left) + ". Шаблон `block-agent-brief.md` "
                 "заполняется руками, и пропущенное поле дошло бы до агента "
                 "как есть: заполни и запусти снова.")
            return 0

    try:
        kb = load_keep_building()
        root = active_project(kb, payload)
    except Exception:
        return 0
    if root is None:
        return 0

    if all_tasks_are_chores(payload, root):
        deny("Все задачи этого запуска — служебные (блок `chores` в tasks.md). "
             "Такие задачи блок-агенту не отдаются: их делает диспетчер, и они "
             "не бывают содержанием волны. Возьми в волну продуктовую задачу — "
             "тогда служебные едут вместе с ней; либо сделай их сам, если это "
             "мелочь по дороге; либо вынеси владельцу списком, если это заход "
             "работы. Правило и причина — в скилле стройки, раздел «Ради чего "
             "всё это».")
        return 0

    limit = int(setting("max_parallel_blocks") or DEFAULT_MAX_PARALLEL_BLOCKS)
    active = live_block_copies(root)
    tasks = task_blocks(root)
    requested = {tasks[tid][0] for tid in brief_task_ids(payload) if tid in tasks}
    # Копия запускаемого блока могла быть создана до вызова Agent: не считать
    # её второй раз. Неизвестный блок всё равно занимает один новый слот.
    copies = len(active | requested) if requested else len(active) + 1
    if copies > limit:
        deny(f"Блоков с учётом запуска {copies}, а на этой машине можно не больше {limit} "
             "(`max_parallel_blocks` в профиле). 14.10.2026 волна из шести блоков на "
             "Маке с 16 ГБ съела всю память и 20 ГБ свопа — машина встала и ушла в "
             "перезагрузку. Сначала дождись сдачи и отрази её в tasks.md, потом запускай следующий.")
        return 0
    free = free_memory_pct()
    if free is not None and free < MIN_FREE_MEMORY_PCT:
        deny(f"Свободной памяти {free}% — меньше {MIN_FREE_MEMORY_PCT}%. Новый блок "
             "сейчас положит машину: дождись, пока сдадутся идущие, и посмотри, что "
             "держит память (`ps -axo rss,comm | sort -rn | head`).")
        return 0

    inform(
        "Волна идёт до отказа по лимиту, а не до предсказания: остаток окна "
        "этой сессии неизвестен никому (решение владельца 25.09.2026). Значит "
        "цена обрыва должна быть мала — потребуй в брифе коммит И ПУШ после "
        "каждой закрытой задачи. Тогда отказ стоит последней задачи, а не блока: "
        "20.09.2026 волна из двух блоков умерла в одну минуту посреди действия, и "
        "уцелело ровно то, что было в origin."
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        # Сломанный сторож обязан быть незаметным: он запрещает запуск работы, и
        # его отказ не должен превращаться в отказ строить.
        sys.exit(0)
