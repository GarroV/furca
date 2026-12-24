#!/usr/bin/env bash
# Section declarations must resolve references and preserve duplicate detection.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cp -R "$ROOT/test/fixtures/toy-project" "$TMP/project"
printf '\n2026-07-29 12:00 [setup] Decision D001 referenced by this fixture\n' >> "$TMP/project/progress.md"
decisions="$TMP/project/docs/furca/decisions.md"
check() { bash "$ROOT/test/state-format.test.sh" "$TMP/project" >"$TMP/output" 2>&1; }
refuse() {
  if check; then echo "FAIL: $1 was accepted"; exit 1; fi
  grep -qF "$2" "$TMP/output" || { cat "$TMP/output"; exit 1; }
}
check
cat > "$decisions" <<'EOF'
# Decisions
## D001: Test domain
## D002 — Short codes, continuing D001
EOF
check
cat >> "$decisions" <<'EOF'
| D003 | 2026-11-27 | Test decision | Compatibility | auto |
EOF
check
printf '\n## D003 Duplicate section\n' >> "$decisions"
refuse 'mixed-format duplicate' 'один id занят дважды: D003'
cat > "$decisions" <<'EOF'
# Decisions
## D001: Test domain
## D001 Another section
## D002 Short codes
EOF
refuse 'duplicate section' 'один id занят дважды: D001'
cat > "$decisions" <<'EOF'
# Decisions
## D001suffix is not a declaration
## D002 Short codes referring to D001
EOF
refuse 'undeclared reference' 'несуществующее решение D001'
# A prefixed reference points at a system decision, which the project file never holds (#374).
cat > "$decisions" <<'EOF2'
# Decisions
## D001: Test domain
EOF2
printf '\n2026-07-29 12:01 [setup] System rule (FURCA D129) applies\n' >> "$TMP/project/progress.md"
check
printf '\n2026-07-29 12:02 [setup] Project reference D777 is missing\n' >> "$TMP/project/progress.md"
refuse 'unprefixed missing reference next to a system one' 'несуществующее решение D777'
echo 'PASS: decision sections, table compatibility, mixed duplicates and missing IDs'
