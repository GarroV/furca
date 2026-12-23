# Worktree readiness

Before dispatch, the dispatcher runs `python3 <forge_home>/skills/fabrica/worktree-readiness.py PROJECT_ROOT` in the execution location allowed by the project. The helper requires Python 3.9+ and Git. This setup does not grant stand, network, large download or model installation permissions.

The project owns `.furca/worktree-setup.json`, derived from its approved setup and bounded checks in the technical plan. It is explicit argv, without shell expansion or automatic package detection. Example for a Node project that already uses npm and a committed package-lock.json:

```json
{
  "lockfiles": ["package-lock.json"],
  "bootstrap": ["npm", "ci", "--ignore-scripts"],
  "check": ["npm", "run", "check:focused"],
  "timeoutSeconds": 180
}
```

Use the project's existing locked command (for example uv sync --locked or its documented bootstrap wrapper); do not introduce a package engine. The wrapper must honor the lockfile and must not select a full suite. A dependency-free project declares its existing reproducibility/setup input as lockfiles and an explicit no-install bootstrap. Paths must exist, be tracked and resolve inside the copy. Both setup and check have a per-command timeout of 1–480 seconds. Output goes to stderr; JSON status goes to stdout. Commands run in the worktree with the caller's normal permissions.

The helper checks effective and local hooksPath before bootstrap, even if `.githooks` does not exist yet, so prepare cannot overwrite an existing foreign setting. It activates repository-local `.githooks` independently of lifecycle scripts, verifies the effective and local values and executable pre-push, and checks again after the bounded check. It never rewrites global or foreign hooks. A foreign value returns non-ready and requires explicit project-specific composition before retry. Local Git config is shared by linked worktrees; the relative path deliberately uses each worktree's own hook. A foreign worktree override remains non-ready. No config is reverted on failure: the canonical hook remains active.

The receipt is `<absolute-git-dir>/furca-readiness.json`, unique to each linked worktree. Every attempt replaces stale success, including malformed contracts or missing dependencies. It records absolute root, HEAD, timestamp, contract and lockfile hashes, bootstrap/check started flags and exit codes, timeouts, hook state and error. Only exit 0 plus ready=true permits dispatch. A launch alone or timeout does not pass. Receipt is evidence of a fresh initial environment, not acceptance of subsequent edits: dispatcher checks root/HEAD/contract freshness when dispatching and blocks rerun targeted checks after changes. This helper does not guard every future agent launch or attest an arbitrary command's internal correctness; the project must supply its real bounded check, not an echo/no-op.

For admissio integration, the technical-plan setup must generate this contract together with the bounded entry point and project hook. README/manual prepare is not sufficient. Missing contract or foreign hooks is an actionable non-ready condition, never an unchecked dispatch fallback.

Verification: `python3 test/worktree-readiness.test.py` uses only temporary Git repositories and stdlib fixtures. No consumer dependency installation or services are used. Repeat with `FURCA_READINESS_HELPER=/installed/path/worktree-readiness.py` for the installed entry point.
