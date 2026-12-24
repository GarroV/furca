#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob

FURCA_HOME="$(cd "$(dirname "$0")/.." && pwd)"

id_in_list() {
  # $1 = искомый id, $2 = список id (по одному на строку)
  grep -qxF "$1" <<< "$2"
}

# Only declaration IDs count; references in a section title do not define IDs.
defined_decisions() {
  sed -nE \
    -e 's/^\| *(D[0-9]+|D-[0-9a-f]{32}) *\|.*/\1/p' \
    -e 's/^#{1,6}[[:space:]]+(D[0-9]+|D-[0-9a-f]{32})([[:space:]:.].*|$)/\1/p' "$1"
}

# Ссылка с явным префиксом системы («FURCA D129», «правило системы D129») — это
# решение системы, а не проекта: в decisions.md проекта его нет и быть не должно.
# Такие вхождения вырезаются до поиска ссылок на решения проекта (#374).
strip_system_decision_refs() {
  sed -E 's/(FURCA|FORGE|[Сс]истем[аыеу]?|system)[[:space:]]+(D[0-9]+|D-[0-9a-f]{32})//g'
}

# Прогоняет все проверки ссылочной целостности по одной фикстуре.
# Завершает весь скрипт (exit 1) при первом найденном нарушении.
# Прячет трубы, которые разделителями не являются: экранированные (\|) и стоящие
# внутри inline-кода. Подменяются на \x01 — символ, которого в тексте не бывает.
mask_pipes() {
  python3 -c '
import re, sys
row = sys.argv[1]
row = row.replace("\\|", "\x01")
row = re.sub(r"`[^`]*`", lambda m: m.group(0).replace("|", "\x01"), row)
sys.stdout.write(row)
' "$1"
}

# Возвращает спрятанные трубы на место — чтобы подсказка показывала поля так, как
# они выглядят в файле.
unmask_pipes() {
  tr '\001' '|'
}

check_fixture() {
  local FIXTURE="$1"
  local TASKS="$FIXTURE/tasks.md"
  local QUESTIONS="$FIXTURE/docs/furca/questions.md"
  local DECISIONS="$FIXTURE/docs/furca/decisions.md"
  local PROGRESS="$FIXTURE/progress.md"

  for f in "$TASKS" "$QUESTIONS" "$DECISIONS" "$PROGRESS"; do
    [[ -f "$f" ]] || { echo "FAIL: [$FIXTURE] файл не найден: $f"; exit 1; }
  done

  # Журнал не может быть датирован будущим. Время в строку подставляет модель, а
  # своего времени она не знает: на одном заходе журнал обгонял часы на 25 минут
  # (#77), на другом — на 2 ч 40 мин, уводя записи в следующие сутки (#115).
  # Хронология журнала — то, по чему восстанавливают картину захода: сколько шла
  # волна, когда блок встал. Опережающая запись ломает ровно это и выглядит при
  # этом правдоподобно, поэтому ловится машиной, а не глазами.
  local now future_entries
  now="$(date '+%Y-%m-%d %H:%M')"
  future_entries="$(grep -oE '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}' "$PROGRESS" \
    | awk -v now="$now" '$0 > now' | head -3 || true)"
  if [[ -n "$future_entries" ]]; then
    echo "FAIL: [$FIXTURE] progress.md: запись датирована будущим (сейчас $now):"
    echo "$future_entries" | sed 's/^/  /'
    echo "  Время берётся из системных часов: date '+%Y-%m-%d %H:%M'"
    exit 1
  fi

  # id, реально определённые в каждом файле (только строки таблицы вида "| Xnnn |
  # ...", закомментированные строки-примеры <!-- --> в счёт не идут).
  local task_ids question_ids decision_ids
  task_ids="$(grep -oE '^\| *T[0-9]{3} *\|' "$TASKS" | grep -oE 'T[0-9]{3}' || true)"
  question_ids="$(grep -oE '^\| *Q[0-9]{3} *\|' "$QUESTIONS" | grep -oE 'Q[0-9]{3}' || true)"
  decision_ids="$(defined_decisions "$DECISIONS")"

  # id обязан быть один на запись. Пишут в файлы состояния двое: сессия владельца
  # и диспетчер идущей стройки, а «следующий свободный номер» каждый берёт по
  # тому, что видит у себя. 06.09.2026 на живом проекте так появились два
  # D032, два D033, два T074 и два T075; git слил это без конфликта — строки
  # легли в разные места таблицы.
  #
  # Ловить обязана машина: ссылочная целостность после такого слияния остаётся
  # ЗЕЛЁНОЙ. Ссылки разрешаются — только не туда: `Q003 → D032` показывал уже на
  # чужое решение, и граф выглядел здоровым, пока владелец не прочитал текст.
  local dup_ids
  for pair in "$TASKS:T" "$QUESTIONS:Q" "$DECISIONS:D"; do
    local file="${pair%:*}" letter="${pair##*:}"
    if [[ "$letter" == D ]]; then
      dup_ids="$(defined_decisions "$file" | sort | uniq -d)"
    else
      dup_ids="$(grep -oE "^\| *${letter}[0-9]{3} *\|" "$file" | grep -oE "${letter}[0-9]{3}" \
        | sort | uniq -d || true)"
    fi
    if [[ -n "$dup_ids" ]]; then
      echo "FAIL: [$FIXTURE] ${file#$FIXTURE/}: один id занят дважды: $(echo "$dup_ids" | tr '\n' ' ')"
      echo "      Так выглядит запись двух сессий сразу: каждая взяла «следующий свободный»"
      echo "      по своему состоянию файла, а git слил строки без конфликта."
      echo "      Ссылки при этом разрешаются — но не туда, и проверка целостности молчит."
      echo "      Развести: более поздние записи переименовать и обновить все ссылки на них"
      echo "      (tasks.md, questions.md, decisions.md, progress.md, CHANGELOG.md)."
      exit 1
    fi
  done

  # Проверка 0: строки задач и вопросов соответствуют числу колонок заголовка.
  # Неэкранированная труба в тексте задачи (`/api/demo/enter|reset`) даёт лишнюю
  # колонку: issue и этап сдвигаются, а зеркалирование в трекер по регулярному
  # выражению молча пропускает такую задачу. Живой случай — T021 на LANX: 31 из 32
  # создана, проверка целостности зелёная. Экранированные (\|) и стоящие в
  # inline-коде трубы разделителями не считаются (mask_pipes).
  local hdr hdr_cols trow_m tcols tid_c table row_prefix row_no
  for table in "$TASKS" "$QUESTIONS"; do
    row_prefix=T
    [[ "$table" == "$QUESTIONS" ]] && row_prefix=Q
    hdr="$(grep -m1 -E '^\| *id *\|' "$table" || true)"
    if [[ -n "$hdr" ]]; then
      hdr_cols="$(awk -F'|' '{print NF-2}' <<< "$(mask_pipes "$hdr")")"
      while IFS= read -r trow; do
        [[ -z "$trow" ]] && continue
        row_no="${trow%%:*}"
        trow="${trow#*:}"
        trow_m="$(mask_pipes "$trow")"
        tcols="$(awk -F'|' '{print NF-2}' <<< "$trow_m")"
        if [[ "$tcols" != "$hdr_cols" ]]; then
          tid_c="$(awk -F'|' '{print $2}' <<< "$trow_m" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
          echo "FAIL: [$FIXTURE] ${table##*/} ($tid_c), строка $row_no: колонок $tcols вместо $hdr_cols, как в заголовке"
          echo "      Чаще всего в тексте задачи стоит «|» — экранируй как \\| или убери."
          echo "      Лишний разделитель ищи здесь (каждое поле с новой строки):"
          awk -F'|' '{for (i = 2; i < NF; i++) printf "        %d: %s\n", i - 1, $i}' <<< "$trow_m" \
            | unmask_pipes
          exit 1
        fi
      done < <(grep -nE "^\\| *${row_prefix}[0-9]{3} *\\|" "$table" || true)
    fi
  done

  # Проверка 1: все id из колонки "блокирует" (questions.md) существуют в tasks.md
  local row qid blocks_field refs ref
  while IFS= read -r row; do
    [[ -z "$row" ]] && continue
    row="$(mask_pipes "$row")"
    qid="$(awk -F'|' '{print $2}' <<< "$row" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    blocks_field="$(awk -F'|' '{print $4}' <<< "$row" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    [[ -z "$blocks_field" || "$blocks_field" == "—" ]] && continue
    IFS=',' read -ra refs <<< "$blocks_field"
    for ref in "${refs[@]}"; do
      ref="$(echo "$ref" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
      [[ -z "$ref" ]] && continue
      if ! id_in_list "$ref" "$task_ids"; then
        echo "FAIL: [$FIXTURE] questions.md ($qid): в колонке «блокирует» указана несуществующая задача $ref"
        exit 1
      fi
    done
  done < <(grep -E '^\| *Q[0-9]{3} *\|' "$QUESTIONS" || true)

  # Статус задачи — из объявленного перечня, и ничего кроме. Перечень парсят
  # стройка и сводка, поэтому незнакомое значение не «странность в тексте», а
  # задача, которая выпадает из всех счётчиков молча. Отдельно нужен `cancelled`:
  # снятая решением задача не сделана и не падала, и пока статуса не было, она
  # стояла в `failed` — на живом проекте две недели, всё это время показываясь
  # владельцу как провал (#112).
  local trow tstatus tid_s
  while IFS= read -r trow; do
    [[ -z "$trow" ]] && continue
    tstatus="$(awk -F'|' '{print $5}' <<< "$trow" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    case "$tstatus" in
      todo|in_progress|done|failed|cancelled) ;;
      blocked:Q[0-9][0-9][0-9]) ;;
      *)
        tid_s="$(awk -F'|' '{print $2}' <<< "$trow" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
        echo "FAIL: [$FIXTURE] tasks.md ($tid_s): статус «${tstatus}» не из перечня"
        echo "      Допустимы: todo, in_progress, done, failed, cancelled, blocked:Qnnn."
        echo "      Задача, снятая решением, — cancelled со ссылкой на решение в тексте,"
        echo "      а не failed (это провал, которого не было) и не done (работы не было)."
        exit 1
        ;;
    esac
  done < <(grep -E '^\| *T[0-9]{3} *\|' "$TASKS" || true)

  # Проверка 2: все blocked:Qnnn в tasks.md существуют в questions.md
  local qref
  while IFS= read -r qref; do
    [[ -z "$qref" ]] && continue
    if ! id_in_list "$qref" "$question_ids"; then
      echo "FAIL: [$FIXTURE] tasks.md ссылается на несуществующий вопрос blocked:$qref"
      exit 1
    fi
  done < <(grep -oE 'blocked:Q[0-9]{3}' "$TASKS" | grep -oE 'Q[0-9]{3}' || true)

  # Проверка 3: все ссылки Dnnn (например, в "ответ" вопроса со статусом auto)
  # существуют в decisions.md
  local dref
  while IFS= read -r dref; do
    [[ -z "$dref" ]] && continue
    if ! id_in_list "$dref" "$decision_ids"; then
      echo "FAIL: [$FIXTURE] найдена ссылка на несуществующее решение $dref"
      exit 1
    fi
  done < <(cat "$TASKS" "$QUESTIONS" "$PROGRESS" | strip_system_decision_refs \
    | grep -oE '(D[0-9]+|D-[0-9a-f]{32})' || true)

  # Explicit append-only cancellation links; historical prose is not interpreted.
  python3 "$FURCA_HOME/templates/state/check-decision-links.py" "$TASKS" "$DECISIONS"

  # Проверка 4: все id из колонки "зависит от" (tasks.md) существуют в tasks.md
  local tid deps_field deps dep
  while IFS= read -r row; do
    [[ -z "$row" ]] && continue
    tid="$(awk -F'|' '{print $2}' <<< "$row" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    deps_field="$(awk -F'|' '{print $4}' <<< "$row" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    [[ -z "$deps_field" || "$deps_field" == "—" ]] && continue
    IFS=',' read -ra deps <<< "$deps_field"
    for dep in "${deps[@]}"; do
      dep="$(echo "$dep" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
      [[ -z "$dep" ]] && continue
      if ! id_in_list "$dep" "$task_ids"; then
        echo "FAIL: [$FIXTURE] tasks.md ($tid): в колонке «зависит от» указана несуществующая задача $dep"
        exit 1
      fi
    done
  done < <(grep -E '^\| *T[0-9]{3} *\|' "$TASKS" || true)

  # Проверка 5: у каждого блока, который уже работал (есть задача в статусе
  # in_progress/done/failed), в progress.md есть запись о запуске с ролью и
  # моделью. Без неё не видно, какой ролью и какой моделью шла работа: именно так
  # роль исполнителя не запускалась две стройки подряд и никто этого не замечал.
  #
  # Требование не задним числом: оно действует с той строки журнала, где стоит
  # маркер формата. Журнал без маркера велся до появления правила — блоки в нём
  # проверять не по чему, и валить из-за этого работающую стройку нельзя (красная
  # проверка по контракту скилла означает «стоп»). Пропуск не молчаливый: о нём
  # печатается строка.
  local marker_line
  # `|| true` обязателен: без совпадения grep возвращает 1, а под `set -e` с
  # `pipefail` это убивает весь прогон молча — с пустым выводом и кодом 1.
  # Два написания маркера: английское — канон, русское — журналы, начатые раньше
  # перевода ядра. Перевод не должен молча отключать проверку на живом проекте.
  marker_line="$(grep -nE 'Формат журнала: с этой строки каждый запуск агента записывается с ролью и моделью|Log format: from this line on, every agent launch is recorded with its role and model' "$PROGRESS" | head -1 | cut -d: -f1 || true)"

  if [[ -z "$marker_line" ]]; then
    echo "NOTE: [$FIXTURE] в progress.md нет маркера формата — записи о запуске не проверяются (журнал до правила)"
  else
    local worked_blocks block first_mention
    worked_blocks="$(grep -E '^\| *T[0-9]{3} *\|' "$TASKS" \
      | awk -F'|' '{gsub(/^ +| +$/,"",$3); gsub(/^ +| +$/,"",$5);
                    if ($3 != "chores" && ($5 == "in_progress" || $5 == "done" || $5 == "failed")) print $3}' \
      | sort -u)"
    while IFS= read -r block; do
      [[ -z "$block" ]] && continue
      # Блок, начатый до маркера, под правило не попадает: его запуска в журнале
      # быть не могло.
      first_mention="$(grep -nF "$block" "$PROGRESS" | head -1 | cut -d: -f1 || true)"
      if [[ -n "$first_mention" && "$first_mention" -lt "$marker_line" ]]; then
        continue
      fi
      # Уточнение между именем блока и двоеточием — штатная форма записи: диспетчер
      # называет в ней состав волны («Запущен блок core (T004-T008): роль …») или
      # очередь через запятую («Запущен блок mcp, первая очередь: роль …» — так
      # естественно пишут журнал руками). Требование двоеточия сразу после имени
      # объявляло такую запись отсутствующей и останавливало стройку проекта с
      # корректным журналом — на живом проекте это и случилось с пробелом, а на
      # dodo_audit_service (04.09.2026) — с запятой. Разделитель перед уточнением
      # обязателен: иначе имя блока `web` совпадёт с записью про `web2`.
      if ! grep -qE "(Запущен блок|Block) ${block}([ ,][^:]*)?: (роль|role) [A-Za-z0-9_-]+, (модель|model) [^ ,]+" "$PROGRESS"; then
        echo "FAIL: [$FIXTURE] progress.md: нет записи о запуске блока $block с ролью и моделью"
        exit 1
      fi
    done <<< "$worked_blocks"
  fi

  # Проверка 6: файл состояния, лежащий не по своему каноническому пути.
  # Канон один: `tasks.md` и `progress.md` — в корне проекта, `questions.md` и
  # `decisions.md` — в `docs/furca/`. Двойник по зеркальному пути не ломает
  # ничего сразу и потому опаснее поломки: сессия читает файл по имени, получает
  # не тот, и восстанавливает по нему картину — а перечитывать код ради проверки
  # ей запрещено скиллом стройки. Проверено на живом прогоне (`dodo_pnl_service`,
  # 21.08.2026): рядом с корневым `progress.md` завёлся `docs/furca/progress.md`,
  # журнал уехал в него, корневой отстал на три дня, и заметил это владелец, а не
  # система.
  local canonical wrong
  for pair in "tasks.md:docs/furca/tasks.md" \
              "progress.md:docs/furca/progress.md" \
              "docs/furca/questions.md:questions.md" \
              "docs/furca/decisions.md:decisions.md"; do
    canonical="${pair%%:*}"
    wrong="${pair##*:}"
    if [[ -e "$FIXTURE/$wrong" ]]; then
      echo "FAIL: [$FIXTURE] файл состояния лежит не по своему пути: $wrong (канон — $canonical)."
      echo "      Двойник читается вместо канонического и молча даёт устаревшую картину."
      exit 1
    fi
  done

  # Проверка 7: цикл в зависимостях. Висячая ссылка ловится проверкой 4, но граф
  # может быть ссылочно целым и всё равно нерабочим: задачи, замкнутые в кольцо,
  # не станут доступными никогда, а диспетчер будет честно сообщать «нечего
  # брать». Снаружи это выглядит как законченная стройка.
  local remaining resolved progress_made node node_deps dep_ok
  remaining="$task_ids"
  while [[ -n "$remaining" ]]; do
    progress_made=0
    resolved=""
    while IFS= read -r node; do
      [[ -z "$node" ]] && continue
      node_deps="$(grep -E "^\| *${node} *\|" "$TASKS" | awk -F'|' '{print $4}' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//' || true)"
      dep_ok=1
      if [[ -n "$node_deps" && "$node_deps" != "—" ]]; then
        IFS=',' read -ra deps <<< "$node_deps"
        for dep in "${deps[@]}"; do
          dep="$(echo "$dep" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
          [[ -z "$dep" ]] && continue
          if id_in_list "$dep" "$remaining"; then dep_ok=0; fi
        done
      fi
      if (( dep_ok == 1 )); then progress_made=1; else resolved="$resolved$node\n"; fi
    done <<< "$remaining"
    if (( progress_made == 0 )); then
      echo "FAIL: [$FIXTURE] tasks.md: зависимости замкнуты в цикл, эти задачи не станут доступными никогда:"
      echo "$remaining" | tr '\n' ' '
      echo
      exit 1
    fi
    remaining="$(printf '%b' "$resolved" | sed '/^$/d')"
  done

  # Проверки 8 и 9: состав блоков в графе и в пакете документов обязан совпадать.
  # Источник истины о том, какие блоки есть, — файлы описаний `docs/furca/blocks/*.md`.
  # Оба расхождения тихие и оба измерены на живом прогоне: блок, объявленный без
  # единой задачи, делает заявленную цель недостижимой (диспетчеру нечего раздать,
  # а граф выглядит целым), а блок, который строится без описания в пакете,
  # диспетчер не увидит вовсе — он раздаёт работу по плану. На одном прогоне план
  # знал девять блоков, а журналы велись по двадцати трём.
  local BLOCKS_DIR="$FIXTURE/docs/furca/blocks"
  if [[ ! -d "$BLOCKS_DIR" ]]; then
    echo "NOTE: [$FIXTURE] нет docs/furca/blocks/ — состав блоков не проверяется"
  else
    local declared graph_blocks blk
    declared="$(for f in "$BLOCKS_DIR"/*.md; do [[ -e "$f" ]] || continue; basename "$f" .md; done | sort -u)"
    graph_blocks="$(grep -E '^\| *T[0-9]{3} *\|' "$TASKS" \
      | awk -F'|' '{gsub(/^ +| +$/,"",$3); if ($3 != "chores" && $3 != "") print $3}' | sort -u)"

    while IFS= read -r blk; do
      [[ -z "$blk" ]] && continue
      grep -qxF "$blk" <<< "$graph_blocks" || {
        echo "FAIL: [$FIXTURE] блок $blk объявлен в docs/furca/blocks/, но в графе нет ни одной его задачи"
        echo "      Цель, ради которой он заведён, недостижима: диспетчеру нечего раздать."
        exit 1
      }
    done <<< "$declared"

    while IFS= read -r blk; do
      [[ -z "$blk" ]] && continue
      grep -qxF "$blk" <<< "$declared" || {
        echo "FAIL: [$FIXTURE] блок $blk есть в графе задач, но не объявлен в docs/furca/blocks/"
        echo "      Диспетчер раздаёт работу по пакету документов — этот блок он не увидит."
        exit 1
      }
    done <<< "$graph_blocks"
  fi

  # Проверка 10: строки решений соответствуют объявленному формату. Файл открыт
  # предупреждением «формат строк не менять — его парсят fabrica и
  # cursus», но до сих пор ничто это не проверяло. Живой случай: запись
  # сделана по схеме (id, дата, кто, решение, задачи) — на колонку больше
  # объявленной, — и колонки сдвинулись. Ошибка молчаливая: сводка не падает, она
  # показывает «кто = T170, T171» и решение, начинающееся со слова owner, и
  # читатель решает, что так и надо.
  local drow drow_m did dwho dcols
  while IFS= read -r drow; do
    [[ -z "$drow" ]] && continue
    # Разделителем считается не всякая труба. Труба внутри inline-кода
    # (`x: bytes | None`) и экранированная по правилам Markdown (\|) таблицу не
    # делят — для читателя она целая. Пока проверка резала строку по сырому «|»,
    # сигнатура функции в тексте решения давала «колонок 6 вместо пяти» и валила
    # стройку, а починить строку правильно было нельзя: экранирование проверке
    # не видно, помогало только выкинуть трубу из текста (#90).
    drow_m="$(mask_pipes "$drow")"
    did="$(awk -F'|' '{print $2}' <<< "$drow_m" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    # Столбцов между внешними разделителями ровно пять: id, дата, решение, почему, кто.
    dcols="$(awk -F'|' '{print NF-2}' <<< "$drow_m")"
    if [[ "$dcols" != "5" ]]; then
      echo "FAIL: [$FIXTURE] decisions.md ($did): колонок $dcols вместо пяти (id, дата, решение, почему, кто)"
      echo "      Формат объявлен неизменным — его парсят fabrica и cursus."
      echo "      Лишний разделитель ищи здесь (каждое поле с новой строки):"
      awk -F'|' '{for (i = 2; i < NF; i++) printf "        %d: %s\n", i - 1, $i}' <<< "$drow_m" \
        | unmask_pipes
      exit 1
    fi
    dwho="$(awk -F'|' '{print $6}' <<< "$drow_m" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    if [[ "$dwho" != "owner" && "$dwho" != "auto" ]]; then
      echo "FAIL: [$FIXTURE] decisions.md ($did): в колонке «кто» значение «${dwho}», допустимы owner и auto"
      echo "      Чаще всего это сдвиг колонок, а не опечатка: сверь порядок полей со строкой заголовка."
      exit 1
    fi
    if ! awk -F'|' '{print $3}' <<< "$drow_m" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//' | grep -qE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'; then
      echo "FAIL: [$FIXTURE] decisions.md ($did): во второй колонке не дата в формате ГГГГ-ММ-ДД"
      exit 1
    fi
  done < <(grep -E '^\| *(D[0-9]+|D-[0-9a-f]{32}) *\|' "$DECISIONS" || true)

  # Проверка 11: зависимость не уходит вперёд по этапам. Граф бывает ссылочно
  # целым, ациклическим и при этом недостижимым: цель первой очереди упирается в
  # задачу из четвёртой. Проверка целостности этого не видела, и на живом прогоне
  # ловил такое человек, державший очереди в голове. Задачи без этапа («—» или
  # пусто) в проверке не участвуют: правило введено позже графов, которые уже
  # строились, и валить их задним числом нельзя.
  # Колонки «этап» в файле может не быть вовсе: правило введено позже графов,
  # которые уже строились. Смотрим заголовок таблицы, а не считаем поля в строках:
  # в тексте задачи встречается `|`, и подсчёт полей дал бы ложное срабатывание —
  # на живом проекте именно так проверка и покраснела на ровном месте.
  local srow sid sstage dep_stage
  if ! grep -qE '^\| *id *\|.*\| *(этап|stage) *\|' "$TASKS"; then
    echo "NOTE: [$FIXTURE] в tasks.md нет колонки «этап» — порядок этапов не проверяется"
    echo "PASS: $FIXTURE"
    return 0
  fi
  while IFS= read -r srow; do
    [[ -z "$srow" ]] && continue
    srow="$(mask_pipes "$srow")"  # труба в тексте задачи сдвинула бы колонку «этап»
    sstage="$(awk -F'|' '{print $8}' <<< "$srow" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    [[ -z "$sstage" || "$sstage" == "—" ]] && continue
    [[ "$sstage" =~ ^[0-9]+$ ]] || {
      sid="$(awk -F'|' '{print $2}' <<< "$srow" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
      echo "FAIL: [$FIXTURE] tasks.md ($sid): в колонке «этап» значение «${sstage}», нужен номер или «—»"
      exit 1
    }
    sid="$(awk -F'|' '{print $2}' <<< "$srow" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    deps_field="$(awk -F'|' '{print $4}' <<< "$srow" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    [[ -z "$deps_field" || "$deps_field" == "—" ]] && continue
    IFS=',' read -ra deps <<< "$deps_field"
    for dep in "${deps[@]}"; do
      dep="$(echo "$dep" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
      [[ -z "$dep" ]] && continue
      dep_stage="$(mask_pipes "$(grep -E "^\| *${dep} *\|" "$TASKS" || true)" | awk -F'|' '{print $8}' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//' || true)"
      [[ -z "$dep_stage" || "$dep_stage" == "—" ]] && continue
      [[ "$dep_stage" =~ ^[0-9]+$ ]] || continue
      if (( dep_stage > sstage )); then
        echo "FAIL: [$FIXTURE] tasks.md ($sid, этап $sstage): зависит от $dep с более поздним этапом $dep_stage"
        echo "      Цель этого этапа недостижима: она ждёт работы, запланированной позже."
        exit 1
      fi
    done
  done < <(grep -E '^\| *T[0-9]{3} *\|' "$TASKS" || true)

  echo "PASS: $FIXTURE"
}

if [[ $# -ge 1 ]]; then
  # Явный путь к одной фикстуре — используется экспериментами с испорченными
  # копиями (см. test-fixtures в mktemp).
  [[ -d "$1" ]] || { echo "FAIL: каталог фикстуры не найден: $1"; exit 1; }
  check_fixture "$(cd "$1" && pwd)"
  echo "PASS"
  exit 0
fi

# Без аргумента — проверяем ВСЕ фикстуры в test/fixtures/*/.
found=0
for dir in "$FURCA_HOME"/test/fixtures/*/; do
  found=1
  check_fixture "${dir%/}"
done

[[ "$found" -eq 1 ]] || { echo "FAIL: не найдено ни одной фикстуры в test/fixtures/"; exit 1; }

echo "PASS"
