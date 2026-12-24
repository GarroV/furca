# FURCA: purpose, design, and comparison with spec-kit

> A manually maintained introduction for readers outside the project: purpose,
> architecture, original and borrowed ideas, evidence, and limitations.
> Current work: [STATUS.md](STATUS.md); design rationale: [docs/specs/](specs/).
> The spec-kit comparison and first-run observations below are dated historical
> evidence, not claims that those external tools or projects remain unchanged.
> Current runtime integration is documented in [runtimes.md](runtimes.md).

## Overview

FURCA serves **one owner** who regularly starts small products and has little
time for them. From one sentence, it interviews the owner, researches comparable
solutions, discusses **only real choices**, writes the spec/plan/block graph,
and after approval **builds the MVP autonomously**, asking questions asynchronously
without stopping independent work.

The original implementation provided four Claude Code workflow commands,
Markdown templates, and a Telegram notification service. Quality configuration
is supplied by admissio; Claude and Codex now have separate integrations around
the same process. Executable components are installers, checks/guards/adapters,
and the channel server; the workflow itself is instructions.

## Problem addressed

Models already write code. Repeated project preparation and constant terminal
presence are the expensive parts:

1. **Context emerges too late.** Owners reveal requirements incrementally,
   after incompatible code may already exist.
2. **Existing solutions go unsearched.** Writing starts before checking proven libraries.
3. **Infrastructure appears at the end.** Database/domain/service access is
   discovered missing only when deployment is due.
4. **Every choice stops work.** Waiting for a busy owner costs more than the choice.
5. **Session failure loses context.** Allowance exhaustion or a closed laptop
   leaves a new session unaware of previous work.

The system is organized around these five problems rather than code generation.

## Architecture

Invoke workflows in ordinary conversation:

| Workflow | Function | Owner involvement |
|---|---|---|
| **Project start** | intake → research → brainstorm → naming → spec, plan, blocks, graph | intake and owner choices/approval |
| **Build** | parallel isolated blocks, acceptance, spec reconciliation, test-platform launch; continuity holds actionable work | asynchronous questions |
| **Status** | task counts, questions, autonomous decisions, next step | optional request |
| **Deploy** | approved MVP to the target | mandatory explicit same-conversation approval |

Project preparation:
1. **Intake** starts from existing assets: idea, requirements, working product,
   users, code, data, design, fixed contracts, deadline. Answers activate later
   rules: live users prohibit checks on live data and require reversible schema
   changes. Infrastructure access is accepted only after a successful smoke command.
2. **Research** uses parallel agents for reusable solutions, comparable products,
   and library versions. It ends with choices and recommendations.
3. **Brainstorm** discusses only those choices and unresolved intake answers,
   never questions already settled.
4. **Product name** is selected by the owner after availability checks.
5. **Documents**: constitution, spec, plan, block contracts, dependent task graph;
   then a hard owner approval gate before building.

The dispatcher launches ready blocks in separate worktrees. Acceptance combines
the applicable bounded checks, main real-user scenario, and documentation.
Rights/schema/authentication/money changes trigger fresh review from the diff
itself, not dispatcher intuition. The final independent reviewer exercises the
spec rather than merely reading code, then the product runs on the test platform.
Full suites/audits are separately authorized under the later check-budget policy.

Four state files preserve the build across sessions:

| File | Contents |
|---|---|
| `tasks.md` | dependencies and `todo`, `in_progress`, `done`, `failed`, `cancelled` (removed by decision), `blocked:Q007` |
| `questions.md` | `open`, `answered`, `auto` owner-question queue |
| `decisions.md` | owner/autonomous decisions |
| `progress.md` | append-only events and actors, timestamps from `date '+%Y-%m-%d %H:%M'`, not model estimates |

Root tasks/log and `docs/furca/` questions/decisions are canonical.
`blocked:Q007` is a verifiable dependency, not an informal intention: unrelated
work continues.

The channel is a **standing service** on the owner's platform: Telegram bot and
HTTP server sending questions and returning answers. It is not a session plugin:
Telegram permits one listener per bot; another session would displace the first.

Each owner uses **their own bot** because project internals — spec excerpts,
decisions, errors, secret names — cross the channel. A shared bot would centralize
other people's data, rate limits, and token-outage impact. Local hosting uses
`localhost` without network configuration; a separate host permits receiving
questions while the workstation is off. The build uses HTTP and still works with
the channel disabled, keeping questions in project files. Follow machine hosting
policy rather than treating generic local instructions as permission.

## Core ideas

**Truth lives in project files.** Session context is disposable; tasks, questions,
decisions, and events are durable repository state. Failures cost time, not reconstruction.

**Questions block only their dependencies.** Delegation is valid and recorded,
then visible in summaries even when the owner forgot the question.

**Access is proven by commands**, which must **fail when resources are absent**.
An always-green check creates worse confidence than no check.

**Documents change with code**, as part of acceptance.

**Personal configuration belongs in profiles.** Every change must remain usable
by another person. Hostnames, bot, preferences stay outside the repository;
system canon is English, arbitrary project/owner language comes from profile
`language` with English fallback, and demo data is English. Core-purity checks
reject hardcoded repository addresses, home/drive paths, and private infrastructure
names; the owner's private-name inventory is not embedded in core.
The same privacy rule applies to tracker content: `templates/issue-style.md`.

## Borrowed from spec-kit and added here

The conceptual starting point was MIT-licensed
[github/spec-kit](https://github.com/github/spec-kit).
Borrowed phase structure: constitution → spec → plan → tasks → implementation →
reconciliation; two source-derived mechanics: clarification with coverage maps,
and idempotent tracker creation using whole-ID comparisons.

The following is the **31.07.2026 comparison, command inventory rechecked
08.08.2026**. Recheck external tools before relying on it today.

| Capability | spec-kit at that date | FURCA at that date |
|---|---|---|
| Constitution/spec/plan/tasks/implementation/reconciliation | yes | same phase meaning |
| Research | yes, technology ambiguity and practices during planning | before spec; reusable solutions, competitors, stack; owner choices at the end |
| Clarification | strong coverage map, limits, recommendation per question | adapted for intake, no separate spec clarification pass |
| Intake/access inventory | no | central artifact, smoke command per resource |
| Starting-state branching | no | ten conditions |
| Autonomous cross-session build | no; tasks executed in the current session | dispatcher, isolated blocks, failure recovery |
| Asynchronous owner channel | no | Telegram questions without blocking unrelated work |
| First-class run state | tasks checklist | statuses, log, queue, autonomous decision records |
| Spec reconciliation | codebase analysis and missing tasks | fresh reviewer exercising product; iteration ceiling |
| Target deployment | no, ends at implementation | renewed access checks and mandatory owner approval |
| Retrospective into own backlog | no | yes |
| Role models | tool-agnostic | models in `agents/`; Opus dispatcher recommendation, Sonnet ordinary block, Opus hard/escalated block, Haiku `lector`; owner controls main session |
| Cross-artifact analysis/quality checklists as gate | `analyze`, `checklist` | absent in that early snapshot; later package/coverage checks are in current source |
| Multiple agent tools, CLI, releases, extensions | yes | originally Claude-only symlinks; current Codex support is separate |
| Field experience | approximately 125 thousand stars on 08.08.2026, users, GitHub support | one disposable trial and an initial live pilot at that time |

### Which is stronger?

The original comparison found different optimization axes.
spec-kit emphasizes portable discipline across tools/stacks and teams, artifact
consistency, and checklist gates. FURCA emphasizes one owner's absence:
front-load context including infrastructure, decide delegated choices, and keep
building. Early FURCA traded portability for autonomy rather than superseding
spec-kit. Its artifact-checking gaps and limited field experience were genuine
disadvantages; later local checks do not reproduce another project's field history.

## Build independently or extend spec-kit?

### Additions that could have been layered on top

Seven of nine original additions were straightforward extensions:

| Addition | Could be layered? |
|---|---|
| Intake/access checks | yes, hooks before spec creation |
| Research before spec | yes, same mechanism |
| Brainstorming choices | yes, separate command between research/spec |
| Deployment | yes, after implementation |
| Retrospective/backlog | yes |
| Role models | yes, a host-tool concern |
| Starting-state branches | yes, part of intake |
| Run state/status/log/decisions | partially; maintaining it beside a checklist creates competing task truths |
| **Autonomous building** | **no**: dispatcher, parallel worktrees, acceptance, asynchronous questions, recovery replace implementation rather than decorate it |

The intake could have worked on spec-kit. Autonomous building could not simply
be an additive phase, and that was the purpose.

### Correctness depends on the goal

For more disciplined specifications, spec-kit plus this intake would have been
strictly better: mature clarification, consistency checks, checklist gates,
roughly one day rather than two. For building while the owner is away, independent
implementation was justified because the existing implementation phase operated
within one session. The second was the goal; it should have been evaluated
**before**, not after development.

### What was lost

- Cross-artifact consistency and checklist gates before implementation in the early version.
- Their separate spec-clarification pass; only ideas were adapted to intake.
- Separate data-model and contract planning artifacts.
- Prompts shaped by tens of thousands of real runs rather than one trial.
  Effort alone cannot replace field experience.

### What was avoided

- Portability machinery: scripts in three languages, command placeholders,
  templates for roughly fifteen agent tools, unnecessary for the original
  one-owner/one-tool setting.
- Permanent merge conflicts in a fork replacing the implementation phase.

### Actual initial cost

Two days, 43 commits: roughly 2400 instruction/template lines and 471 Bash lines,
half tests. These are historical costs of the decision and are not recalculated
as the system grows. The later notification service added Python dependencies;
current executable adapters/guards are documented separately.

The side effect was **seventeen documented system failure modes with fixes**,
portable to another foundation, including a future spec-kit migration.

### The real process mistake

The alternative was not evaluated first. Reading hooks and identifying intake as
an extension would have taken roughly half an hour and made either decision
defensible. The choice fit the goal but the decision process was incomplete.

### Direction

Do not rewrite solely because an alternative exists. The original next step was
to adopt artifact consistency and checklist gates:
[issue #16](https://github.com/GarroV/furca/issues/16).
Consult current source/tracker rather than assuming the early gap is still open.

If broad agent-tool portability becomes essential, reconsider spec-kit as a
foundation; text templates can move largely intact. Current Claude/Codex adapters
already share one canonical process without sharing credentials or model policy.

## Evidence and its limits

A **disposable URL-shortener trial** exercised idea-to-product without owner
presence. The product was deleted; evidence is retained in
[docs/runs/2026-07-30-smoke-urlshort/](runs/2026-07-30-smoke-urlshort/).
Its recorded outcome was a working product, 120 tests, 99% coverage, and a
real-browser clicked-through scenario. These numbers describe that run, not
today's completion standard.

That run established:
- **Agent failure did not lose work**: commits/block state survived, exercising
  frequent commits and incremental state.
- **Acceptance can reject work**: a block decided an owner question and violated
  HTTP semantics, and was returned.
- **Independent reconciliation finds missing behavior**: a must-story passed
  earlier formal checks but was not implemented.
- **File-based recovery works**: a fresh agent reconstructed state without
  reading product code.
- **System feedback closes**: discovered system defects became backlog issues
  and were fixed.

It did **not** establish:
- **Human intake usability**: prepared executor answers test wording/structure,
  not whether a real owner understands the questions.
- **Real target deployment**: no target existed.
- **A completed live pilot**: the first started 07.08.2026 and was still ongoing
  when this evidence was recorded.
- **Channel protocol exercised by a build**: both-way manual transport checks
  on 07.08.2026 did not prove build integration.
- **Full local-channel Telegram exchange**: on 08.08.2026 Docker/HTTP tests
  checked secret rejection, inbox behavior, and honest `503` for an invalid token.
  Telegram delivery was deliberately omitted to avoid displacing a live listener.

Seventeen system defects were found by execution, not code reading; six occurred
while following instructions exactly. Examples: always-green access probes,
research reports silently missing a third of directions, a falsely stopped
server checked by exit code rather than port, and an invisible final phase absent
from the graph. Later live evidence is recorded separately; this translation does
not claim a new interview, audit, deployment, or model run.

## Operational limitations and mechanisms

- **Client integration is runtime-specific.** Original Claude uses symlinks;
  Codex uses generated native roles/skills/hooks around shared source. Neither
  installation alone proves live client trust/execution; see runtimes documentation.
  The channel is optional and deployed separately.
- **The active machine/session must remain available during work.**
- **One English canon**, arbitrary owner/project `language`, English fallback;
  English demo data. Command/template bodies and these entry-point documents
  are translated; legacy input aliases/protocol literals remain data.
- Designed for one owner, profile, question queue, and dispatcher. Multiple
  dispatchers editing the same project are outside the supported model.
- Autonomy concentrates both value and risk and has less external field evidence.

### Continuity is a harness mechanism

A text-only Claude response ends a turn. Before 22.08.2026, background-agent
completion could not wake gaps between blocks. `hooks/keep-building.py` now
holds `Stop` while actionable work remains. Installer registration in
`~/.claude/settings.json` takes effect only for newly started sessions.

Marker ownership is captured from dispatcher environment at `--start`, not the
first session to hit Stop: a neighboring session seized it on 15.09.2026.
The guard intentionally releases stalled work so a visible stop replaces an
idle loop. Since 17.09.2026, pending inbox answers can hold a turn even during
active blocks; one reply had waited 2.5 hours (#118). At most once per answer
batch/minute avoids unnecessary owner turns; HTTP checks happen inside the hook,
not model context.

The 30.08.2026 allowance-threshold save mechanism was **removed by owner decision
25.09.2026**. Usage snapshots in `~/.claude.json` mix orchestrated subscriptions,
accounts (`GarroV/dotfiles#22`), and delayed updates measured a day or two old.
It missed an exhausted window on 20.09 (#151) and stopped an empty window on
23.09 while instructing resets of live-agent tasks (#156).
Now reduce interruption cost: commit dispatcher state throughout; reminders
repeat every two turns of HEAD divergence until committed.

### Cleanup requires proof

Worktree, Docker stand, and non-Docker processes are distinct resources.
On 03.09.2026, five abandoned copies included two with unmerged code and tasks
in_progress for two and a half weeks. On 11.09.2026 a removed worktree left
next-server listening an hour later with a deleted cwd, absent from both git
worktree and Docker listings.

Cleanup order: compose `down -v` → owned processes → `git worktree remove`.
Verify no worktree, no process cwd, and a free block port. Nonempty results mean
not accepted. Status reports abandoned branches/commit counts and process orphans.
Profile `worktrees_root` controls placement; siblings can be traversed by project
tools and `git clean -xdf`.

### State IDs are guarded too

Parallel dispatcher/owner sessions once chose duplicate D032, D033, T074, T075
(06.09.2026), merged without git conflict, and passed reference existence checks
while pointing to the wrong records. `hooks/guard-state-ids.py` detects duplicate
declarations on write, and `test/state-format.test.sh` catches them after merge.
Owner sessions are warned rather than universally forbidden from editing their
project. New decisions use UUID4 IDs; legacy IDs remain supported under the
current decision-ID contract.

### Commit scope and wave capacity are mechanisms

Detailed named-path staging prose failed twice in three days. Now
`hooks/guard-commit-scope.py` refuses `git add -A`, `git add .`,
`git commit -a` during building and requires an explicit commit path scope.
Use `git commit --only -m <message> -- <paths>`; an earlier explicit add does not
limit an unscoped commit. Literal paths and message/only/quiet/verbose/signoff
options are supported. Dynamic paths, pathspec magic, unknown options and amend
without exact scope proof are refused. The guard never changes the index.

The old `hooks/guard-wave-width.py` narrowed waves near an allowance limit,
counting blocks rather than short `norma`, `optio`, `exploratio` roles
(17.09.2026, #119). It was **removed as an allowance-based limiter on
25.09.2026**, since stale snapshots also stopped agents on empty windows.
The guard still refuses all-`chores` waves and reminds blocks to commit/push
each task. Current machine-capacity `max_parallel_blocks`, free-memory, and
brief-completeness restrictions remain; see the current guard contract.

### Save state throughout

Owner decisions/status/log exist only in a working tree until committed.
Saving at 99–100% allowance was too late. The guard observes divergence from HEAD
and asks for a commit after two turns; since 25.09.2026 it **repeats** until saved,
rather than once per episode. Without predictive shutdown, a one-shot reminder
could lose an entire run.

### Reserve images for the visual checker

Screen/reference comparison detects a measured 13% of defects missed by tests/spec
checks. But screenshots cost 30–180 thousand tokens and persist through every
later turn. On 06.09.2026, 40 images caused 132 million cached-input tokens, 20%
of block-agent spending on Opus. Since 10.10.2026 ordinary blocks use Sonnet,
hard/escalated blocks Opus in the Claude policy; historical price comparisons
are not current provider pricing. Context shape still matters.

Since 06.09.2026, short-lived `norma` compares images and returns text.
`hooks/guard-image-reads.py` forbids other build roles from reading images and
names the supported alternative, rather than silently encouraging skipped checks.

### Compaction is safe; unsaved results before it are not

Recover from files (step 1), not summarized memory. A result obtained just before
compaction but not written can disappear. Since 06.09.2026 the Claude continuity
guard reads transcript context size and, if the owner configured a threshold,
holds once within its final tenth to save statuses/log/decisions.
No configured threshold means no invented harness default.
Codex context/usage telemetry is explicitly unavailable; it does not read Claude
transcripts or settings as a substitute.
