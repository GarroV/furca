---
name: admissio
description: Use when choosing a project's code quality checks — during technical planning after stack selection, at block acceptance to decide what to run, when adding a check to an ongoing project, or when discussing code drift, duplication, dead files, or unnoticed regressions. Provides mandatory check roles and a catalog of conditional checks for TypeScript, Python, and Deno. Invocation aliases (RU) "какие проверки поставить", "настрой линт и CI проекту", "гейты качества", "чем проверяем код". Invocation aliases (EN) "quality gates", "which checks to set up", "lint and CI for the project".
---

# admissio

A rule without an executor does not work. Project prose is enforced only insofar
as it was read this turn; a build check runs every time. This skill explains
which checks to install and, more importantly, which to leave out.

**Install gates before writing the first line of code.** There are then no
violations, and enabling a rule costs one configuration line. On an existing
codebase, it means sorting through hundreds of violations and usually ends
with disabling the rule.

## When to use

- Technical planning: the stack is selected; specify how this project is checked.
- Block acceptance: the dispatcher needs checks beyond tests and smoke checks.
- An ongoing project has duplication, dead files, or unnoticed regressions.
- Do NOT use for a tiny edit, a one-off script, or a docs-only project.

## Fresh-worktree readiness is a mandatory part of setup

Declare the minimum locked bootstrap using the existing lockfile and a bounded
check that actually exercises the installed environment in the technical plan.
Alongside the check entry point, create tracked `.furca/worktree-setup.json`:
`lockfiles` is a nonempty array of relative tracked files inside the checkout;
`bootstrap` and `check` are nonempty argv arrays; `timeoutSeconds` is an integer
from 1–480 per command. Use the project's setup commands; do not guess a package
manager, change the lockfile, or run the full suite automatically.

Before handing over each writable checkout, run
`python3 <forge_home>/skills/fabrica/worktree-readiness.py <копия>`.
Exit 0 and a fresh `ready: true` receipt are mandatory: locked bootstrap passed,
and the declared bounded check actually started and succeeded.
Missing dependencies and setup failure mean non-ready; do not submit code as verified.
If `.githooks/pre-push` exists, the helper enables and verifies local
`core.hooksPath=.githooks` independently of install/ignoreScripts/prepare; the hook
must be executable. Neither a README nor lifecycle `prepare` proves activation.
Do not overwrite or bypass foreign global/local/worktree hooksPath: readiness
remains blocked until explicit safe composition. Do not generate an unconditional
prepare that overwrites another hooksPath. Canonical format, receipt, and recovery:
`<forge_home>/skills/fabrica/references/worktree-readiness.md`.

## Mandatory check roles

**Check roles are not a schedule for full-suite runs.** Owner decision 21.11.2026,
canon `~/Documents/projects/dotfiles/docs/checks-policy.md`: ordinary tasks check
the changed flow and its nearest failure; CI uses a bounded, measured profile.
Full integration/coverage/mutation/audit suites require a separate request.
One entry point supports profiles (`scripts/check`, `--full`); it does not run
everything on every push/pre-push. Report the profile and actual checks run.
Do not add heavy gates merely to fill eight table rows.

For CI: use PR/default-branch checks instead of duplicate all-branch push and PR
runs; cancel superseded checks with concurrency; give every job a timeout;
consider total job minutes, lockfile caches, and applicability filters. Do not
leave required checks pending because of path filters. Full mutation runs are
not automatic even at block acceptance. Keep the roles throughout the project
lifecycle, choosing frequency and scope by change risk. Diagnose timeouts before
another push.

Seven code-check roles apply to every stack, plus an eighth for FURCA state files.
Tools differ; roles do not.

| Role | Detects | Why required |
|---|---|---|
| Formatting | style drift | otherwise block changes are mixed with reformatting and become unreadable |
| Type-aware lint | classes of errors rather than style | type-dependent rules are the ones that catch logic errors |
| Type checking | contracts between blocks | blocks are built in parallel without seeing one another |
| Tests with nondecreasing coverage | declining coverage | without a floor, coverage silently erodes |
| Dead code | unused files, exports, dependencies | agents leave debris without a second pair of eyes |
| Module boundaries | imports bypassing the architecture | violations otherwise appear only at merge time, too late |
| Security scan | leaked secrets, injection, missing authorization | failures are **silent and expensive**: they do not fail visibly and may appear only when exploited; use tools, not unit tests — `references/security.md` |
| State-ID integrity (FURCA projects, CI step) | one T/Q/D ID in two records | two branches chose the next free D326, git merged without conflict, references resolve to the wrong record, and no check fails (decimus, 08.10.2026, #165) |

The last role concerns state files, not code, and is mandatory only for FURCA
projects: `scripts/check-state-ids.sh`, copied from `templates/state/check-ids.sh`,
runs as one project CI step (`bash scripts/check-state-ids.sh`). It must live in
the project: CI has no FURCA checkout, while the write guard
(`guard-state-ids.py`) sees only one branch. The checker handles legacy Dnnn and
new D-UUID4 IDs in table rows and decision headings, including mixed-format
duplicates. It requires standard `sed`/`grep`/`sort`/`uniq`; generating new
decision IDs requires Python 3.

## Test density follows the cost of error

A project-wide coverage threshold does not imply equal testing needs everywhere.
Covering everything produces more tests than product code: measured examples
had 57 thousand test lines against 36 thousand code lines. Much of that weight
covered failures already visible on the first run.

The distinction is whether failure is **silent or visible**:

| Area | Failure | Protection |
|---|---|---|
| Domain core: calculations, rules, data, money | **silent** — incorrect output reaches its recipient as if correct | tests before code, corruption checks, reference examples with known answers |
| Wiring: handlers, routers, commands, tools, migrations | **visible** — it does not work on first execution | exercise the real flow; targeted tests for understood defects |
| Text, interface, wording | visible to the eye | smoke checks and visual inspection, not unit tests |

Name the core modules in the project constitution. Without names, discretion
replaces the rule and everything gets covered again.

**Delete tests that must be rewritten whenever behavior changes, rather than
repairing them.** A warning sign is mass test rebuilding: removing one behavior
broke 27 tests in a live project. Such tests mirror implementation rather than
meaning; they caught no defects but charged for every change.

Fill in the technical plan's Quality checks section (`templates/plan.md`), one
command/tool row per role. **Declare the machine-readable run report format and
output path there too**: JUnit XML is widely supported; native JSON also works.
Acceptance uses that report to reconcile executed and skipped checks. Exit codes
alone look identical for two hundred executed checks and zero registered checks.

Resolve the report path and every intermediate run directory inside the repository
copy used by this invocation (for example, `<copy-root>/.checks/run/`), so parallel
copies cannot overwrite or clean each other's output. Resolve relative paths from
that copy's root, not a shared canonical checkout; reject paths resolving outside
it before writing or cleaning. A copy rooted in `/tmp` is valid; a shared `/tmp`
output directory outside it is not. Cleanup stays within this copy's declared
output directories. This is an instruction contract, not an OS access sandbox.

When coverage is measured, declare its measured-file count alongside the percentage
in the report, with the measurement scope for comparison to the previous comparable
acceptance. A sharp file-count drop while the percentage rises is sample shrinkage
to explain before acceptance, not evidence of improvement; missing counts leave
that comparison unverified. This does not require enabling coverage for a bounded
check that does not measure it, or establishing a minimum test-count gate.

If a gate distinguishes files changed by the build, declare a repository-tracked,
pinned base commit ID and compare that exact commit to the checked revision.
Resolve the same pinned base in every copy; do not recompute it with
`git merge-base origin/main HEAD` or another moving remote ref. Record the base
and checked revision with the result. A missing base declaration or unavailable
commit leaves the changed-files result unverified: stop that gate rather than
substituting a different base or accepting an empty file list.

**A report format alone is insufficient: a gate must fail on its own.** This rule
was already documented yet failed in practice: a project with 2800 tests stayed
green for six months with 339 database checks unexecuted because credentials were
never configured and absence of a database was considered a legitimate skip.
A separate `test-honest` target repeated the defect: no credentials, an entire
block silently removed, a green result. Therefore:

- **Skips and test-collection errors count as failures.** An unexecuted check
  checked nothing; the gate must not conceal this.
- **A minimum executed-test count is a last resort, not a default.** Use it only
  where a suite has already silently shrunk. Its cost was measured on 17.09.2026:
  two projects independently spent their remaining subscription window building
  such a floor (one used 199 thousand tokens on 32 checks of checks). Both graphs
  then contradicted their own tasks to remove test overhead: deleting redundant
  tests failed the gate, while lowering the floor bypassed their own guard.
  Counts measure suite size, not defect detection: those projects had 30 defects
  in a week and none caught by units. **The floor is not a progress report and
  must not lead the owner summary**; lead with what users can now do.
- **Guard against silent shrinkage through corruption, not counting.** Break the
  code the gate must check and verify that it fails. This alone establishes
  whether the checks check anything. Make it a **project command**
  (`make porcha` or equivalent), not a remembered dispatcher action; a live run
  omitted it precisely because it relied on memory.
- **Missing environment is a failure, not a skip.** Only platform-declared or
  explicitly expected skips are legitimate; otherwise the check did not execute
  and the gate must say so.
- **Every run target uses the same access configuration.** A second target with
  different environment variables creates a second truth about project health
  and goes green precisely when it checks less.

The testing standard and coverage floor live in the constitution
(`templates/constitution.md`, Testing standard); block Definition of Done lives
in `templates/block.md`.

## Derive module boundaries from the block graph

FURCA has an owner-approved block graph and inter-block contracts
(`templates/plan.md`, Blocks and dependency graph / Contracts between blocks).
Derive the boundary rule mechanically: a block imports only its graph
dependencies; reverse imports are forbidden.

This catches a specific risk of parallel builds: isolated block agents cannot
see each other's work, and violations otherwise surface at merge time, where
the dispatcher currently inspects them manually.

## Quarantine fresh package releases from the start

This is an installation setting, not a check: exclude releases younger than N
days with one package-manager configuration line. Set it at the first dependency
install regardless of product maturity: the threat targets the installing machine
and the future release supply chain, not product users. The initial complete
dependency-tree installation is when it helps most.

| Manager | Key | Verified |
|---|---|---|
| npm | `min-release-age` (days), flag or `.npmrc` | npm 11.13.0: `--min-release-age=7` installs normally; an intentionally excessive age excludes all versions and fails with `ENOVERSIONS` |
| pnpm | `minimumReleaseAge` | pnpm 11.9.0 |

Do not transfer pnpm's key to npm. Three to seven days is reasonable. Pair it
with locked installation in CI; otherwise the quarantine defeats itself.

## Conditional checks

Enable an option only when its condition holds. Each also needs a condition
for leaving it out; otherwise somebody enables it by default just in case.

| Check | Enable when | Do NOT enable when |
|---|---|---|
| Mutation run | an error in a module costs money or is irreversible | across the whole project: far more expensive, almost no value outside critical modules |
| API contract diff | frontend and backend deploy independently | one deployment: generated clients let the compiler catch mismatches |
| Page and bundle budgets | real traffic exists | before production: runner load makes the gate flaky and it gets disabled |
| Accessibility run | screens exist | before screens, there is nothing to check |
| Duplication threshold | duplication has already impeded changes | by default: it fights abstraction only after a stable repetition |

## By stack

- TypeScript and Node — `references/typescript.md`
- Python — `references/python.md`
- Deno — `references/deno.md`

For an unlisted stack, select tools for the seven mandatory roles rather than
searching for generic best practices.

## Currency

**Checked 26.08.2026.** Recheck **26.11.2026** or earlier after a major linter,
compiler, or runtime release; lint failures immediately after dependency updates;
or a catalog tool stops releasing.

Recheck procedure and sources: `docs/research/2026-08-26-quality-gates.md`.
The due date also belongs in the system backlog; this file cannot remind anyone.

## Commands enter this catalog only after execution

A registry version does not prove a working command. Three catalog errors were
an unsupported `deno coverage --threshold` flag, `root_packages` parsed character
by character from one string, and typed lint presets without `files` that failed
on the first untyped file. All looked plausible; none had been run.

Add a command, config, or flag to the catalog **after running it**, on both valid
and deliberately broken input. A check that stays green on a violation checks
nothing and, worse, appears trustworthy. Actual runs and versions are recorded
in `docs/research/2026-08-26-quality-gates.md`.

## Common mistakes

- **Giving a project a hundred prose practices instead of configuration.**
  Machine-enforceable prose consumes context every turn and works probabilistically.
  Keep rationale and error cost in documents, mechanics in config.
- **Enabling a plugin preset wholesale.** Presets exceed project policy and overlap;
  one line receives duplicate diagnostics. Select individual rules.
- **Enabling an error rule without measuring it.** Start as a warning, count
  violations, fix them, then promote to error.
- **Putting slow checks in pre-commit.** Dead-code and boundary checks inspect the
  whole graph; run them at block handoff/acceptance, not every commit.
- **Making absolute coverage an acceptance condition.** Keep the floor
  **relative**: no lower than the project's preceding acceptance. Absolute values
  such as 80% remain constitutional guidance, not reasons to reject a block.
  Decision 28.08.2026 followed 61 measured defects: an absolute floor caught none
  and encouraged assertion-free tests for percentages, counted as executed checks.
  A relative floor catches silent degradation using numbers already logged.
- **Setting coverage above reality.** A floor prevents decline rather than
  demanding an immediate leap. Set it from measured coverage, rounded down.
