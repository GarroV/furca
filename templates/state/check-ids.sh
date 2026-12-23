#!/usr/bin/env bash
# Целостность номеров состояния: один номер T/Q/D — одна запись.
# Копия лежит в проекте как scripts/check-state-ids.sh и работает без FURCA:
# в CI проекта его checkout'а нет (см. skills/admissio, skills/ordo).
# Запуск из корня репозитория; пути можно переопределить аргументами:
#   check-state-ids.sh [tasks.md [questions.md [decisions.md]]]
# Объявления: строки таблиц T/Q, а для D — таблицы и Markdown-заголовки.
# Поддерживаются прежние Dnnn и новые D-UUID4 hex; inline-примеры не считаются.
set -euo pipefail

TASKS="${1:-tasks.md}"
QUESTIONS="${2:-docs/furca/questions.md}"
DECISIONS="${3:-docs/furca/decisions.md}"

status=0
for pair in "$TASKS:T" "$QUESTIONS:Q" "$DECISIONS:D"; do
  file="${pair%:*}" letter="${pair##*:}"
  [[ -f "$file" ]] || continue
  if [[ "$letter" == D ]]; then
    ids="$(sed -nE \
      -e 's/^\| *(D[0-9]+|D-[0-9a-f]{32}) *\|.*/\1/p' \
      -e 's/^#{1,6}[[:space:]]+(D[0-9]+|D-[0-9a-f]{32})([[:space:]:.].*|$)/\1/p' "$file")"
  else
    ids="$(grep -oE "^\| *${letter}[0-9]{3} *\|" "$file" | grep -oE "${letter}[0-9]{3}" || true)"
  fi
  dup_ids="$(printf '%s\n' "$ids" | sort | uniq -d)"
  if [[ -n "$dup_ids" ]]; then
    status=1
    echo "FAIL: $file: один номер занят дважды: $(echo "$dup_ids" | tr '\n' ' ')"
    echo "      Две ветки взяли «следующий свободный» номер каждая, а git слил строки"
    echo "      без конфликта: ссылки на этот номер теперь ведут не в ту запись."
    echo "      Развести: разным решениям выдать новые D-UUID4 id, задачам/вопросам — свободные номера;"
    echo "      обновить все ссылки на них (tasks.md, questions.md, decisions.md,"
    echo "      progress.md, CHANGELOG.md)."
  fi
done
# New project copies keep this helper beside the standalone ID checker.
helper="$(cd "$(dirname "$0")" && pwd)/check-decision-links.py"
if [[ -f "$TASKS" && -f "$DECISIONS" ]]; then
  python3 "$helper" "$TASKS" "$DECISIONS" || status=1
fi
exit "$status"
