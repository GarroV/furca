#!/usr/bin/env bash
# Cheap outgoing-commit checks. Product verification belongs to the task and CI.
# Never run full integration, coverage, mutation or audit suites from this hook.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
zero=0000000000000000000000000000000000000000
while read -r local_ref local_sha remote_ref remote_sha; do
  [[ "$local_sha" == "$zero" ]] && continue
  if [[ "$remote_sha" != "$zero" ]] && git cat-file -e "$remote_sha^{commit}" 2>/dev/null; then
    base=$remote_sha
  else
    base=$(git merge-base "$local_sha" origin/main 2>/dev/null || true)
  fi
  if [[ -z "$base" ]]; then
    echo 'pre-push: cannot determine outgoing commits; fetch origin/main first' >&2
    exit 1
  fi
  [[ "$base" == "$local_sha" ]] && continue
  git diff --check "$base" "$local_sha"
  if ! command -v gitleaks >/dev/null 2>&1; then
    echo 'pre-push: gitleaks is required for outgoing secret checks' >&2
    exit 1
  fi
  gitleaks git --redact --no-banner --timeout 30 --log-opts="$base..$local_sha" .
  echo "pre-push: outgoing whitespace/secrets checked for $remote_ref; product tests were not run"
done
