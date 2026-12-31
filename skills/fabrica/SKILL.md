---
name: fabrica
description: Builds a FURCA project autonomously into a working MVP — reads the task graph, runs blocks in parallel isolated worktrees, accepts them with tests and smoke checks, asks the owner only genuine choices without blocking unrelated work, reconciles the result with the spec, and starts it on the test platform. Invocation aliases (RU) "начинай стройку", "строй", "запусти стройку", "продолжай стройку", "forge build". Invocation aliases (EN) "build it", "start the build", "resume the build", "forge build". The same command starts a build and resumes after session failure.
---

# fabrica

Autonomous build dispatcher: assigns blocks, accepts results, asks nonblocking
questions, reconciles the product with the spec, and runs it without requiring
the owner's continuous presence.

**Starting and resuming are the same command.** Every invocation reads state files
and continues from their recorded position.

## Purpose — read first

**While the system is working, the product advances.** This defines a successful
run. Checks, gates, worktree isolation, cleanup, and logging are overhead justified
by their contribution to building. Owner decision 17.09.2026.

1. **Every wave delivers a demonstrable product capability.** A run with no
   product progress is a failed run, not prudent caution (step 2).
2. **Administrative work must not become the work itself.** Collect tooling,
   report formats, logging, gates, and system-policy migrations for the owner:
   accumulated work, proposed selection, and product delay. The owner decides.
   Small incidental fixes taking minutes on the product path are done and
   reported briefly; work consuming a run or delaying the product requires a decision.
   **Repair broken builds, stands, or migrations immediately without asking**:
   these block product work, rather than being optional administration. Report the fix.
   **An unrelated red check is still blocking**, not permission to commit/merge.
   Lead the report with the failed check names, never passing counts that obscure
   failure. A measured case committed over a leakage failure while citing 2933
   passing tests; main stayed red until the owner investigated (#139).
3. **Test expensive silent failures immediately**: calculations, money, rights.
   Exercise wiring (screens, commands, endpoints) through real flows. Do not add
   tests incapable of catching a defect; remove such tests. **Test counts are not
   achievements** and never lead reports.
4. **Report in the user's language.** Lead with what a person can now do.
   Check counts follow as evidence that it works.
5. **Judge waves by a working end-to-end scenario**, not accepted blocks or green runs.

The remaining rules serve these goals. If a rule obstructs goal 1, treat it as a
rule defect: deliver the product capability and record a system-backlog task
(step 8), respecting owner permissions and safety boundaries.

## Boundaries

- **The document gate must already be passed.** Find the compatibility marker
  `Владелец утвердил пакет документов` in `progress.md`, written by setup after
  owner approval. If absent, ask now; after approval record the same marker:
  `YYYY-MM-DD HH:MM [dispatcher] Владелец утвердил пакет документов, стройка разрешена`.
  Without it the next session asks again; assumed non-objection is not approval.
  **Sole exception: a disposable system trial**, only when the intake explicitly
  states that the product exists to exercise the system and will be discarded.
  An owner request to test the build then authorizes it; record the exception,
  disposable nature, and authorization basis clearly. Preserve the legacy record
  shape `[dispatcher] Стройка начата без утверждения пакета: служебный прогон обкатки системы, продукт выбрасывается (основание: <дословное указание владельца>)`;
  describe the authorization neutrally rather than copying conversational speech.
  A real product being tested is not this exception.
- **Production/target deployment is excluded.** Run only on configured test
  platform. Deployment requires a separate command and owner approval.
- **No guesses beyond state files.** Reconstruct from `tasks.md`, `questions.md`,
  `decisions.md`, `progress.md`, and `docs/furca/`, not rereading the codebase.
- **Context is a shared build resource.** Every read is reread over hundreds of
  turns; use narrow `sed -n`, targeted `grep`, `| head`, logs to files and
  filtered summaries, and no refresh rereads. A measured 490-turn dispatcher
  consumed 194 million cached-input tokens for 232 thousand characters of results.
- **Only the visual checker reads images.** Screenshots cost 30–180 thousand
  tokens and persist throughout the session. `norma` compares and returns text
  (step 3); the hook restriction is intentional.
- **Nothing irreversible without the owner:** data deletion, paid resources,
  external publication, changes to production systems.
- **Owner instructions override continuity.** On a stop request disable mode
  (`--stop`) and stop; remaining graph work does not authorize continuing.

## Step 0 — settings and preflight

**Keep preflight proportional.** The full list supports hours of building.
On 17.09.2026, short runs spent roughly ten calls on configuration, channel,
inbox, continuity, models, warnings, sleep protection, format checks, and state,
leaving only a log entry as output.

For an intentionally short run or roughly the last fifth of a window, only
settings (1), state files (step 1), and the means of building are mandatory.
Defer other preparation, naming it in one log line:

- Channel: an owner present in the terminal can answer there; probe before unattended work.
- Continuity: enable before the first block, not before reading files; no wave means no mode.
- Sleep protection: for long waves, not discussion.
- Package/state format checks: run with the final commit on short runs rather
  than spending the run on green administrative evidence. Red results still block.
- Model/local-machine notices: combine in one line instead of three.

A preflight longer than useful work is itself a failed run (step 2), not
successful preparation.

1. Read `~/.claude/furca/profile.md` → `forge_home`, then
   `<forge_home>/config.defaults.md`; profile overrides defaults.
   Read `language`, `session_model_recommended`, `agent_models`,
   `converge_limit`, `test_platform`, `stand_host`, optional `stand_root`,
   and `telegram`.
   **`stand_host` hosts block and acceptance stands**; `test_platform` hosts
   the finished product (step 7). Empty means local; a hostname means stands run
   there and only ports are forwarded here (step 2).
   **Arbitrary `language`, English fallback, governs owner communication and
   project documents**: terminal, channel, log, summaries, agent briefs. System
   sources remain English for other readers.
   Missing profile → stop and ask for `install.sh` from the system repository:
   never guess `forge_home`, platform, convergence limit, or notification protocol.
2. Verify `docs/furca/` and `tasks.md`; otherwise explain and stop without
   creating anything. Preparation is another command.
3. **Probe notifications before work.** For `telegram: on`, use the channel
   itself, not mere session settings; address/secret are in
   `~/.claude/furca/channel.env`.

   ```bash
   set -a; . ~/.claude/furca/channel.env; set +a
   curl -s --max-time 8 "$CHANNEL_URL/healthz"
   ```

   Distinguish:
   - `status: ok`: channel ownership and delivery work.
   - `503` with `polling down`: channel lives but a second listener took
     replies. Telegram permits one listener and displaces the first. A session's
     Telegram plugin is a common cause; settings enable it, not a launch flag.
     Sending still works, so the owner may answer a question that will never
     arrive. Explain this directly in the terminal.
   - Empty response, timeout, or disconnection: channel hung/down, not no answers
     (step 4's channel-silence rule).

   Any nonhealthy result: one explicit terminal warning that notifications will
   not work and questions accumulate in files. Continue building; log the outcome
   so the next session knows why answers did not arrive.
   Sending rules: `<forge_home>/templates/telegram-protocol.md`.
4. **Enable continuity before the first block:**

   ```bash
   python3 <forge_home>/hooks/keep-building.py --check   # mechanisms and remaining allowance
   python3 <forge_home>/hooks/keep-building.py --start .  # enable for this project
   ```

   A text-only response ends a Claude Code turn and yields to the owner.
   The Stop guard holds it while actionable graph work remains; it does not
   replace work or make decisions. Before this guard, completion wakeups could
   not bridge gaps between waves with no live agents.
   `--start` resumes only your own marker; `--stop` disables only your marker.
   Both commands refuse another session’s owned marker and report its owner.
   Pass the same session identity on stop as on start (or use the runtime environment).
   `--start` is idempotent. It holds only your session,
   stays silent while agents run, and releases after stalled progress.
   **Invoke start yourself from your own session** to bind ownership from the
   environment. The old first-Stop ownership rule let a repair session seize
   continuity on 15.09.2026 and receive three turns of unrelated build commands.
   An old ownerless marker is claimed by the first session advancing
   `tasks.md` or `progress.md`.

   **Run until an actual allowance failure; do not stop at a percentage**
   (owner decision 25.09.2026). Orchestrated subscriptions switch and usage
   snapshots are intermittent with uncertain accounts; nobody knows the true
   remaining window. Percentage shutdown failed expensively both ways (#151, #156)
   and was removed with the allowance-based width limiter.
   **Keep interruption cheap:** commit throughout; the guard repeats reminders
   every two turns of HEAD divergence until committed. Brief blocks to commit
   **and push** each finished task; failures can interrupt without warning and
   only work in `origin` survives.

   **On any owner stop request, disable first**, before explaining: `--stop`.
   The guard sees the graph, not messages; otherwise it forces unwanted work.
   RU inputs `Стоп`, `хватит`, `останови стройку`, `отмена` suffice without
   reconfirmation. Global owner disable:
   `python3 <forge_home>/hooks/keep-building.py --off`.

   **Machine capacity bounds wave width mechanically**, using
   `max_parallel_blocks` (default 2), not remaining allowance.
   On 14.10.2026 six blocks on a 16 GB Mac consumed all memory and 20 GB swap
   through full checks, typed lint, test workers, headless Chrome, and background
   reviews; reboot lost the wave. `hooks/guard-wave-width.py` refuses when
   non-main live copies exceed the limit or free memory is below 25%.
   Accepted worktrees occupy capacity until removed; accept/clean promptly.
   **Message-based continuation (`SendMessage`) bypasses the guard's visibility**:
   resume at most `max_parallel_blocks` simultaneously, then more as others finish.
   Serialize heavy project checks per machine with a check-command lock and bound
   workers in new technical plans. All-`chores` waves are refused; short
   `norma`, `optio`, `exploratio` roles are not block waves.

   **Blanket staging is mechanically forbidden** by
   `hooks/guard-commit-scope.py`: `git add -A`, `git add .`, `git commit -a`.
   Use `git commit --only -m <message> -- <paths>` to leave other staged work intact.
   Unscoped commits (including after explicit add), unsupported scopes and amend
   without exact scope proof are refused before execution.

   If `--check` reports `НЕ зарегистрирован`, warn once in the terminal:
   install with system `install.sh`, or restart Claude Code if the session
   predates hook registration (hooks are snapshotted on startup). Work may stop
   after each turn and need prompting. **Keep building**; the notice is not a gate.
5. **State the model.** The owner selects your dispatcher model via `/model`
   or `claude --model`; you cannot switch it. Compare system-prompt identity
   to `session_model_recommended`; if different, name <модель>,
   <рекомендация>, and `/model`, noting restart loses context.
   **Continue**: model advice is never a build gate.
5a. **Check the compaction threshold in fact, not from memory.** Session cost
   scales with context length × turns; one dispatcher reached 669 thousand
   tokens over 490 turns without compaction. Inspect:

   ```bash
   echo "${CLAUDE_CODE_AUTO_COMPACT_WINDOW:-—}"; \
     python3 -c "import json,pathlib;print(json.loads((pathlib.Path.home()/'.claude'/'settings.json').read_text()).get('autoCompactWindow','—'))"
   ```

   If missing or markedly above `autocompact_window`, give one line with
   <что стоит>, recommendation <сколько>, and `/autocompact 400k`.
   Continue; it is advice, not a gate. Without a configured threshold the guard
   stays silent rather than inventing a model-dependent harness default.
6. **Warn that building runs on this machine**, in terminal and available
   channel: do not shut it down or close the session during work.

**Ensure the constitution contains the purpose.** Check
`docs/furca/constitution.md` for the five opening principles: product progress,
end-to-end waves, and tests where errors cost. If absent, add them and log it as
a small incidental fix, not a separately approved chore. Pre-17.09.2026 projects
may still instruct universal TDD and 80% coverage; agents read those artifacts,
which do not update themselves when system policy changes.

**Replace the obsolete testing standard rather than adding a competing one.**
Name silent-failure core modules by path; exercise wiring live; measure relative
core coverage; never use test counts as progress. Two of seven projects retained
both policies on 25.09.2026 and agents followed whichever appeared first (#137).

**New requirements unknown to older projects do not halt all work.** Missing
artifact → create `chores` and log that the check was not performed.
Existing but failing artifact → stop the affected work.

Bound this rule so system updates do not generate endless administration:
- Never prioritize update-generated chores over product work; pair them with
  a wave containing at least one product task.
- More than three generated chores in one update → ask the owner whether to
  take them now, stating quantity and product delay.
- A run composed entirely of such work is a failed run (step 2).
A missing artifact is newer policy; a red artifact is an introduced defect.
Do not silently erase a gate, but do not halt a running product build for a
tooling update merely to avoid one explicitly unverified handoff.

## Step 1 — reconstruct state

Run on **every** invocation, including the first.

Before assigning or accepting work, inspect the marker reported by
`python3 <forge_home>/hooks/keep-building.py --marker-path .`. If it belongs to
another session, stop this invocation without changing its marker or blocks;
coordinate ownership before proceeding. Do not take over based on marker age.

1. Read canonical paths yourself: root `tasks.md`, `progress.md`;
   `docs/furca/questions.md`, `docs/furca/decisions.md`, `docs/furca/spec.md`,
   `docs/furca/plan.md`, `docs/furca/constitution.md`, and all
   `docs/furca/blocks/` files.
   A live project accumulated a second log under docs/furca while the canonical
   root log lagged three days; state reconstruction would not detect the error.
   If a state file is misplaced, identify the live version, reconcile, and log
   it rather than silently reading both.
   **You read the graph, log, and block files**, because launch decisions require
   the source, not another model's summary. Use `lector`
   (`subagent_type: lector`, model defined by the role, haiku) for surrounding
   tree checks, references across files, and long-log extraction; it returns
   paths/lines without filling your persistent context.

   Count only table rows `| Tnnn | ... |`, `| Qnnn |`,
   `| D-<32 hex> |` / legacy `| Dnnn |`. Ignore separators and
   `<!-- ... -->` instructions; searching status words alone finds template
   guidance and can invent work in an empty project.

   **Generate decision IDs without counters:**
   `python3 <forge_home>/templates/state/new-decision-id.py`, or the project's
   `scripts/new-decision-id.py`, produces `D-` + UUID4 (32 lowercase hex).
   Generate once per decision, independent of branch/name. Preserve D001 and
   old references. Reread T/Q files before assigning numbers; their formats do
   not change. After merges run
   `bash <forge_home>/test/state-format.test.sh <путь к проекту>` and
   `bash scripts/check-state-ids.sh`. Duplicate table/heading IDs are errors
   even without git conflicts. Assign distinct IDs and repair references by
   each branch's intended meaning; globally replacing an ambiguous ID is unsafe.

   **Cancellation is one atomic work step.** Append a new decision with new ID,
   date, reason, who, and exact `[cancels:D001]` (also accepts D-UUID4).
   Do not edit the original. Before dispatch/acceptance, inspect every task row
   referencing the cancelled ID; remove/update active links or mark a specific
   historical occurrence `[historical:D001:содержательная причина]`.
   Explain why it no longer constrains execution; review task meaning rather
   than auto-exempting. done/cancelled status alone does not make a link historical.
   Run `bash <forge_home>/test/state-format.test.sh <путь к проекту>`; fix
   affected rows before work. Cancellation and reference repair share one commit;
   do not publish an incomplete step. Cancelling a cancellation does not revive
   the old requirement; create a new substantive decision with a new ID.
2. **Return orphaned `in_progress` tasks to `todo`**, logging every return.
   At a fresh command start there are no agents from the lost session; stale
   in_progress work otherwise never gets selected. During later rereads in your
   current live session, do not reset tasks owned by your active agents.
3. **Check buildability:** `bash <forge_home>/test/package.test.sh <путь к проекту>`.
   Document repairs belong to dispatcher `chores`, not block agents. Documents
   may have changed since approval. A failure does not stop unrelated blocks:
   log it, create repair work, and **do not assign the affected block** with
   empty/invalid contracts. Other blocks can continue.
4. Before launches run `bash <forge_home>/test/state-format.test.sh <путь к проекту>`.
   Red graph integrity means stop, repair, log; dangling dependencies can wait forever.
   For a proven registration-only discrepancy, use the bounded policy below.
5. **If missing, append the compatibility format marker before launching:**

   ```
   <дата> <время> [dispatcher] Формат журнала: с этой строки каждый запуск агента записывается с ролью и моделью
   ```

   From that point, integrity requires a launch record per block, not before.
   Do not make pre-policy history retrospectively fail and halt existing builds.
6. **Reconcile design mappings.** If `docs/furca/design/map.md` exists, every
   reference module needs a block/tasks mapping. Missing mappings become your
   `chores` before dispatch, never invisible future work.
7. **If nothing is actionable, state the actual reason.** All done, awaiting
   answers, and an outdated graph look identical to dispatch. Before claiming
   completion, compare the tracker:
   `python3 <forge_home>/templates/state/tracker.py <путь к проекту> list --state open`.
   Far more open tracker issues than graph tasks means stale state, not a
   finished product; say so and repair. A measured graph showed 171 done against
   74 open tracker issues and sat idle for a month and a half.
8. Open questions block **only** tasks in their blocked column, not the whole build.
9. **Prevent sleep throughout background work**, not per agent. Otherwise one
   wrapper releases protection while others still run and fail with
   `Your computer went to sleep mid-response`. On macOS use background
   `caffeinate -i -s -w <pid сессии>`: idle/system sleep, with system protection
   only on mains. No `-d`/`-u` display assertions. Windows:
   `powercfg`/`SetThreadExecutionState`. Bound duration and remove on exit.
   Tell the owner protection and expiry in one line; lid closure/battery are
   not covered. Verify `pmset -g assertions` includes your process's
   `PreventUserIdleSystemSleep`.
10. Log a `[dispatcher]` entry with starting task counts/statuses and ready blocks.

### Mid-build block registration

Immediately after creating or changing a block's registration, reconcile its
`docs/furca/blocks/<name>.md`, `docs/furca/plan.md` entry and `tasks.md` graph rows,
then run both existing checks against the current consumer project:

```bash
bash <forge_home>/test/package.test.sh <путь к проекту>
bash <forge_home>/test/state-format.test.sh <путь к проекту>
```

This same boundary applies immediately after adding a task row or changing its
block reference in `tasks.md`, even when no block file or plan entry changed.
Validate against declared blocks, retaining the existing `chores` exception.
An undeclared block reference holds affected dispatch and acceptance; do not
close that same wave until the reference is repaired and both checks pass.
Apply the policy below for unrelated ready blocks.

Run at this mutation boundary, before affected dispatch or acceptance, including
registration edits made during acceptance; do not wait for another top-level
invocation. Pass the actual project path: no-argument fixture/self-test success
does not validate its graph. Inspect both results. A missing plan entry or graph
task holds the affected block and its dependents until repaired and both checks
pass on the updated state. Log the concrete failure and repair. Continue
unrelated ready blocks only when the failure is demonstrably confined to that
registration and their unchanged contracts/dependencies remain valid; an unknown
scope or other graph-integrity failure still stops dependent dispatch/acceptance.
This adds no ordinary product test or environment change or full-suite requirement.
Repository method proof: `python3 test/block-registration.test.py` uses disposable
documents and simulated launch decisions, not real consumer builds.

## Step 2 — select work

**`chores` tasks are not product blocks and do not go to block agents.** The
dispatcher collects research, access, and owner-answer updates directly, or waits
with `blocked:Qnnn`. No dedicated block worktree.

**Before first dispatch, actually run the main checkout's declared checks**,
rather than checking for a file. A successful runner with no tests yet is enough.
Measure elapsed time and log it for every brief: a multi-minute full run is
expensive, and an uninformed agent repeats it after every edit.
Missing command/dependencies or a runner startup failure is your `chores` task,
resolved before parallel launches. Otherwise agents independently create shared
dependency/runner files and collide on merge. A trial on 08.08.2026 spent
uncontracted work on `.venv`, runner installation/configuration.

**Give every parallel block an isolated stand**, including all of:
- A **port range**, not one port: app, database, demo, sometimes healthcheck.
  Otherwise an agent innocently takes a neighbor's assigned port.
- A **compose project name** `<проект>-<блок>`: shared defaults from
  `docker-compose.yml` let another `up` take containers/ports and `down -v`
  destroy shared data.
- A **private scratch directory** `<каталог-черновик сессии>/<блок>/`, created
  by you and named in the brief. Shared `check.log` was truncated by two
  blocks on 16.09.2026, with duplicate `EXIT=` and ten minutes of reading the
  wrong progress; another wave overwrote a neighbor's `porcha.py`.
- A **stand host** from `stand_host`, and remote checkout
  `<stand_root>/<проект>-<блок>`; without stand_root, use the SSH user's home
  `<проект>-<блок>`. An unspecified host silently implies local, violating
  machines that prohibit stands. On 29.09.2026 three blocks consumed 15.4 GB of
  16 GB swap locally; another session noticed (#161).

**A configured stand host means setup happens there.** Use
`ssh <stand_host> …`; push the block branch after every task, clone remotely,
then `git pull --ff-only`. Secret files use only an existing explicitly
authorized project-canon adapter. Without one, report
`blocked secret-transfer: adapter gap` and stop dependent setup. No renaming,
pipes, alternate transport, or weakened guards.
Forward only explicit IPv4 loopback bind/destination
`127.0.0.1:<порт>:127.0.0.1:<порт>`. Use the brief's paired open/close commands:
one relative `./t.sock` after `cd` into the same private block scratch.
Fill `scratch directory shell argument` and `stand host shell argument` via
`shlex.quote` as complete POSIX arguments; validate `forward port` as an
integer in the assigned range. No absolute socket expansion, existing-entry
reuse, foreign socket removal, SSH host-key/auth weakening, or global config edits.
Reserve the range on **both machines**. After the first task verify remote, not local:

```bash
ssh <stand_host> "docker compose ls -a --filter name=<проект>-<блок>"   # a row exists
docker compose ls -a --filter name=<проект>-<блок>                       # header only
```

A local stand despite a remote host is a setup defect: stop the task-owned stand
(`docker compose -p <проект>-<блок> down -v`) and correct the brief.

Log ranges/names so later waves do not reuse them. **Acceptance gets its own**
`<проект>-accept` stand on the same host; remove only it. Transfer acceptance
code with `git push origin HEAD:refs/heads/furca-accept`, not a production-triggering
main push, which is deployment. Dispatcher cleanup once deleted an active
block's database mid-smoke; do not repeat that cross-stand failure.

**Clean project-owned orphan stands on startup.** Compare `docker compose ls`
with `git worktree list`; stop those whose folders are gone. With stand_host,
inspect there (`ssh <stand_host> "docker compose ls -a"`), ensure none remain
locally, and remove abandoned remote `<проект>-<блок>` checkouts after their
stands are stopped. Also look for non-Docker orphan processes:

```bash
lsof -a -d cwd -Fpn 2>/dev/null \
  | awk '/^p/{pid=substr($0,2)} /^n/{print pid"\t"substr($0,2)}' \
  | grep -F "<имя репозитория>-" \
  | while IFS=$'\t' read -r pid path; do [ -d "$path" ] || echo "orphan: $pid $path"; done
```

Deleted cwd paths remain visible to lsof. Clean **only this project's** stands;
other projects remain foreign even when apparently abandoned.

**Only one block per wave owns schema migrations.** Distinct filenames do not
prevent two chains from sharing a parent and creating two schema heads that
cannot apply after merge. Consumers depend on the schema-owner task in the graph.
If already diverged, use an empty merge migration and explain why in the file.

**Select ready tasks, then group their block assignments.** A `todo` task is
eligible when its own dependencies are `done` and its admission gates pass.
One eligible task makes its block eligible for that ready subset; do not wait
for every task in the block. Name the selected task IDs in the brief/assignment,
leave other tasks blocked by their actual dependencies, and retain one owner
for the block. For example, dispatch A1 now when it is ready even if A2 in the
same block waits for B; completing B makes A2 eligible for the later handoff.
Capacity/width, resources, exclusions, explicit approvals, worktree readiness,
state integrity and owner/session/assignment correlation still gate dispatch.
Launch eligible block assignments within those limits. Subset completion is
not whole-block acceptance: all remaining required tasks and the full block
Definition of Done still need completion and verification.

**No launched wave means a failed run, not caution.** On 17.09.2026 two live
builds repeatedly justified no launches by window/model costs. Policy penalized
unverified delivery but not absent product work, incentivizing tooling instead.

- Log and report a separate no-product-progress failure with its reason even if
  legitimate (window, red main, open question).
- **Two consecutive such runs stop autonomous continuation.** Ask the owner what
  to build and where to spend remaining capacity; a third no-wave run is not continuation.
- An all-tooling/format/log/gate `chores` run counts as failure regardless of
  closed-task count. At least one product task avoids that count.

**Every block owns its worktree**:
`git worktree add <корень копий>/<имя репозитория>-<блок>` on `feat/<блок>`.
Shared directories collide through index, uncommitted changes, and common files.
Use profile `worktrees_root`; absent means sibling `../`, stated in the log.
Sibling copies can enter project traversal/`git clean -xdf`; honor owner policy.
Broken bridge symlinks show incompatible conventions; one persisted for a month.

**Copy non-git data rather than symlinking when size allows.**
`cd examples/foo && python3 ../../engine/run.py` follows a directory symlink
into the main checkout; relative parents then execute the wrong engine while
passing honestly. A live build lost two hours of regression protection this way.
If size requires symlinks, explicitly brief absolute executable paths, not `../..`.

**Prove readiness of every writable block/executor checkout before dispatch.**
Run `python3 <forge_home>/skills/fabrica/worktree-readiness.py <копия>` after
creation. `.furca/worktree-setup.json` declares locked bootstrap from existing
lockfiles and a minimum bounded plan check; the helper neither selects managers
nor runs the full suite. Contract/receipt:
`<forge_home>/skills/fabrica/references/worktree-readiness.md`.

Dispatch requires `ready: true`: completed bootstrap, unchanged lockfiles,
actually executed successful check, and executable pre-push with active local
`core.hooksPath=.githooks` when present. Verify independently of prepare,
including ignoreScripts installs. Do not replace/bypass foreign hooksPath;
remain non-ready until agreed composition. Missing deps/setup/contract or an
unstarted check blocks dispatch; a system interpreter is no substitute.
Do not copy main virtualenv/node_modules. Brief the receipt path, commands,
and permission to repeat only locked bootstrap without shared-file edits.

**The declared check profile includes security** from `admissio`: AITriage and
secrets. A red scan blocks acceptance; a test-run label does not bypass it.
Deterministic checks apply per block; deep VIGIL/AI-`haruspex` audits belong to
separately authorized milestones under the check policy.

**Worktree `.env` contains no production secrets.** Copy paths, state directory,
timezone, and mode; replace tokens/keys with placeholders. Otherwise legitimate
config reads put secrets in agent transcripts. Twelve copies in a day on
04.09.2026 replicated credentials before a block agent noticed. Git exclusion and
local logs do not remove exposure: context outlives tasks and abandoned copies
compound it. Grant a real model/Telegram secret only to a block that needs it,
explicitly marked production. If a secret entered logs, tell the owner and propose
rotation; retroactive log cleanup cannot remove the exposure.

**Executor worktrees need the same readiness.** `isolation: "worktree"` is not
achievable without setup. A block once ran executors sequentially in its own
checkout for this reason. If you cannot supply a ready executor checkout, say so
in the brief rather than letting the agent silently choose between conflicting rules.

**Launch blocks as `artifex`** (`subagent_type: artifex`), never an unnamed
generic agent. Model lives in `<forge_home>/agents/artifex.md`; launch composition
must not depend on dispatcher memory, as earlier prose-only selection never applied.

The definition supplies **Sonnet**: a ready brief/contract suffices; artifex on
opus consumed 26% of 30-day spending through 10.10.2026. Two cases require
explicit `model: "opus"` because the definition cannot distinguish them:

- **A block with `Complexity: hard`** in `docs/furca/blocks/<блок>.md`:
  domain core (calculations, money, rights, factual data) or security
  (authentication, secrets, personal data). Migrations, concurrency, external APIs,
  architecture are standard: visible failures are caught at acceptance.
  A missing legacy Complexity section means standard unless clearly money/rights/security.
- **Escalation after two acceptance returns**: next launch uses `model: "opus"`.
  A third identical Sonnet attempt costs more than one Opus launch. Log the reason.

A nonempty profile `agent_models.block_agent` overrides the definition, hard
selection, and escalation; pass `model` explicitly.

**`agent type not found` never licenses a generic substitute.**
Definitions may be newer than the session: retry after registry refresh delay.
If still failing, notify the owner in terminal/channel, request a Claude Code
restart, stop block launches, and return their tasks to `todo`.

**Build the prompt from `<forge_home>/templates/block-agent-brief.md`** by filling
`{{...}}`. `guard-wave-width.py` rejects unfilled `{{…}}` on artifex launches
and names fields; fill and retry (#155). Include:

- `docs/furca/blocks/<блок>.md`, the acceptance contract.
- Profile `language`; otherwise project documents become bilingual.
- Stand range, compose name, `{{stand host}}`, optional `{{stand directory}}`,
  and schema ownership. Meaningful allocations, not arbitrary numbers.
- `constitution.md`, including intake constraints such as no live-database checks.
- **Ownership**: only block code and its `docs/furca/blocks/<блок>.md`.
  Maintain state throughout, not only at the end, so interruption leaves a trail.
  **State is not a chronicle**: current position, next work, verification, remaining
  gaps. Replace old state rather than append history; `git log` already stores it.
  Six block journals reached 6358 lines, three times all product documentation,
  reread on every continuation. Maximum mutable current-state summary: 120 lines;
  the complete canonical block/API/acceptance/Definition of Done contract is
  exempt and must not be truncated. Preserve current position, next work,
  verified results and their checks, and open facts when condensing state;
  remove history, never create a second journal or duplicate canonical evidence.
  Only the dispatcher edits shared `tasks.md`, `progress.md`, `questions.md`,
  `decisions.md` in main; parallel edits cause acceptance conflicts/lost log lines.
- Work methods: tests before code in named core; investigate bugs before fixes;
  actually verify before handoff rather than infer from code.
- **Change-check profile and budget**: changed path/nearest failure and applicable
  contract checks. Reuse bounded-profile timing, not a new full-suite benchmark.
  Full integration/coverage/mutation/audit requires separate owner authorization,
  never every edit/acceptance. Include profile/composition in brief and evidence
  (21.11.2026, admissio).
- **No `sleep` waits**; use `Monitor` with an until-loop for external events.
  Harness-backgrounded `sleep 300; <опрос>` returns immediately and burns full
  context turns: 24 attempts, 165 idle turns of 398, 29% spending in 15 idle minutes.
  Explicit instructions matter: the agent found the right tool only on attempt 24.
- **Mandatory `optio` delegation conditions**: ready contract, mechanical work,
  more than a tiny change, no migrations/policies/money. Record executor versus
  self for each task. Keep criteria in the brief the agent reads; permissive prose
  previously produced zero executor launches over 26 blocks.
- No scope expansion beyond block/spec; no deciding owner questions in `questions.md`.
- Cleanup: stop server, verify free port, remove smoke rows, restore demo seed.
- Real-browser page verification, supported busy-tool fallback, and an explicit
  statement if verification could not be performed.

Mark tasks `in_progress` immediately on taking them, not afterward.

**Decision-removed work becomes `cancelled`**, with decision ID
(`D-<32 hex>` / legacy `Dnnn`) in its text. Not failed (a visible breakdown
requiring investigation), nor done (unperformed behavior misrepresented as built).
A cancelled task once appeared as failure in summaries for two weeks.

**Log timestamps come from the system:** `date '+%Y-%m-%d %H:%M'` at write time.
Models invent timezones: measured drift was 2h40m into the next day and 25 minutes
against git history. Logs define wave/block chronology; state validation now
rejects future-dated entries.

**Log every agent launch with role and actual model, including its source.**
Existing compatibility examples:

```
2026-08-08 14:05 [dispatcher] Запущен блок api: роль artifex, модель sonnet (из определения роли)
2026-08-08 15:40 [dispatcher] Запущен блок billing: роль artifex, модель opus (Complexity: hard)
2026-08-09 09:12 [dispatcher] Запущен блок api: роль artifex, модель opus (эскалация: два возврата с приёмки)
2026-08-09 10:30 [dispatcher] Запущен блок web: роль artifex, модель opus (перебила определение: agent_models.block_agent из профиля)
```

Distinguish definition, hard, escalation, and profile override. Without records,
unused executor roles were discovered only by postmortem transcript reading.
Configured and actually observed models must not be conflated.

**Do not poll a launched wave.** Agent completion wakes the session.
Status-only turns reread full context: one dispatcher consumed 19.6 million cached
tokens while waiting. For filesystem markers, commits, or ports use `Monitor`
with an until-loop, not backgrounded `sleep`. Two unchanged turns are polling, not work.

## Step 3 — block acceptance

If block registration or a task's block reference changed mid-build, apply
**Mid-build block registration** above before accepting the affected block,
including task-only changes made in this step and before closing that same wave.

**Focused direct consumers.** For a changed public API or shared source file/anchor
read or patched by tests (even with unchanged public API), first follow
[the direct-consumer contract](references/direct-consumers.md). Review discovery
against the relevant diff, including production/test importers and non-importing
text-target mutators found by bounded path/old-and-new-anchor searches in existing
test roots; retain the manifest link in the brief and handover. Run the checker below with
`--consumers docs/furca/blocks/<name>.consumers.json` before the general gate or
stand acceptance.
Every discovered direct user needs a concrete successful executed targeted receipt
or reviewed contract-based N/A. An uncovered consumer returns the block for its
narrow check; environment-unconfirmed/unexecuted receipts and reason strings do
not establish execution. Do not compensate with a full suite or execute metadata.

**Requirement coverage.** Read
[the coverage procedure](../ordo/references/requirements.md) when the project's
spec has an acceptance coverage map. Review the exact criteria due in this stage
against actual evidence in the block file, then run
`python3 <forge_home>/templates/state/check-requirement-coverage.py <project> --accept --block <name>`.
For staged work add `--tasks` with cumulative completed/current task IDs due now.
Missing, failed or stale evidence is not acceptance. A passing link check still
requires reviewing the observation and revision; it is not a substitute for the
changed flow. At final spec reconciliation run `--accept` without a block/task
filter. Legacy packages without a map remain compatible; do not manufacture a
new full-project documentation task for a small change.

A delivered block is not yet accepted.

**Start with the product question: what can a user now do that they could not do
before?** Require one sentence expressing a user action, not task/module names:
finishing an audit and obtaining its PDF, or opening a checklist from a list.
Without an answer, do not proceed. The older nine-point list checked correctness
without purpose and led a conscientious dispatcher toward tooling (17.09.2026).

Lead both acceptance log and owner report with that sentence; check numbers
follow. Tooling-only blocks can be accepted, but count them: if more than half a
wave is tooling, close with an owner question rather than silently.

**First establish whether any executor still writes the block's files.**
The handoff must name executors and their state. Wait for unfinished work or
explicitly decide it is unnecessary and log that decision. **Do not edit until
ownership is clear**; a dispatcher once unknowingly raced a live executor.

Then perform every applicable step in order:

1. **Inspect the agent's changes**, using
   `git diff <основная ветка>...HEAD` (**three dots**) or `--right-only`.
   Two dots includes your concurrent state changes as apparent agent deletions.
   Check contract fit, scope, secrets, and untouched shared state:
   `git log --oneline <ветка>...HEAD --right-only -- tasks.md progress.md` must
   be empty.
2. **Merge into main and remove the worktree** (`git worktree remove`).
   The dispatcher resolves conflicts with cross-block context.
   **Stop its stand before deleting the folder**:
   `docker compose -p <проект>-<блок> down -v`, or remotely
   `ssh <stand_host> "docker compose -p <проект>-<блок> down -v"`;
   remove remote `<stand_root>/<проект>-<блок>` afterward with its shell.
   The block closes forwarding; if not, inspect `ps` and kill only that
   task-owned SSH forwarding listener. Docker projects outlive directories;
   deleted compose files make cleanup harder. Two abandoned stacks once consumed
   a CPU core and database each for four/five days.

   **Stop non-Docker processes before deletion too.** A detached next-server
   survived acceptance by an hour on 11.09.2026 with a deleted cwd, absent from
   worktree/docker lists and idle CPU. While the folder exists:

   ```bash
   lsof -a -d cwd +D <копия> -t
   ```

   Inspect `ps` for **each** PID and stop only processes you launched;
   stopping an npm exec parent does not stop its detached server.

   **Verify cleanup rather than assuming it:**

   ```bash
   git worktree list | grep <блок>                  # empty
   lsof -a -d cwd +D <копия> -t                     # empty, including after deletion
   lsof -nP -iTCP:<порт блока> -sTCP:LISTEN         # empty
   ```

   Remote fourth check:
   `ssh <stand_host> "docker compose ls -a --filter name=<проект>-<блок>"`
   must show only the header. **Acceptance requires these results.** Five
   abandoned worktrees were found manually, two with unmerged code while tasks
   remained in_progress for two and a half weeks.
3. **Run applicable checks in a fresh clone.** At block acceptance, run block
   tests, direct-consumer checks, and the fast core-reference command declared
   in `CLAUDE.md` (seconds, not minutes). At wave close, use the declared
   bounded integration profile once. A full suite, coverage/mutation campaign,
   or audit requires separate explicit owner authorization under the later
   21.11.2026 check policy; older full-wave wording does not override it.

   **An end-to-end product scenario closes a wave**, not a check run. Green
   tests without a working whole user capability mean no product progress.
   On 17.09.2026 two staged builds had green blocks without advancing the spec.

   Full suites at every block were measured as expensive with no extra defects
   found in a parallel-build week. Live runs instead caught deployment failures,
   502s, and a Cyrillic installer failure missed by `bash -n`; fresh diff review
   helped too. Direct-consumer checks remain necessary because blocks can break neighbors.

   **Refresh the dispatcher's own copy after a merge that touched dependencies.**
   If the merged diff changed a dependency file (`package.json`, a lockfile,
   `pyproject.toml`, `requirements*.txt`, `go.mod`, etc.), bring the main
   copy's environment up with the project's canonical command (`npm ci`, ...)
   **before** running gates or pushing. Otherwise the pre-push hook runs
   in a copy without the new packages, goes red, and blocks the push with only
   `failed to push some refs`, which looks like a branch divergence; a green
   fresh clone next to a red main copy is this symptom, not a broken block
   (20.09.2026: four packages added by one block, five red checks).

   Clone main to a temporary directory:
   `git clone <путь к основной копии> <временный каталог>`.
   A local clone copies files rather than using the network. Use it also for
   the code-removal negative check. Required test databases stay in the remote
   acceptance stand when `stand_host` is set, reached by forwarding; never
   start a local database even once.

   **Green worktree/red clone means not accepted**: something needed is missing
   from git. Commit safe `.env.example` names/placeholders, not secrets.
   Manually assembled build/cache/data state must be reproducible through the
   canonical command; clone execution catches this better than visual rules.

   **Use the declared command**, located in `docs/furca/plan.md` Quality checks,
   not a session-specific substitute diverging from CI/hooks. Existing but red
   command → not accepted. No command in an older project → create `chores`,
   perform a temporary equivalent run, and explicitly log the missing entry point;
   do not let a one-off command replace durable project work.

   Run applicable declared static checks too: red lint, boundaries, dead code,
   or coverage means not accepted. Missing/empty Quality checks is a preparation
   defect: create `chores`, invoke `admissio`, install checks before the next block.
   Delegate thousand-line logs to `lector` (`subagent_type: lector`) for failure lines.

   **Read the machine report from your own run**, not just exit code 0, which
   also represents zero executed tests. Reconcile executed, skipped, and
   contract-required checks using the declared report format/path.
   Reject unexplained skips, unexplained shrinkage against comparable previous
   acceptance, and contract criteria without an executed check. Conditional
   registration (`if (!DATABASE_URL) return`) can remove tests entirely;
   environment skips can be ignored; nonfailing assertions can count as execution.

   When coverage is measured, also read the **measured-file count** from that
   report and compare it with the previous comparable acceptance for the same
   measurement scope. A sharp file-count drop while coverage rises indicates
   sample shrinkage, not improvement: reject unexplained shrinkage even if the
   relative coverage floor passes. A missing measured-file count leaves this
   comparison unverified; do not claim verified coverage improvement or an
   unchanged sample. This does not require running coverage for a bounded check
   that does not measure it.

   **Coverage floor is relative**, not below the previous comparable acceptance.
   Absolute constitutional targets alone do not reject blocks (28.08.2026,
   61 defects; absolute floors caught none and encouraged assertion-free tests).
   Record executed/skipped/coverage/measured-file count in **one line after the
   product result** (mark coverage and its file count not measured when applicable),
   not separate reports for redundant shrinkage mechanisms.

   For legacy projects without prior numbers, establish and label the baseline;
   do not apply prior-count/coverage comparisons. If no machine report is declared,
   create `chores`, accept this run by exit code, and explicitly log that
   composition was unverified. As with launch markers, new policy is not retroactive.

   **Schema changes require migrations on an empty database**, not one already
   migrated: only a fresh application exposes divergent schema heads.
4. **Actually exercise the main `spec.md` scenario**: endpoint, page, or bot command.
   Green tests and a working product are different claims.

   **Prove the gate with corruption.** Break the relevant code, verify red, then
   restore a pre-corruption file copy. A green gate may execute another checkout
   through symlinks, built artifacts instead of source, or the wrong interpreter
   while producing plausible numbers. Exit codes cannot reveal that mismatch.

   **For an explicitly invoked corruption check**, take a private pre-check source
   copy and hash; refuse a concurrent source delta before mutation. Require exactly
   one mutation target and changed bytes. For each relevant Python subprocess,
   allocate a fresh private `PYTHONPYCACHEPREFIX`: `PYTHONDONTWRITEBYTECODE=1`
   prevents writes but does not prevent stale bytecode reads. After the check,
   restore the private copy only if the current source hash matches the expected
   mutated bytes; otherwise stop without overwriting the concurrent delta and
   retain the copy for reconciliation. Verify the restored hash equals the
   pre-check hash. Never delete another task's `__pycache__`. This adds no ordinary
   test environment/cache change, mandatory campaign or CI flag. See the
   [method proof](references/direct-consumers.md#corruption-check-isolation).

   **Prove observable behavior before judging the test.** Inspect the mutation
   diff to confirm the intended location, then directly exercise the target
   function/output in the chosen scenario before and after mutation and observe
   a changed result. Changed source bytes or exactly one replacement alone are
   insufficient. Only then evaluate whether the test detects that change. An
   ineffective mutation proves neither a weak test nor testing success: stop
   that assessment and choose a mutation/scenario that changes the relevant
   behavior. See [method proof](references/direct-consumers.md#observable-mutation).

   **Scope measurement claims.** Before reporting a zero or count produced by a
   custom filter (length threshold, patterns or file list), inspect what it
   discarded, including the boundary and shorter eligible items. If that does
   not establish the claimed scope, use a cheap alternative count with a different
   method and reconcile any discrepancy before claiming the result. On the same
   result line name the measured subject/object, unit and scope; include the
   denominator only when it affects the conclusion. Omit ratios that do not
   inform a decision. A changed subject, unit or denominator is a different
   measure, not a comparable recount. No second agent or historical full audit
   is required. See the [method proof](references/direct-consumers.md#scoped-measurement).

   **Require executable provider/consumer contract checks** for contracts touched:
   consumer calls what is declared; provider supplies it. Missing → not accepted.
   Sole legacy exception: no contract checks exist anywhere yet; create
   `chores` and log the introduction instead of returning this block. Parallel
   agents otherwise discover mismatches only after merging somebody else's work.

   **Screen changes require reference comparison** against `docs/furca/design/`.
   Use `norma` (`subagent_type: "norma"`, own role model) with reference module,
   live page or block screenshot paths, and empty/loading/error/forbidden states.
   It returns text discrepancies. Do not read screenshots yourself: 30–180 thousand
   tokens persist and reread each turn; 40 reads consumed 20% of block-agent spending.
   A hook restriction does not waive comparison. Match actual screens, not vague
   resemblance. Differences become graph tasks or owner questions; never silently accept.
   No reference for existing screens → preparation `chores`; reconcile under
   ordo's Late design reference before the next screen block.

   Also exercise affected spec scenarios as a user, including failures and
   authorization (step 6.1). This is partial reconciliation, not the final full
   pass. Fresh review found 49% of measured defects versus zero from block units.
   A discrepancy means a `tasks.md` task and an unclosed block, not acceptance with a caveat.

   **Clean your smoke environment and verify the port is free.**
   `pkill -f "node src/server.js"` misses a command with intervening flags;
   `kill %1` may kill npm but leave node. First stop your compose stand
   `docker compose -p <проект>-accept down -v`, or remotely
   `ssh <stand_host> "docker compose -p <проект>-accept down -v"`.
   Close your forwarding; remote
   `ssh <stand_host> "docker compose ls -a --filter name=<проект>-accept"`
   must show only the header. Then inspect and stop only the owned app listener:
   `lsof -nP -iTCP:<порт> -sTCP:LISTEN -t`, and recheck the port.

   **Never kill a database-port listener or any process you did not launch.**
   `com.docker.backend`/`docker-proxy` may own that port; killing it stops the
   Docker daemon and every container. On 17.09.2026 this caused seven minutes'
   downtime for two unrelated projects. Inspect `ps` before killing.
   Remove smoke-created rows from shared databases and restore demo data with the
   canonical seed, just as required of agents.
5. **Verify block docs**: `docs/furca/blocks/<блок>.md` matches reality,
   `progress.md` has updates, `CHANGELOG.md` is current. Otherwise return.
   Check **this stage's DoD**, not later stages in a whole-block contract.
   Stage labels live in the block file; documentation is part of completion.

   Every task commit must say `Executor: optio|self`. Use the brief's command
   (`templates/block-agent-brief.md`), scanning anywhere in the message and
   emitting `<хеш> <optio|self|—>`, not `%(trailers)`: a blank before
   `Co-Authored-By:` hid markers (#133, #153, #173). — means missing.
   Do not rewrite history over a blank line. Missing attribution → not accepted;
   otherwise executor-role use becomes invisible. At block close, log executor/self
   task totals in one line.
6. **Rights/schema/authentication/money changes need independent review before acceptance.**
   Use the diff, not intuition, to decide:

   ```bash
   git diff <основная ветка>...HEAD --right-only --name-only | grep -Ei 'migrat|schema|policy|rls|auth|login|session|payment|billing'
   git diff <основная ветка>...HEAD --right-only | grep -Ei 'create policy|grant |revoke |alter role|password|token|jwt|secret'
   ```

   Both empty → skip. Any result → a reviewer who **did not build the block**.
   Prefer an available owner specialist for database/security/silent failures;
   names are not hardcoded because installations differ. Otherwise review yourself:
   - What can each role **write**, not only read? Read restrictions alone allow inserts.
   - PostgreSQL permissive policies combine with **OR**; added permissive policies
     do not narrow access. Use `as restrictive` when restriction is intended.
   - Can a member elevate rights by modifying their role/membership?
   - Are approved/closed records protected by status **in policy**, not only code convention?
   - Do aggregates/totals reveal hidden data?

   On 08.08.2026 an independent diff reviewer found all of these in live commit
   `10219f5`; the original build found them only at later spec reconciliation.
   Log reviewer/method, findings, and repairs; fix **before** accepting.
7. **Verify agent cleanup**: free port, no shared smoke rows, canonical demo data.
   Return unfinished cleanup to the agent rather than doing its assigned work.
8. **Close tasks** as `done`, log, and close corresponding GitHub Issues if present.
   First verify exactly the rows whose tracker links will be used:

   ```bash
   python3 <forge_home>/templates/state/check-tracker-issues.py <путь к проекту> --repo <owner/tracker> --tasks T001,T002
   ```

   `.furca/tracker.json` scopes tracker/label under
   `<forge_home>/templates/state/tracker-routing.md`; `--repo` only verifies agreement.
   Use the actual tracker and accepted task IDs. Only exit 0/`status: verified`
   authorizes link use. `unconfirmed` leaves tracker work incomplete without
   blocking independent product work.
9. Recompute newly ready task rows and **dispatch in this same turn** (step 2).
   For a block already owned, send the newly ready task IDs to its current owned
   assignment through the runtime-supported handoff/resume route, preserving
   owner/session/assignment correlation. Reread task status and pending handoff
   records first: repeated completion of B must not dispatch A2 twice or create
   a second block owner. A queued message is not execution proof; record actual
   admission/start or work evidence for those task IDs before claiming execution.
   If the owner is absent or cannot receive work, record the facts and use only
   the existing authorized runtime-specific resume path from saved project state.
   Its continuation rules remain authoritative, including a fresh named role
   where required; marker age is not takeover permission. Reapply the existing
   dispatch/admission gates and immediate state-integrity checks. Do not yield
   between acceptance and the next permitted dispatch; intention is not a launch.

A failed item means not accepted. Return a concrete discrepancy list; do not mark
the block's tasks done.

### Dispatcher completion instead of return

If the block honestly discloses a tiny unfinished item, completing it yourself is
normal when returning costs more: minutes, not hours; unchanged block contract;
no need for the full block context. Return everything else.

First ensure no live executor owns the file. Log dispatcher completion explicitly
so block attribution agrees with git history.

## Step 4 — owner questions

A choice without a reasonable default becomes a question:

1. **Recording `Qnnn` and sending it are one action.** Create an `open` row,
   list only genuinely dependent tasks, and send immediately under
   `<forge_home>/templates/telegram-protocol.md`, batched with other pending
   questions, options, and recommendation. Send each question once.
   Otherwise an unsent open row looks identical to a sent one; the owner cannot
   answer an unseen question. One sat for a day on 13.08.2026.
   Mark sending in the row with its date so later sessions neither duplicate it
   nor wait for an answer that was never requested.
2. Mark dependent tasks `blocked:Qnnn`; continue all independent work.
3. **Read channel inbox after every dispatcher task**: block acceptance, log
   update, return to state. Merely checking at acceptance/state restoration was
   insufficient: a meridius answer waited 2.5 hours on 17.09.2026 (#118).
   Continuity can detect unprocessed answers once per batch, at most once a
   minute; this is a safety net, not a replacement for cheaper timely reads.
   **Scope by your project name**, or another build loses its answers:

   ```bash
   project="$(basename "$(git rev-parse --show-toplevel)")"
   curl -s "$CHANNEL_URL/inbox?project=$project" -H "Authorization: Bearer $FURCA_SECRET"
   curl -s -X POST "$CHANNEL_URL/ack" \
     -H "Authorization: Bearer $FURCA_SECRET" -H 'content-type: application/json' \
     -d "{\"ids\":[<id>],\"project\":\"$project\"}"
   ```

   Derive project exactly as for notify
   (`<forge_home>/templates/telegram-protocol.md`); differing notify/inbox
   names silently lose answers.
   `409` on ack means some answers belong to another project and remain
   unacknowledged. Do not retry as a network error or treat them as yours.
   Unaddressed non-reply messages are visible to all builds; if clearly about
   another project, neither apply nor acknowledge them.
   Timely reads are cheap; ignored owner instructions can waste days. An
   instruction against showing a demo sat ten hours, another alert answer five days.

   **Channel silence is not owner silence.** Empty response, disconnect,
   timeout, or `503` means unknown whether answers exist. Never log it as an
   unresponsive owner. Warn in terminal, log channel failure, continue under
   channel-off behavior with file-backed questions. A container once stayed Up
   through a seven-hour hang with answers untouched.
   `GET /healthz` provides persisted `last_poll_ok_at`, `pending_answers`,
   and `oldest_pending_sec` to distinguish polling health and backlog.
4. Owner answer → `answered`, unblock its tasks, continue.
5. Delegation → adopt the recommendation, record `кто: auto` in `decisions.md`,
   mark the question `auto` with a decision link, unblock. The summary exposes it.
6. A reasonable default requires no owner question: decide, log `кто: auto`,
   continue. Owner attention is costly.

## Step 5 — when everything is blocked

Work any available task. If all await answers/dependencies, do useful work without
conflicting with unfinished blocks: align docs with built behavior, fill meaningful
test gaps in completed blocks, prepare isolated English demo data, or reconcile
completed scenarios with the spec.

When no useful work remains, log why, alert under the protocol, and **disable
continuity**:
`python3 <forge_home>/hooks/keep-building.py --stop .`.
The build is **waiting, not complete**. Holding turns with nothing actionable
wastes allowance; answers require another message, not an automatic wakeup.
Resume with this same command and reenable mode before work.

Do not promise automatic resumption: the old pause wording described a mechanism
that never existed. A supposedly complete build with unanswered questions falsely
signals success.

## Step 6 — reconcile with the spec

**Two passes; the first does not wait for an empty graph.**

**After every wave**, exercise the affected end-to-end `spec.md` scenarios as
a user and log results. Accepted blocks/green checks do not close a wave; a
working complete capability does. If the scenario fails, finish it before the
next wave. Finding it five waves later is dearer. On 17.09.2026 this check never
ran in builds with 25 and 18 open tasks because acceptance kept growing the graph.

**Final reconciliation**, once no `todo`/`in_progress` remains, uses a fresh
reviewer who did not build it. Check all MVP criteria, cross-block scenarios,
and seams beyond step 3's block-local checks.

1. Read `spec.md` and **exercise the product**, not its code. Include failures:
   empty input, unavailable dependency, repeated request, cancelled operation;
   **authorization**: another user's resources and unauthenticated access.
   Of 61 missed defects across two runs, rights were 23% and checks incapable
   of failure another 19%; happy paths cannot expose them.
2. Each discrepancy becomes a `tasks.md` task linked to its spec criterion.
3. Build through steps 2–3 and repeat.
4. Log `[converge]` each iteration.
5. Keep a `chores` task in the graph for the active reconciliation iteration,
   not merely log prose. Otherwise a fresh state-first session sees all done
   and silently skips an unfinished phase.
6. Finish when an iteration finds no discrepancies; log that explicitly.
   `converge_limit` is a ceiling, not a target: a clean second iteration needs
   no third just because the limit is three.
7. Never exceed `converge_limit`. If differences remain, report them, why they
   remain, and proposed next steps; no silent extra work or false agreement.

## Step 7 — run the product

1. Use `test_platform`: `local` means this machine, a hostname means containers
   there. If `local` conflicts with configured `stand_host`, do not start any
   local stand: use the stand host for the product too and explicitly tell the
   owner rather than discover the restriction through a guard refusal.
2. Demo data is **English**, isolated from all real data; demo access needs no registration.
3. **Actually open and exercise the main scenario.** Log this exact compatibility
   marker, which missio searches to prove the product has worked:

   `YYYY-MM-DD HH:MM [dispatcher] Продукт запущен и проверен на тестовой площадке <площадка>: <что именно проверено>`

   Do not freely paraphrase its machine-recognized portion.
4. Record product state once in one canonical log entry: currently running or
   stopped, address, and **exact restart command**. A successor should read
   documents, not reconstruct state from other transcripts/ps. Stop an unneeded
   instance, but explicitly say it is stopped.
5. **Inventory resources outside git**: working/test databases, processes,
   ports, worktrees, installed dependencies, containers, external resources.
   One row each with discovery command, such as `psql -l`,
   `lsof -nP -iTCP:<порт> -sTCP:LISTEN`, `git worktree list`.
   Deleting a project directory does not remove this footprint; it otherwise
   resurfaces as unexplained ports/databases. For an intake-marked disposable
   trial, clean it yourself and record what was removed.
5a. **Show human-visible changes to the owner**: new/renamed screens, wording,
   or workflow changes, not every accepted block. Batch block-agent browser
   screenshots in one `show` message with one sentence describing the change.
   Continue without waiting; collect replies with later inbox reads.
   Of 61 defects, 13% concerned confusing onboarding, duplicate buttons, lost
   hints, or drifting locales missed by tests/spec checks. Showing the owner
   early catches what only people can judge.
6. Send readiness under the protocol: link, demo access, reconciliation outcome,
   known discrepancies.

## Step 8 — run retrospective

Readiness notification is not the final step. Identify system-level obstacles and
turn each into system backlog work so future projects avoid the same intake gaps.

1. Fill `<forge_home>/templates/retro.md` into `docs/furca/retro.md`,
   following its header.
2. Use facts from `progress.md`, `questions.md`, `decisions.md`, and acceptance
   returns: stalls, unnecessary questions, autonomous decisions. Generic praise
   is not a retrospective.
3. This concerns the **system**, not the product; unresolved spec differences
   remain project `tasks.md` work (step 6).
4. Resolve the system tracker under
   `<forge_home>/templates/state/tracker-routing.md`. Pass canonical source
   checkout: Claude `forge_home`; Codex `source` from
   `$CODEX_HOME/furca/installation.json`, not the runtime bundle.
   Its `.furca/tracker.json` defines repository/tracker/project-label.
   Remote verifies identity, not publication destination. PUBLIC → agreed private
   backlog/system label; PRIVATE → own repository. Missing config or confirmed
   visibility → step 6 without publication.
5. Read existing system tasks first:
   `python3 <forge_home>/templates/state/tracker.py <source checkout> list`.
   Create missing retrospective items through
   `python3 <forge_home>/templates/state/tracker.py <source checkout> create --title "<заголовок>" --body-file <файл>`.
   The helper supplies explicit `--repo` and project label. Follow
   `<forge_home>/templates/issue-style.md` for titles/content/tone; avoid duplicates,
   link existing/new issues in the retrospective table.
6. Missing/unauthorized `gh` or unresolved system repository: save the retrospective
   anyway, tell the owner issues were not created, and list them. Do not silently lose them.
7. **Disable continuity**:
   `python3 <forge_home>/hooks/keep-building.py --stop .`.
   Finished work no longer needs held turns; forgotten markers trap later sessions
   until age protection releases.
8. Log retrospective under `[dispatcher]` and commit; only then is the run complete.

## Resilience

- **Allowance failure** is an expected run boundary (25.09.2026), not an incident:
  commit/push written work first, log it, **disable continuity** (`--stop`),
  and alert the owner. Otherwise the guard burns the exhausted allowance.
  Do not reset live agents' tasks. `in_progress → todo` applies only to work
  you abandoned; resetting a live neighbor duplicates it next session.
  Never evade allowance through model switching or repeated calls.
- **Continuity released after several unchanged turns**: diagnose/log why no
  progress occurred; do not continue an invisible loop.
- **Session failure or compaction**: rerun to read state and continue. Immediate
  status/log writes are what make this safe.
- **After compaction, rebuild from files, not summary memory**:
  `tasks.md`, `progress.md` tail, `questions.md`, `decisions.md` (step 1).
  Summaries omit IDs and exact remaining work. If continuity holds a turn before
  compaction, save everything obtained immediately, not after another check.
- **Task failed**: mark `failed`, log cause, stop its block. Do not silently
  reset it to todo; failures must remain visible.
- **Log only proven causes.** Unknown is unknown, not a plausible guess that
  future sessions treat as fact. Simultaneous agents were once labeled an
  infrastructure failure when the owner had merely closed the laptop.
- **Several agents stop together without commits**: first inspect sleep evidence,
  uptime/log gaps, `pmset -g log | grep -i sleep` on macOS. Empty worktrees and
  simultaneity indicate environment failure rather than coincidental defects.
- **Sleep failure does not consume a substantive retry.** That allowance concerns
  completed unusable results. Retry environment failures after enabling sleep
  protection (step 1.9).
- **Continue interrupted work rather than restart** when the runtime supports it:
  saved context/files make finishing cheaper. Research agents had written 120/86
  lines before interruption; restarting would discard them. Respect runtime-specific
  continuation limits.
- **A block agent dies before handoff** (connection, overload, allowance): do not
  mark failed, because its task was not checked.
  1. Rescue commits, `blocks/<блок>.md` state, and **uncommitted files**.
     Run applicable checks; commit verified salvage with a neutral recovery note.
  2. Verify salvage yourself, including `package.json` and other entry points.
     Unexecuted scripts commonly fail.
  3. Relaunch as a continuation: list completed/accepted work not to redo and
     known defects.
  4. Log each step so preserved work remains visible.
- **An entire wave stops at once** near final checking/smoke/docs: investigate
  shared allowance failure, not coincidental task failures. Parallel agents
  consume it faster and often lose their last verification.
  1. Rescue worktrees sequentially, most unsaved work first.
  2. Do not immediately relaunch the same wave into the same exhausted window.
     Choose waiting for reset or sequential blocks, respecting machine capacity,
     and log the decision. The allowance-based width mechanism was removed.
  3. Log actual refusal and time, not `--check` percentages from stale/unknown
     accounts as facts.
- **Commit small, often, and separately by block**; a final large commit loses work on failure.
- **Stage named paths**: `git add <файл> <файл>`. Nobody uses `git add -A`,
  `git add .`, or `git commit -a`: not dispatcher, block agent, or executor.
  Other sessions, comparison data, and unfinished neighbor files share working
  directories. Blanket staging silently captures them under misleading messages;
  observed examples included an unrelated document in a CSRF task and unfinished
  translations in a styling commit. Personal data would require history cleanup.
- **Before committing, inspect `git diff --cached --name-only`** against ownership.
  Investigate unexpected paths rather than commit them; this also catches wrong paths.
- **Restore corruption checks from private pre-check copies**, never
  `git checkout -- <файл>`, `git restore`, `git stash`, or `git clean`, which
  discard concurrent uncommitted edits. Copy before corruption and restore that copy.
