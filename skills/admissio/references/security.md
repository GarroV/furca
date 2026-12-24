# Security gate

Checked 19.10.2026.

**Owner decision 19.10.2026:** retain AITriage as a thin deterministic layer.
VIGIL neither replaces nor duplicates it: AITriage is the fast per-commit gate;
VIGIL is the deeper milestone audit and consumes scanner output (`vigil ingest`).

This runs tools, not unit tests, and does not violate the rule against tests for
their own sake. A test per vulnerability class becomes a suite rewritten after
every change; a configured deterministic scan catches the same class. Security
is blocking for the same reason as types: errors are **silent and expensive**.
Leaked keys, missing authorization, and injection do not fail visibly on first run.

Keep two levels distinct:

- **Per-commit / CI gate — AITriage.** Deterministic, cheap, repeatable; alongside
  lint in the `admissio` check set.
- **Deep milestone audit — VIGIL.** Reconnaissance, specialist analysis, proof for
  each finding. Not on every commit: before release, after a major feature, or
  on request. A raw scan is not a verdict; see `aitriage` and `vigil-audit`.

## Mandatory set

| Role | Command | Tool / rationale |
|---|---|---|
| Secrets | `gitleaks detect --redact` (pre-commit and CI) | a key in code or history is cheap to exploit and expensive for us; catch it before push |
| Deterministic scan | `aitriage scan . --baseline` | semgrep + gitleaks under one verdict; `--baseline` means no findings beyond the accepted list; installation and triggers: `aitriage` skill |

`--baseline` relies on `.aitriage-baseline.json` and the project's rationale table
in `docs/security-baseline.md`. **Suppressions without written reasons are
forbidden**; otherwise people stop reading the scan. Template:
`templates/security-baseline.md` (obtain it from FURCA if missing).

## Conditional checks

Enable an option only when its condition holds.

| Check | Enable when | Command | Do NOT enable when |
|---|---|---|---|
| Dependency SCA | third-party packages exist | `osv-scanner -r .` or `npm audit`/`pip-audit` in CI | no dependencies (in practice, no project) |
| IaC and image scan | Terraform, Dockerfile, K8s manifests, or Helm exist | `trivy config .` + `trivy image <tag>` | infrastructure is not described in the repository |
| CI workflow hardening | GitHub Actions / GitLab CI builds the project | `zizmor .github/workflows`, or manually check SHA-pinned actions, no `pull_request_target` checkout of PR code, no `${{ github.event.* }}` in `run:`, narrow `permissions:` | no CI |
| Dependency-confusion / package-name checks | internal private packages exist | pin registries in `.npmrc`/`pip.conf`; forbid resolving internal names from public registries | all dependencies are public |

Deterministic scanning does not fully check AI layers (model calls, agents,
tools, MCP, RAG). For an owner-requested deep VIGIL audit, enable `haruspex`:
prompt injection, unchecked model output entering a sink, excessive agent
authority, poisoned MCP tools. Do not launch such audits automatically on every
push or milestone. Ordinary tasks check the changed path and its nearest failure;
state explicitly when no deep audit was performed.

## Prove the gate works

A scan that passes a planted vulnerability is not a gate. Make verification a
**project command** (`make porcha` or equivalent), not a remembered action:

- Put a fake secret (`AWS_SECRET_ACCESS_KEY=...`) and an injection into a temporary
  file copy; the run must return `AUDIT FAILED` with an understandable reason.
- Verify that corruption actually applied: a no-op `sed` makes a negative run
  falsely green (observed with VIGIL).
- Remove the corruption; the run must be clean again.

## Currency

Recheck the tools **19.01.2027**, or earlier if the stack changes, AITriage updates
rules (a suppressed finding may become a more precise one), or an AI layer is
added. The `aitriage` skill is the version canon.
