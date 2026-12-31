---
name: ordo
description: Starts a FURCA project and takes it from one sentence to an approved document package — owner intake, autonomous research, brainstorm limited to unresolved choices, product name, constitution, spec, screen reference, technical plan, blocks, task graph, and repository with Issues. Invocation aliases (RU) "новый проект", "начать новый проект", "заведи проект", "форджани проект". Invocation aliases (EN) "new project", "start a project", "forge new". Stops at the approval gate; building requires a separate command.
---

# ordo

Prepare a project for autonomous building. Input: one owner sentence about a
product. Output: a repository with a complete agreed document package and a task
graph that can be built without the owner.

Five phases: **intake** (with the owner) → **research** (without the owner) →
**brainstorm** (with the owner, unresolved choices only) → **product name** →
**documents**. End at a gate: building does not begin until owner approval.

## Boundaries

- **Do not build the product here.** No product code: only documents, state files,
  and an empty repository skeleton. Building is a separate command.
- **No external actions without confirmation.** Creating the project directory,
  GitHub repository, and Issues requires explicit owner approval in this
  conversation. Never create databases, domains, or paid resources here; record
  missing resources in the intake and tasks.
- **Do not ask questions already answered in files.** Read provided requirements,
  specs, and correspondence before discussion; transfer their facts into the
  intake, marked as originating from a document.
- **No secrets in git.** Values belong only in `.env`, added to `.gitignore`
  before the first commit.

## Step 0 — settings

1. Read `~/.claude/furca/profile.md` and `forge_home`.
2. Read `<forge_home>/config.defaults.md`; profile frontmatter overrides defaults.
3. Read `language`, `session_model_recommended`, `agent_models`, `test_platform`
   (default when a project has no platform), and `telegram`.
   **Conduct intake and write all project documents in arbitrary `language`,
   with English fallback.** The system itself remains English for transfer to
   other readers. Product demo data is always English regardless of project language.
4. **Tell the owner which model will prepare the project.** You conduct intake,
   brainstorming, specification, and research synthesis; the owner selects your
   model through `/model` or `claude --model`. Read your model from the system
   prompt and compare with `session_model_recommended`. If different, give one
   line naming <модель>, recommendation <рекомендация>, and `/model`; switching
   is still cheap before context grows. This is the right moment because intake
   decisions shape the entire project. If the owner declines or is silent,
   continue with the current model without insisting.

Missing profile: explain in one line and stop. Without `forge_home` templates
cannot be located, making this command unusable. Ask the owner to run
`install.sh` from the system repository.

## Step 1 — where the project lives

First determine whether the project is new or existing. An existing code
repository in the current directory, or an owner-provided existing path, means
case B. If unclear, ask exactly one new-versus-existing question and record the
answer as the first line of intake section 0; do not ask again in step 3.

**Case A: no project yet.**

1. Derive a short **working** slug in Latin letters and hyphens from the idea,
   such as `url-shortener`. This is a preparation directory name, not a product
   name; choose the real name with the owner in step 6 after understanding the product.
2. Show the full directory path (beside the current directory unless the owner
   chose another location) and **request confirmation**. Only the path is being
   asked here; do not create directories in unexpected places.
3. After approval, create the directory, `git init`, `.gitignore` (at least
   `.env`, dependency and build directories), and an empty `.env`.

**Case B: product or code exists.**

1. Work **in its existing repository**; no new directory or `git init`.
2. Overwrite nothing. Existing `docs/furca/` means an interrupted/repeated run:
   proceed to step 2 and resume.
3. Extend the existing `.gitignore`, never replace it; ensure it contains `.env`.

In either case, copy four `<forge_home>/templates/state/` templates:
`tasks.md` and `progress.md` at root, `questions.md` and `decisions.md` under
`docs/furca/`. Copy them unchanged, including instructional rows; other commands
parse the format. Copy `<forge_home>/templates/state/check-ids.sh` to executable
`scripts/check-state-ids.sh`, `new-decision-id.py` to
`scripts/new-decision-id.py`, and `check-decision-links.py` alongside them.
The standalone checker rejects active task references to explicitly cancelled decisions.

Generate new IDs with `python3 scripts/new-decision-id.py`: `D-` plus UUID4
(32 lowercase hex characters). Preserve legacy D001 and references. Do not choose
a maximum number across branches; independent sessions can still collide.
Add project CI step `bash scripts/check-state-ids.sh` (see `admissio`):
git merges duplicate IDs from parallel branches without conflict, and project CI
does not have a FURCA checkout.

## Step 2 — resumption rule (read before starting)

This command must survive session failure:

- **After every completed phase**, append
  `YYYY-MM-DD HH:MM [setup] <что сделано>` to `progress.md` and commit immediately,
  not at the end. An uncommitted phase is incomplete.
- **A repeated run resumes rather than restarts.** Read the log and existing
  `docs/furca/` files; continue from the first unfinished phase. Do not reask
  settled questions or overwrite completed work.
- **An unfinished intake is not a reason to restart it.** Sections are saved
  incrementally to `docs/furca/intake.md`; resume at the first unanswered section.

## Step 3 — phase 1: intake

**Clarify meaning, not just fields.** Read
[requirements.md](references/requirements.md) for this phase, the brainstorm and
the document gate. Resolve materially ambiguous terms with concrete scenarios;
record settled requirements immediately, including limits and forbidden behavior.
Reuse existing canonical docs and delegated decisions; do not add an interview to
a clear small fix or another approval gate.

Use the configured `intake` role model for this phase.

1. **Read all provided material before the first question**: requirements, spec,
   correspondence, transcript.
2. Copy `<forge_home>/templates/intake.md` to `docs/furca/intake.md` and follow
   **template order**, starting at section 0. If the intake exists, do not
   overwrite it; resume at the first section without answers.
3. The intake header's rules for unknown answers, skips, and follow-ups are
   mandatory; do not duplicate them here.
4. **Section 0 determines the rest of the discussion.** Its branching table is
   operative: live users prohibit live-database checks throughout and must
   become a constitutional constraint in step 7.
5. **Check section E access immediately.** For each filled subsection, execute
   its smoke command and record the actual result: `✅` for success, `❌` for
   failure. Never mark success without execution; false access claims otherwise
   surface only after building, at deployment. If no check command exists, record
   not checked rather than `✅`.
6. **Secret values go directly into `.env`**; only names enter the intake.
7. Save each section immediately on completion.
8. Complete the intake's Coverage block. Every `❌` resource and unresolved item
   becomes a step 7 task; lose none.

An unanswered question that does **not block** preparation becomes an `open`
`questions.md` row. Delegated decisions do not remain questions: decide during
brainstorming or step 7 and record in `decisions.md` with `кто: auto`.

Phase complete → log and commit.

## Step 4 — phase 2: research

Tell the owner that this phase proceeds without them and you will return with
findings. **Prevent idle sleep first.** This is precisely when the owner leaves
and background agents die with `Your computer went to sleep mid-response`.
Three research agents were lost this way: one wrote nothing; two stopped after
120 and 86 lines.

Protect **the whole phase**, not each agent: a per-agent wrapper releases its
protection while other agents still run. On macOS, run
`caffeinate -i -s -w <pid сессии>` in the background: `-i` prevents idle sleep,
`-s` prevents system sleep on mains power; avoid `-d`/`-u` because they keep
the display on. On Windows use `powercfg` or `SetThreadExecutionState`.
Bound protection in time and remove it on phase exit. Tell the owner it is on
and its limits in the same line: lid closure bypasses assertions, battery power
disables `-s`. Verify with `pmset -g assertions`.

**Continue interrupted agents instead of starting over.** Their files are
already on disk; finishing missing work is cheaper than repeating research.
Sleep interruptions are environment failures, not invalid results, and do not
consume the substantive retry allowance. **Launch researchers as `exploratio`**
(`subagent_type: exploratio`); its model is defined in
`<forge_home>/agents/exploratio.md`. Do not use unnamed general-purpose agents,
which silently inherit the session model and erase the role (as before 07.08.2026).
The sole override is nonempty profile `agent_models.research_search`, passed as
explicit `model`. **Synthesize the report yourself** with the session model.

On `agent type not found`, definitions may be newer than the session. Retry
after the registry refresh delay; if still failing, tell the owner a Claude Code
restart is needed. **Never substitute a generic agent.** The intake is saved,
so restarting does not lose it.

1. Summarize product, surfaces, must features, constraints, and intake unknowns
   tagged `[research]`.
2. Launch three background agents **in parallel**, each with the summary:
   - **Existing solutions**: `gh search repos` and `gh search code`; link,
     license, and exactly what can be reused for each result.
   - **Market and references**: comparable products, good and poor choices.
   - **Stack**: library documentation, versions, known incompatibilities.
3. **Each writes its own** `docs/furca/research/<направление>.md`, one finding
   at a time immediately, not one long final answer. Final responses are fragile:
   a connection loss can discard completed research. Separate files avoid
   overwrites. Return a short summary and the file path.
4. Agent prompts require **a link for every claim**, reading primary sources
   rather than descriptions, and honestly distinguishing full reading from
   title-only inspection. Unlinked findings do not count.
5. **An agent may not return**: connection failure, interruption, empty output.
   Do not silently make an incomplete report look complete:
   - inspect its file first and collect only missing work;
   - distinguish temporary environment failures (overload, rate limits,
     disconnection) from an exhausted attempt. Wait and retry environment failures
     without counting them; only a completed but unusable result consumes an attempt;
   - retry a failed agent **once**, supplying collected material;
   - if the environment prevents retries, research that direction yourself
     with your search tools into the same file;
   - after a second substantive failure, synthesize available findings and
     explicitly name the uncovered direction and reason;
   - add a collection task to `tasks.md` and a log entry. Silently lost research
     later becomes code built on incomplete evidence.
6. Synthesize `docs/furca/research-report.md` from
   `<forge_home>/templates/research-report.md`. Choices for brainstorming is
   mandatory and nonempty: finding no choices indicates poor research, not none to make.
7. Each choice states the decision, alternatives, and a recommendation with
   rationale. A recommendation is mandatory so the owner can agree rather than
   choose without guidance.

Phase complete → log and commit.

## Step 5 — phase 3: brainstorm

Use `brainstorm`. This is a brief discussion, not another intake.
Discuss **only** research choices and intake unknown/delegated decisions.
Do not reopen settled intake answers.

- One choice at a time, with recommendation and brief rationale.
- Do not show the next until the current choice is settled.
- Delegation is valid: adopt the recommendation and record `кто: auto` in `decisions.md`.
- Record owner choices differing from recommendations too, with `кто: owner`,
  so the rationale remains traceable.

Phase complete → log and commit.

## Step 6 — phase 4: product name

Use `brainstorm`; read `<forge_home>/skills/ordo/product-name.md` first.
Ten minutes: five candidates, availability checks, owner choice.
Before brainstorming the product is unclear; after documents, working slugs have
already spread through specs, design references, and tasks.

Frequent failures:
- Never assign a name silently; the owner chooses, with another round always offered.
- Present only checked candidates: `whois`, not merely `dig`, because a registered
  domain can have no delegation.
- Record the chosen requirement neutrally with rejected candidates in `decisions.md`;
  preserve the reason without copying conversational speech.

Already named by the owner in an existing project or intake → skip the phase;
log the name and its owner-assigned origin.

Phase complete → log and commit.

## Step 7 — phase 5: documents and tasks

**Preserve requirements through acceptance.** Fill the acceptance coverage table
in `spec.md` using [requirements.md](references/requirements.md). Compare it with
all resolved requirements before approval; link each criterion to its source,
block, task IDs and meaningful verification. Block contracts reference these IDs
instead of copying the criteria. Run
`python3 <forge_home>/templates/state/check-requirement-coverage.py <project>`.
Inspect its output and the written artifacts; a named skill or a successful
conversation is not evidence that the documents were saved. Legacy packages can
adopt this for the changed scope without rewriting their history.

Use `spec`. Fill `<forge_home>/templates/` without renaming or discarding sections.

1. **`docs/furca/constitution.md`**: project principles, including section 0
   constraints. Live users imply no live-database checks and reversible schema
   changes; an external contract must not be changed.
2. **`docs/furca/spec.md`**: scenarios, prioritized stories, acceptance criteria,
   exclusions. **For a UI product, link the screen reference (3) and divide
   authority: the reference defines what appears; the spec defines behavior.**
   The owner resolves discrepancies through `decisions.md`; avoid two competing
   truths. For a running product, distinguish existing from new behavior and
   include intake scenarios that must keep working in acceptance.
3. **`docs/furca/design/`**: a screen reference, mandatory for every UI product
   **before building**. Owners can judge pictures rather than code; early
   decisions take minutes, late ones require rework. A live comparison found
   63 discrepancies across 17 modules, including differently implemented rather
   than merely unfinished behavior.

   Include:
   - `index.html`, a linked screen map and owner entry point;
   - one file per screen in each key spec scenario;
   - empty, loading, error, and forbidden states, not only happy paths;
   - a component dictionary showing buttons, inputs, tables, cards, and states.

   Use **static HTML opened directly in a browser**: no build, server, or logic.
   Agents can mark up screens; owners can click and inspect; markup is reusable
   during building and acceptance. Use real copy, not Lorem ipsum: wording drives
   many owner decisions.

   If the owner already has designs or brand guidance (intake 0), do not invent
   replacements: link and reconcile them under Late design reference below.
4. **`docs/furca/plan.md`**: stack with linked research rationale, architecture,
   block/dependency graph, contracts, quality checks, risks, and **Security**.

   **Design security here, not only in a later audit.** Keep it short and concrete,
   not a ceremonial STRIDE document:
   - **Trust boundaries**: untrusted input entering trusted code and data leaving
     for payments, email, storage, external services, or LLM providers.
   - **Abuse cases**: valid functions combined into invalid outcomes: duplicate
     discounts, refund after redemption, another user's object by ID, skipped
     steps. One per scenario involving money, rights, or personal data.
   - **Security core**: named modules whose silent failures are expensive:
     authentication, authorization, calculations, money, data treated as fact.
     Mark these `hard` (5), test **before code**; exercise other wiring live.
   - **Security gate**: invoke `admissio` to install AITriage and secret checks
     alongside project acceptance/CI gates. Details:
     `admissio/references/security.md`.
   - **AI layer** (model calls, agents, tools, MCP, RAG): record the deep VIGIL
     milestone audit need (`haruspex`); deterministic scans miss prompt injection
     and excessive agent authority. Audits still follow the owner's separate
     authorization and check-budget policy.
5. **`docs/furca/blocks/<имя>.md`**: purpose, exact signatures/endpoints/formats,
   dependencies, acceptance criteria, status, and **Complexity**:
   `standard` or `hard` with one rationale line. Use `hard` only for domain
   core (calculations, money, access rights, factual data) or security
   (authentication, secrets, personal data); otherwise `standard`, including
   migrations, concurrency, external APIs, architecture. **If uncertain, use hard.**
   Complexity selects Sonnet for standard and Opus for hard; expensive silent
   core/security errors warrant it. Standard work escalates to Opus after two
   acceptance returns.
6. **`tasks.md`**: `Tnnn`, block, dependencies, `todo`, verifiable description.
   Include every missing access and unresolved intake item. A database task
   should require a successful `select 1`, not merely investigating a database.
   **For staged builds, assign every task a stage** (column `этап`), and use the
   same stage on block DoD items. A stage delivers an entire working capability,
   such as calculating a month in-browser, not an API block. A task may not
   depend on a later stage: such a graph has valid references but an impossible
   stage goal. Use — for a single-stage build, disabling this check.

   Two details:
   - A task awaiting an owner answer requires `Qnnn` in `questions.md`, status
     `open`, with that task in blocked IDs. Mark the task `blocked:Qnnn`, never
     `todo`, so the dispatcher does not attempt unanswerable work.
   - Cross-product-block administrative tasks (finish research, obtain access,
     apply owner answers) use block `chores`. The dispatcher handles these
     without a block agent or worktree.
7. **Install quality configs/commands before product code.** Invoke `admissio`
   for mandatory roles and conditional stack checks. Fill Quality checks in
   `docs/furca/plan.md` and install formatting, type-aware lint, type checking,
   tests/coverage floor, dead-code and module-boundary checks, plus CI if present.
   Derive boundaries from the block graph. Declare the machine-readable report
   format/path and configure tests to write it now, not after initial blocks
   were accepted using only exit codes.
   After wiring, run every installed gate once over the files already in the
   repository and require green; a gate never run on real files is not installed.

   Create one executable repository entry point, **`scripts/check`**, choosing
   declared profiles and writing a machine report with profile and composition.
   Default to bounded change/integration checks. Full integration/coverage/mutation
   runs require explicit `--full` and a separate owner request; never every push,
   hook, or schedule. One entry point, distinct scopes; prose in README is not
   executable enforcement. Windows adds `scripts/check.ps1`.

   **Pre-push uses cheap checks or existing evidence for the right revision.**
   No full audits or mutations in hooks. Install `.githooks/pre-push` and
   `.furca/worktree-setup.json`. Before dispatch,
   `python3 <forge_home>/skills/fabrica/worktree-readiness.py <копия>` executes
   locked setup, a real bounded check, and local hooksPath verification.
   Activation is independent of prepare/ignoreScripts; preserve foreign
   hooksPath and remain non-ready until explicit composition. Contract/receipt:
   `<forge_home>/skills/fabrica/references/worktree-readiness.md`.
   Missing tools must **fail**, never silently skip the gate.

   Minimal template: `templates/pre-push-bounded.sh`, checking outgoing diff
   and secrets only, not claiming product tests. Explicitly declare alternative
   cheap profiles/evidence checks. Preserve production and external-send guards.

   **Declare budget and three check levels**: changed path/nearest failure,
   bounded integration, separately requested heavy run. Ordinary CI uses PRs to
   default and pushes to default only, not duplicate feat/* push checks.
   Concurrency cancels superseded checks; every job has a measured timeout.
   Documentation does not trigger database tests; functional content is not
   excluded by extension. Filters must not strand required checks in pending.
   Budget total job minutes, not only wall time:
   dotfiles/docs/checks-policy.md.

   Installing before code costs one config line instead of hundreds of existing
   violations and a disabled rule. Without the entry point and hook before the
   first blocks, the gate vanishes when manual acceptance ends. Shared style
   config must also exist before parallel agents start.
8. **`CHANGELOG.md`**: heading and preparation-package entry.

**Mandatory integrity check before committing:**

```
bash <forge_home>/test/state-format.test.sh <путь к проекту>
```

Expect `PASS`. This catches silent build-breaking references: nonexistent task
dependencies, `blocked:` questions, and decisions. Fix here, not later; a
dispatcher can wait forever on a dangling dependency.

Phase complete → log and commit.

## Step 8 — repository and Issues

After documents, **only with owner confirmation**: the first externally visible action.

0. Failed step 3 `gh auth status` → skip this entire step. Add a task to obtain
   GitHub access and mirror tasks; tell the owner. Creating without authorization is pointless.
1. No GitHub repository: `gh repo create` **private**, after asking owner/name
   (personal account or organization). Immediately `git push -u` the current
   branch so the owner can read documents from a phone.
2. Existing repository: reconcile `remote.origin.url` with the product.
   The remote identifies the product, not necessarily its tracker. Follow
   `<forge_home>/templates/state/tracker-routing.md`; agreed repository, tracker,
   and project_label live in `.furca/tracker.json`.
   PUBLIC → agreed private backlog + `project:<имя>`; PRIVATE → own repository.
   UNKNOWN/unavailable visibility stops tracker operations without fallback.
3. Read existing scoped tasks first:
   `python3 <forge_home>/templates/state/tracker.py <путь к проекту> list`.
   Match exact `Tnnn:` prefixes, not substrings or another backlog project's tasks.
4. Create each missing task with
   `python3 <forge_home>/templates/state/tracker.py <путь к проекту> create --title "Tnnn: <формулировка>" --body-file <файл>`.
   The helper explicitly scopes tracker/label. Title `Tnnn: <формулировка>`;
   body includes block, dependencies, block-file link. Follow
   `<forge_home>/templates/issue-style.md`: no conversational quotes, private
   infrastructure names, or personal data. Skip existing tasks and identify them.
5. Store each `Tnnn` row's **own** issue number in `issue`: use that creation
   response or exact-title lookup through `tracker.py <путь к проекту> list`.
   Never infer previous-plus-one or copy a dependency's number. A live project
   mislinked 45 of 69 rows this way, causing the dispatcher to close other tasks
   (#166). **Automatically verify after writing**:

   ```bash
   python3 <forge_home>/templates/state/check-tracker-issues.py <путь к проекту> --repo <owner/tracker>
   ```

   `--repo` is the actual agreed tracker, including a public project's private
   backlog. Success: exit 0 and `status: verified`. Read-only verification
   requires one uniquely matching own-issue title starting `Tnnn:` and the same
   number in the graph. Wrong/missing/ambiguous links or inaccessible tracker:
   exit 1, `status: unconfirmed`. Do not claim mirrored completion or close
   unconfirmed links. Fix only proven bindings and rerun; never infer from dependencies.
6. Reruns must not create duplicates: this is the step's primary requirement.

Log and commit.

## Step 9 — approval gate

Before handing the package to the owner, verify:

- All step 1/7 files exist and are filled; no empty template sections.
- `bash <forge_home>/test/state-format.test.sh <путь к проекту>` → `PASS`.
- `bash <forge_home>/test/package.test.sh <путь к проекту>` → `PASS`: document
  reconciliation catches must-stories without blocks, blocks outside the plan,
  empty contracts, and unfilled sections. The package can look complete yet be
  unbuildable; manual review by its author previously missed this.
- No git secrets. Run `git -C <проект> log -p | grep -iE 'token|password|secret'`
  and inspect every match: variable names (`HR_API_TOKEN`) are fine, values
  resembling keys are not. Empty output is valid. Also ensure
  `git -C <проект> ls-files` excludes `.env`.
- Research has at least one choice, all settled by the owner or `decisions.md`.
- **The owner selected the product name and it is in `decisions.md`**, or the
  log says naming was skipped because it already existed. Do not present a
  package still carrying a working slug before it spreads into links/repositories.
- **A UI product has an opening, navigable screen reference.** Actually open
  `docs/furca/design/index.html` and follow links. Empty/broken screens mean
  the owner has nothing to review, undermining this gate.

Complete missing items before handoff; an impression of readiness is not verification.

Explain in ordinary owner language: package ready, contents, reading locations,
autonomous decisions (decision-log link), open questions, and the approval needed
before building. This is the hard stop: do not start building because the owner
merely seems pleased.

Approval **in this conversation** → log the existing compatibility marker
`YYYY-MM-DD HH:MM [setup] Владелец утвердил пакет документов, стройка разрешена`
and commit. Approval left only in correspondence is invisible to the next
session, which would ask again.

## Late design reference

A reference can arrive after building began. The problem is partial reconciliation
leaving spec, plan, and graph unchanged: one live project had three competing
truths and two-thirds of open tasks caused by the gap.

Reconcile the whole package before resuming:

1. **Mapping:** every reference module → block → tasks in
   `docs/furca/design/map.md`, not only easy matches.
2. **Name unmapped modules.** Four were invisible to a live build because the
   plan omitted them. Add each as a block/tasks in `plan.md`, or an explicit
   exclusion in `decisions.md`; never silently omit it.
3. **Update the spec**: UI section, reference link, authority split (step 7.2).
   A spec without screens makes acceptance compare against the wrong product.
4. Add visual DoD items to built blocks; compare reference with product and put
   discrepancies into graph tasks, not tracker-only items.
5. Do all this in one pass **before resuming the build**; partial reconciliation
   means building against documents already inconsistent with the reference.

## Session failure

Completed work is in project files and commits. Rerun in the same directory to
resume at the first unfinished phase (step 2). Never restart and make the owner
repeat the intake.
