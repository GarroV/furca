#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob

FURCA_HOME="$(cd "$(dirname "$0")/.." && pwd)"
# По умолчанию проверяются реальные скиллы репо; аргумент — каталог с копией
# (используется негативными прогонами на испорченных копиях).
SKILLS_DIR="${1:-$FURCA_HOME/skills}"
MAX_DESCRIPTION=1024

fail() { echo "FAIL: $1"; exit 1; }

found=0
for dir in "$SKILLS_DIR"/*/; do
  name="$(basename "${dir%/}")"
  skill="${dir}SKILL.md"
  [[ -f "$skill" ]] || fail "[$name] нет файла SKILL.md"
  found=1

  # 1. Шапка: name обязателен и обязан совпадать с именем каталога — иначе
  # харнесс и install.sh расходятся в том, как называется команда.
  [[ "$(sed -n '1p' "$skill")" == "---" ]] || fail "[$name] SKILL.md не начинается с YAML-шапки"
  # `|| true` обязателен: без него grep без совпадения роняет скрипт через set -e
  # раньше, чем выполнится проверка ниже, и тест падает молча, без диагностики.
  declared="$(sed -n '2,20p' "$skill" | grep -m1 '^name:' | sed 's/^name: *//' | tr -d '\r' || true)"
  [[ -n "$declared" ]] || fail "[$name] в шапке нет поля name"
  [[ "$declared" == "$name" ]] || fail "[$name] name в шапке ($declared) не совпадает с именем каталога"

  # 2. Описание: по нему модель решает, вызывать скилл или нет. Пустое описание
  # означает, что скилл не найдётся никогда.
  description="$(sed -n '2,20p' "$skill" | grep -m1 '^description:' | sed 's/^description: *//' || true)"
  [[ -n "$description" ]] || fail "[$name] в шапке нет поля description"
  desc_len="${#description}"
  (( desc_len <= MAX_DESCRIPTION )) || fail "[$name] description длиной $desc_len символов, лимит $MAX_DESCRIPTION"

  # 3. Все пути к шаблонам и тестам, которые скилл называет, обязаны
  # существовать. Это защита от молчаливого дрифта: переименовали шаблон —
  # скилл продолжает ссылаться на старое имя и ломается только в бою.
  while IFS= read -r ref; do
    [[ -z "$ref" ]] && continue
    target="$FURCA_HOME/$ref"
    if [[ "$ref" == */ ]]; then
      [[ -d "$target" ]] || fail "[$name] ссылается на несуществующий каталог: $ref"
    else
      [[ -e "$target" ]] || fail "[$name] ссылается на несуществующий файл: $ref"
    fi
  done < <(grep -ohE '\b(templates|test|agents)/[A-Za-z0-9_./-]*' "$skill" | sed 's/\.$//' | sort -u)

  echo "PASS: $name"
done

(( found == 1 )) || fail "не найдено ни одного скилла в $SKILLS_DIR"

# 3a. Скиллы, создающие задачи на GitHub, обязаны ссылаться на стандарт трекера.
# Без него тон и состав задачи задаёт каждый агент заново: в беклоге появлялись
# цитаты из переписки владельца, имена рабочей инфраструктуры и описания
# персональных данных — а трекер читают посторонние.
for creator in fabrica ordo; do
  skill="$SKILLS_DIR/$creator/SKILL.md"
  [[ -f "$skill" ]] || continue
  grep -qF 'templates/issue-style.md' "$skill" || \
    fail "[$creator] создаёт задачи на GitHub, но не ссылается на templates/issue-style.md"
done

# 3b. Правила, добытые живыми прогонами. Проверяются по существу, а не по
# заголовку раздела: раздел можно переименовать, а вот исчезновение самой строки
# означает, что диспетчер снова повторит уже измеренный отказ. Каждая строка
# стоила отдельного разбора — сплошной `git add`, забравший чужой файл в чужой
# коммит, и стенды снятых копий, работавшие сутками после сдачи блока.
declare -a BUILD_RULES=(
  'git diff --cached --name-only'  # состав индекса сверяется до коммита
  'git add .`'                     # сплошной add назван запрещённым, а не «нежелательным»
  'restore that copy'               # после проверки порчей файл восстанавливают копией, не git
  'before deleting the folder'              # стенд блока гасится, пока compose-файл ещё доступен
  'docker compose ls'              # осиротевшие стенды ищутся на старте прогона
  'in a fresh clone'               # тесты приёмки гоняются в клоне, а не в рабочей копии
  'Green worktree/red clone means not accepted'       # расхождение клона и копии означает «блок не принят»
  'Reconcile executed, skipped, and'                # приёмка читает состав прогона, а не код возврата
  'including failures and'  # сверка со спекой обязана щупать отказы и права
  'Also exercise affected spec scenarios'       # частичная сверка идёт на приёмке блока, не только в конце
  'caffeinate'                     # машина не засыпает, пока работают фоновые агенты
  'Log only proven causes'             # в журнал идёт проверенная причина, а не правдоподобная версия
  'Sleep failure does not consume'              # обрыв по сну — отказ среды, а не негодный результат
  'raced a live executor'             # перед правкой файлов блока проверяется, не работает ли субагент
  'Dispatcher completion instead of return'            # мелкая доводка описана как штатный путь рядом с возвратом
  'log why, alert under the protocol'                    # «нечего брать» отличается от «граф протух»
  'establish and label the baseline' # правило, введённое посреди стройки, не валит её задним числом
  'Channel silence is not owner silence'    # неответ канала не записывается как молчание владельца
  'Review the exact criteria due in this stage'         # приёмка спрашивает пункты этапа, а не всего блока
  'second listener took'          # 503 polling down на старте отличается от «канала нет»
  'Screen changes require reference comparison'            # экран блока сверяется с нарисованным, а не «похоже»
  'reference module needs a block/tasks mapping'            # модуль эталона без блока стройка не увидит
  'Prove the gate with corruption'        # зелёный гейт может честно считать не ту копию
  'Copy non-git data rather than symlinking'         # симлинк на данные ломает относительные пути молча
  'Use the declared command'       # приёмка не собирает команду прогона сама
  'Check buildability'             # стройка не идёт по пакету, по которому нечего строить
  'Show human-visible changes to the owner'           # блок, изменивший видимое человеку, показывается картинкой
  'Require executable provider/consumer contract checks'      # блоки идут параллельно и не видят друг друга
  'New requirements unknown to older projects do not halt' # правило новее проекта заводит задачу, а не стопорит
  'do not assign the affected block'           # красный пакет тормозит свой блок, а не всю стройку
  'Reread T/Q files before assigning numbers'           # номер записи берётся из файла, а не из памяти: писателей двое
  'Use profile `worktrees_root`'   # копия блока селится в объявленное место, а не рядом с деревом
  'Stop non-Docker processes before deletion'                  # стенд копии — не только контейнер: дев-сервер переживает папку
  'Verify cleanup rather than assuming it' # копия убрана — доказывается тремя пустыми выводами, а не намерением
  '`stand_host`'                   # площадка стендов читается из настроек: без неё бриф значит «поднимай здесь»
  'A local stand despite a remote host'   # оснащение копии проверяет, где встал стенд, а не верит брифу
  'ssh <stand_host> "docker compose ls' # осиротевшие и снятые стенды ищутся на площадке, а не только здесь
  'furca-accept'                   # код стенда приёмки едет служебной веткой: пуш основной — раскатка
  'Complexity: hard'               # сложный блок идёт на opus: ошибка в ядре молчаливая и дорогая
  'model: "opus"'                  # модель hard-блока и эскалации передаётся явно: определение их не различает
  'Escalation after two acceptance returns'  # эскалация: два возврата на Sonnet — следующий запуск на opus
)
# Площадка стендов объявлена в дефолтах: скилл читает ключ, которого в
# настройках нет, — и молча получает «пусто», то есть стенды на машине стройки,
# где они могут быть запрещены (#161). Путь к дефолтам можно подменить для
# негативного прогона на испорченной копии.
config_defaults="${FURCA_CONFIG_DEFAULTS:-$FURCA_HOME/config.defaults.md}"
grep -qE '^stand_host:' "$config_defaults" || \
  fail "config.defaults.md — не объявлен ключ stand_host (площадка стендов блоков)"

build_skill="$SKILLS_DIR/fabrica/SKILL.md"
if [[ -f "$build_skill" ]]; then
  for rule in "${BUILD_RULES[@]}"; do
    grep -qF -- "$rule" "$build_skill" || {
      echo "FAIL: fabrica — потеряно правило, добытое прогоном: ${rule}"
      exit 1
    }
  done
fi

# Машинный отчёт прогона — стык трёх команд: ordo объявляет его формат вместе
# с конфигами гейтов, admissio называет его частью роли «тесты», приёмка
# в fabrica его читает. Выпадение любого звена возвращает гейт к коду возврата,
# который не отличает двести выполненных проверок от нуля зарегистрированных.
for pair in "ordo|writing a machine report" "admissio|machine-readable run report format" \
            "ordo|caffeinate" "cursus|has the graph fallen behind the tracker" "cursus|Display, never acknowledge." \
            "ordo|screen reference" "ordo|Late design reference" \
            "ordo|scripts/check" "ordo|local hooksPath verification" \
            "missio|Smoke checks must remain repeatable." "missio|**Rollback** — concrete steps" "ordo|depend on a later stage" "ordo|package.test.sh" \
            "cursus|abandoned block worktrees" "cursus|processes surviving their worktree"; do
  IFS='|' read -r skill_name marker <<< "$pair"
  target="$SKILLS_DIR/$skill_name/SKILL.md"
  [[ -f "$target" ]] || continue
  grep -qF -- "$marker" "$target" || \
    fail "[$skill_name] потеряно правило, добытое прогоном: ${marker}"
done

# 4. Чистота ядра: скиллы и шаблоны обязаны работать у любого человека, а не
# только у владельца этой машины. Поэтому в них не должно быть ни зашитого адреса
# конкретного репозитория (`--repo владелец/имя`), ни абсолютных путей в домашний
# каталог. Имя владельца в проверке намеренно не упоминается — иначе оно само
# оказалось бы прописано в ядре. Адрес репозитория системы определяется из remote,
# личные пути живут в профиле пользователя.
# channel/ тоже ядро: он разворачивается у любого, кто поставит систему, поэтому
# ни чужих адресов репозиториев, ни абсолютных домашних путей в нём быть не должно.
# Файл baseline попадает в этот же список: AITriage записывает в него абсолютный
# путь до файла с находкой, а репозиторий общий — путь и утечёт, и не сработает на
# чужой машине. Сопоставление идёт по хешу, поэтому относительный путь безопасен.
for scope in "$SKILLS_DIR" "$FURCA_HOME/templates" "$FURCA_HOME/channel" "$FURCA_HOME/agents" "$FURCA_HOME/.aitriage-baseline.json"; do
  [[ -e "$scope" ]] || continue

  # Скомпилированный питон (`__pycache__/*.pyc`) в git не лежит, но на диске
  # оказывается после любого прогона и хранит абсолютные пути сборки — проверка
  # ловила их и краснела на ровном месте, при целом исходнике. Смотрим только
  # текстовые файлы и мимо кэша интерпретатора.
  SCAN=(-rnE -I --exclude-dir=__pycache__ --exclude=*.pyc)

  hardcoded_repo="$(grep "${SCAN[@]}" -- '--repo[= ]+[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+' "$scope" || true)"
  [[ -z "$hardcoded_repo" ]] || {
    echo "FAIL: зашит конкретный репозиторий (адрес определяется из remote, а не пишется в ядро):"
    echo "$hardcoded_repo"
    exit 1
  }

  home_path="$(grep "${SCAN[@]}" -- '(/Users/|/home/)[A-Za-z0-9]' "$scope" || true)"
  [[ -z "$home_path" ]] || {
    echo "FAIL: абсолютный путь в домашний каталог (личное живёт в профиле пользователя):"
    echo "$home_path"
    exit 1
  }

  # Путь с буквой диска или UNC — всегда чья-то конкретная машина. Ловится
  # отдельно от домашних путей: прошлая проверка искала только `/Users/` и
  # `/home/`, поэтому `C:\projects\...` в инструкции по каналу прожил незамеченным.
  machine_path="$(grep -rnE -- '([A-Za-z]:\\|\\\\[A-Za-z0-9])' "$scope" || true)"
  [[ -z "$machine_path" ]] || {
    echo "FAIL: путь на конкретной машине (в ядре пути параметризуются):"
    echo "$machine_path"
    exit 1
  }

  # Имена личной инфраструктуры владельца (его серверов, сетей, соседних
  # проектов) в ядре недопустимы, но перечислять их в самом ядре нельзя — они бы
  # тогда в нём и оказались. Поэтому список лежит у владельца:
  # ~/.claude/furca/private-names.txt, по одному слову в строке, регистр не важен.
  # Нет файла — проверка пропускается с явной строкой, а не молча.
  private_names="${FURCA_PRIVATE_NAMES:-$HOME/.claude/furca/private-names.txt}"
  if [[ -f "$private_names" ]]; then
    while IFS= read -r name; do
      name="$(echo "$name" | sed 's/#.*//' | xargs || true)"
      [[ -z "$name" ]] && continue
      hit="$(grep -rniF -- "$name" "$scope" || true)"
      [[ -z "$hit" ]] || {
        echo "FAIL: в ядре имя личной инфраструктуры (перечислено в $private_names):"
        echo "$hit"
        exit 1
      }
    done < "$private_names"
  else
    echo "NOTE: нет $private_names — имена личной инфраструктуры не проверяются"
  fi
done

# 5. Имена личной инфраструктуры не должны попадать и в документацию: репозиторий
# публичный, а доки читают снаружи. Проверка отделена от чистоты ядра — там
# запрещены ещё и зашитый адрес репозитория и абсолютные пути, а README обязан
# называть адрес клонирования и `~/.claude/...`. Повод: ревизия 26.08.2026 нашла
# в docs/ имя домашнего сервера, а в замере по тестам — имена шестнадцати личных и
# рабочих репозиториев вместе с их состоянием.
private_names="${FURCA_PRIVATE_NAMES:-$HOME/.claude/furca/private-names.txt}"
if [[ -f "$private_names" ]]; then
  for scope in "$FURCA_HOME/docs" "$FURCA_HOME/README.md"; do
    [[ -e "$scope" ]] || continue
    while IFS= read -r name; do
      name="$(echo "$name" | sed 's/#.*//' | xargs || true)"
      [[ -z "$name" ]] && continue
      hit="$(grep -rniF -- "$name" "$scope" || true)"
      [[ -z "$hit" ]] || {
        echo "FAIL: в документации имя личной инфраструктуры (перечислено в $private_names):"
        echo "$hit"
        exit 1
      }
    done < "$private_names"
  done
else
  echo "NOTE: нет $private_names — имена личной инфраструктуры в документации не проверяются"
fi

echo "PASS"
