# FURCA

FURCA is a development system with separate Claude Code and Codex integrations.
Start with a one-sentence product idea. It interviews the owner, researches
existing solutions, discusses only unresolved choices, prepares specifications
and a plan, then builds an MVP autonomously after approval. If configured,
questions go through Telegram; unrelated work continues while answers are pending.

It removes repetitive project setup, research, decomposition, and supervision,
and discovers missing database/domain access before the end.

Inspired by [github/spec-kit](https://github.com/github/spec-kit), with its own
implementation: skills, templates, and a notification service. The process is
written as instructions; executable code provides installers, checks, guards,
adapters, and the channel server.

**New here or receiving this repository?** Start with
[docs/OVERVIEW.md](docs/OVERVIEW.md) for purpose, design, comparison with spec-kit,
evidence, and limitations. This README explains operation.

## Principles

- **While the system works, the product advances.** Every wave delivers a
  demonstrable end-to-end capability, not merely accepted blocks or green checks.
  Checks, gates, logs, and tooling support the product rather than replacing it.
  Collect substantial administrative work for owner decisions; repair blockers
  immediately and handle small incidental fixes along the way. Lead reports with
  user capability, not counts. Introduced 17.09.2026 after two builds produced
  more tests than product because unverified work was penalized but absent product
  work was not ([#132](https://github.com/GarroV/furca/issues/132)).
- **Test expensive silent failures immediately.** Name domain-core modules
  (calculations, money, rights) in the constitution and test before code.
  Exercise wiring — screens, commands, endpoints — live. Do not add tests that
  cannot catch defects; remove them when found. Test counts are not achievements.
- **Project files are the source of truth.** Tasks, questions, decisions, and
  events live in the repository. Session/allowance/laptop interruptions cost
  time, not the whole project context; restart reads files and resumes.
- **Questions block only dependent tasks.** Delegation is valid; autonomous
  decisions are recorded and appear in summaries.
- **Update documents with code**; documentation is part of completion.
- **Personal configuration belongs in profiles**, not source: platform, bot,
  hostnames, and system repository in `~/.claude/furca/profile.md`. A core-purity
  check enforces portability.
- **Profile `language` controls owner communication and project documents**,
  intake, log, and summaries. Any language is supported; English is the fallback.
  Commands/templates have one English canon, not diverging bilingual copies.
  Built-product demo data remains English regardless of this key.

## Decision IDs

New decisions use `D-` + UUID4 (32 lowercase hex), without a shared counter:
`python3 templates/state/new-decision-id.py`. Ordo copies the generator to
`scripts/new-decision-id.py`. Independent branches need no number reservation.
Keep legacy D001 and references. After merge,
`bash scripts/check-state-ids.sh` rejects duplicate table/heading IDs, including
mixed formats. Compatibility/recovery:
[decision-ID rule](docs/decisions/2026-12-23-decision-ids.md).

Append-only cancellation, active references, and historical exceptions:
[cancellation contract](docs/decision-cancellation.md).

PUBLIC → private backlog with project label, PRIVATE → own repository, and
own-issue identity verification: [docs/tracker-issues.md](docs/tracker-issues.md).

Block limits, targeted offline checks, and focused guard updates:
[docs/wave-guard.md](docs/wave-guard.md).

Discovered production/test consumers, including non-importing text mutators, reconciled with executed targeted checks:
[focused acceptance contract](skills/fabrica/references/direct-consumers.md).

Fresh-checkout dependencies and active pre-push before dispatch:
[worktree-readiness contract](docs/worktree-readiness.md).

Remote forwarding, offline verification, and secret-transfer restrictions:
[remote-host brief](docs/remote-host-brief.md).

## Installation

Default installation keeps the Claude Code path. Codex uses
`bash install.sh --runtime codex`, with separate profiles/model policy, native
roles, and hooks; Claude settings are untouched. Capabilities and verification:
[docs/runtimes.md](docs/runtimes.md). Installed files alone do not prove live
client role discovery or hook trust.

The following describes Claude installation. Requirements: Claude Code and
`git`; authorized `gh` (`gh auth status`) enables repository/Issues creation.
Without it the workflow continues but reports those omitted operations.

1. Clone:

   ```
   git clone https://github.com/GarroV/furca.git
   cd furca
   ```

2. Install:

   ```
   ./install.sh
   ```

   Links skills/agent definitions into the personal Claude directory and creates
   a profile from the example, preserving an existing profile on reruns.
   Registers the **continuity guard** on `Stop` in `~/.claude/settings.json`,
   without duplicate registrations or changes to unrelated settings.
   Invalid settings JSON is reported rather than overwritten.

   Open sessions discover new agent definitions with a delay: on
   `agent type not found`, retry later, then restart Claude Code if needed.
   Hook registration is snapshotted at session startup; the continuity guard
   does not become active in an already-open session until restart.

3. Configure `~/.claude/furca/profile.md`: arbitrary `language` (English
   fallback), finished-product test platform, `stand_host` for block stands
   (empty local, hostname remote with forwarding), Telegram, convergence limit.
   Override `config.defaults.md` through the profile rather than editing defaults.
   Store names/addresses only, never secret values.

   Agent definitions in `agents/` supply models automatically. The session
   model for intake/spec/dispatcher cannot be switched internally; the owner
   uses `/model` or `claude --model`. Commands advise on recommendation mismatches.
   Codex model policy is separate; see runtimes documentation.

4. Optional notification channel: each owner uses **their own bot**, because
   messages contain project internals. Create one through @BotFather, then
   `docker compose up -d`; put URL/secret in `~/.claude/furca/channel.env`
   and set `telegram: on`. Nothing needs enabling in the sessions.

   Hosting on the build machine uses `http://localhost:8090` without exposed
   ports/network setup. A separate server permits receiving questions while the
   workstation is off and requires external network verification.
   Both modes: `channel/README.md`. Machine-specific hosting policy still applies.

   **The Telegram plugin in Claude Code must be off**
   (`enabledPlugins` in `~/.claude/settings.json`). Telegram allows one listener;
   a plugin displaces the standing listener without visibly killing the bot.
   A measured outage lasted twelve minutes.

   Sending/notification rules: `templates/telegram-protocol.md`.
   Without a channel, questions wait in project files rather than on a phone.

The installer reports installed/skipped work. Ordinary changes use bounded
checks appropriate to the changed contract. Only for an explicitly requested
full-system run:

```
bash test/run-all.sh
```

It reports failure if any suite fails. The old
`for t in test/*.test.sh; do bash "$t"; done` returned only the final suite's
status, hiding earlier failures. Tests use isolated homes, not owner profiles/settings.

`test/channel-db.test.sh` needs real Postgres and the channel Python environment.
It fails with missing prerequisites rather than skipping. One-time setup:

```
bash test/setup-channel-venv.sh
```

Idempotently installs pinned `channel/bot/requirements.txt` into
`~/.claude/furca/channel-venv`, overridable with `FURCA_CHANNEL_VENV`.
A reachable Postgres must answer `pg_isready`; follow the machine's hosting policy.

## Working with a project

Invoke skills conversationally; the system has no separate product CLI.
Internal names `ordo`, `fabrica`, `missio`, `cursus` name phases, not versions.

### Start a project

[The requirements procedure](skills/ordo/references/requirements.md) describes
clarifying ambiguous terms with examples, preserving canonical requirements,
and linking criteria to tasks/evidence. New packages have a checked coverage map;
existing packages remain compatible. It covers setup, commands, staged acceptance,
troubleshooting, and structural-validation limits.

Say “new project” and describe the idea: owner intake, autonomous research,
short unresolved-choice brainstorm, product naming, constitution/spec/plan,
block contracts, and task graph. Finish with an authorized GitHub repository/Issues
and a hard approval gate before building. Deployment has its own separate approval.

The intake starts from existing assets: idea, requirements, running product/users,
code, data, design, fixed contract, deadline. Answers control later questions and
constraints. Access is checked by actual commands, not claims.

### Build

Say “build it.” Each parallel block has its own worktree. Acceptance requires
applicable green checks and a real scenario, documents, and reconciliation.
Questions do not stop unrelated work. Final independent spec review precedes
running the product with isolated demo data on the configured test platform.

A **continuity guard holds the session** while graph work is actionable.
Agent completion wakes it naturally; gaps between waves otherwise yield to the
owner on a text-only response. The guard stays quiet while agents run, releases
after stalled progress, and has intentional bounds: at most 12 holds/hour,
60/build, and three turns without graph progress. Commits alone do not reset
stall protection. Guard errors release rather than trap the session; this was
verified with a deliberately broken hook.

Stop one build:
`python3 <путь-к-furca>/hooks/keep-building.py --stop <путь-к-проекту>`.
Disable globally, including registration:
`python3 <путь-к-furca>/hooks/keep-building.py --off`.

The same build invocation resumes after interruption. Do not shut down its
machine or session while work is active.

### Configure quality checks

Say “quality gates” or ask which checks to install. Normally ordo installs
configs/commands before product code and acceptance executes them. Invoke
separately when adding a gate to an ongoing project or assessing a stack.

The six code roles are formatting, type-aware lint, types, tests with
nondecreasing coverage, dead code, and module boundaries; security and FURCA
state integrity complement them. Conditional checks state both when to enable
and when to omit them, avoiding indiscriminate defaults.

### Read status

Ask for build status: counts, active blocks, open questions, autonomous decisions,
recent events, and next step. This read-only command never changes or resumes work.

### Deploy to the target

Say “deploy it.” The MVP otherwise stays on its profile test platform.
Target deployment uses the intake and **fresh explicit owner approval in the
same conversation**, never merely green tests. Recheck access; tokens/hosts
may have changed. Verify the actual external address, not only an internal response.

## Notifications and questions

```bash
bash channel/setup.sh
```

The channel bot carries questions/reports and receives normal Telegram replies.
The wizard asks for the bot token and handles the rest, including a real-message
end-to-end check under the applicable sending permissions.
Default hosting is local to the build machine, requiring neither published port
nor VPN, subject to that machine's policy. While asleep, builds stop and Telegram
holds answers for about a day until wakeup. Remote mode:
[channel/README.md](channel/README.md).

## Security checks

```bash
aitriage scan . --baseline
```

Explicitly accepted findings live in `.aitriage-baseline.json`, each with a
written rationale in [docs/security-baseline.md](docs/security-baseline.md).
**Green means no findings beyond that list, not no findings.** Suppression is
narrow: the same class elsewhere must fail.

An always-red scan for a known cause stops being read, hiding new findings.
Maintain and periodically reconsider the written accepted list under that document.

## Status and limitations

Read [docs/STATUS.md](docs/STATUS.md) for the work snapshot, owner prerequisites,
and decisions; [Issues](https://github.com/GarroV/furca/issues) for tracked work;
[implementation plan](docs/plans/2026-07-29-forge-v1.md) for original implementation.

The commands were exercised on a disposable system project from idea to working
product. Channel transport was verified both ways on 07.08.2026. Run retrospectives
feed [Issues](https://github.com/GarroV/furca/issues), which are the authoritative
work inventory rather than a README count. Historical evidence does not establish
a human intake trial or real target deployment; see the dated overview evidence.
The canonical commands/templates are English; project output remains profile-driven.

## Repository layout

```
skills/               workflow commands, one directory each
agents/               named build roles and their model definitions
channel/              bot and HTTP notification service; local or remote host
templates/            project document templates:
  intake.md             starting questionnaire
  constitution.md       project principles
  spec.md               what to build
  plan.md               how to build
  block.md              one product block
  block-agent-brief.md   reusable block-agent assignment contract
  research-report.md    research findings ending in unresolved choices
  retro.md              system obstacles found during a run
  issue-style.md        tracker writing standard
  telegram-protocol.md  owner notifications
  state/                tasks/questions/decisions/log formats; standalone ID checks
hooks/                mechanisms independent of model memory:
  keep-building.py      continuity and pre-compaction state reminder
  guard-commit-scope.py prevents blanket staging of other work
  guard-wave-width.py   block capacity/chores/unfilled {{…}} guard
  guard-image-reads.py  reserves screenshot reading for the visual checker
  guard-state-ids.py    prevents duplicate state IDs
config.defaults.md    system defaults, overridden in personal profiles
install.sh            runtime installer
test/                 checks and completed synthetic fixtures
  run-all.sh            explicitly requested full-suite entry point
docs/                 design, implementation plan, status, research
```

Templates are separate so question/spec wording changes do not require command
changes. Existing project documents are self-contained and do not depend on
future template revisions.

Full system design and rationale:
[docs/specs/2026-07-29-forge-design.md](docs/specs/2026-07-29-forge-design.md).
