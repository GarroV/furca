#!/usr/bin/env bash
# State-ID integrity: one T/Q/D ID per record.
# Copied to scripts/check-state-ids.sh; works without a FURCA checkout:
# project CI has none (see skills/admissio and skills/ordo).
# Run from repository root; arguments override file paths:
#   check-state-ids.sh [tasks.md [questions.md [decisions.md]]]
# Declarations: T/Q table rows; D table rows and Markdown headings.
# Accept legacy Dnnn and D-UUID4 hex; ignore inline examples.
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
    echo "FAIL: $file: duplicate ID: $(echo "$dup_ids" | tr '\n' ' ')"
    echo "      Two branches each chose the next free ID and git merged their rows"
    echo "      without conflict; references now resolve to the wrong record."
    echo "      Repair: new D-UUID4 IDs for distinct decisions; free numbers for tasks/questions;"
    echo "      update all corresponding references (tasks.md, questions.md, decisions.md,"
    echo "      progress.md, CHANGELOG.md)."
  fi
done
# New project copies keep this helper beside the standalone ID checker.
helper="$(cd "$(dirname "$0")" && pwd)/check-decision-links.py"
if [[ -f "$TASKS" && -f "$DECISIONS" ]]; then
  python3 "$helper" "$TASKS" "$DECISIONS" || status=1
fi
exit "$status"
