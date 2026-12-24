---
name: missio
description: Deploys an approved FURCA project MVP to the target platform recorded in the intake — verifies access with actual smoke checks, works with the owner to obtain missing access, deploys, checks the product on the target itself, and records the outcome in the progress log and CHANGELOG. Deployment requires the owner's explicit approval in this same conversation; never autonomously, on a schedule, or just because tests are green. Invocation aliases (RU) "раскатай", "задеплой", "выложи на сервер", "раскатка на целевую площадку", "forge deploy". Invocation aliases (EN) "deploy it", "deploy to the target platform", "roll it out", "forge deploy".
---

# missio

Moves an MVP already approved by the owner from the test platform to the
**target platform** recorded in the project intake. Checks access, works with
the owner to obtain any missing access, deploys, probes the result on the target
itself, and records exactly what was deployed and what was checked.

This is the system's least reversible command: other people see its result,
and the target may contain real data. It therefore has a hard stop that requires
the owner's explicit approval in this same conversation.

## Boundaries

- **Do not build or modify the product here.** Do not change a single line of
  product code: changes needed after deployment or a smoke check belong to the
  build workflow, a separate command. Deploy only what is already built and committed.
- **The system does not choose the target.** Read it from intake section E
  (`docs/furca/intake.md`, subsection `E2. Целевая площадка`) or obtain it from
  the owner in step 3. Do not invent a target on the owner's behalf: it is their
  server, domain, and money.
- **Deploy only after explicit approval in this same conversation.** Approval
  from a previous session, correspondence, or an assumption that the owner did
  not object is insufficient. Autonomous deployment does not exist.
- **No irreversible action without the owner:** deleting data, creating paid
  resources, changing DNS, publishing externally, or changing a running production
  system. Discuss each such action beforehand, rather than explaining it afterward.
- **Secrets must never enter git, the progress log, or chat.** The intake stores
  variable names only; values belong in the project's `.env` or a secret manager,
  and must never appear in command output shown to the owner.
- **Do not load demo data onto a target that contains real product data.**
  Demo mode belongs to the test platform.

## Step 0 — settings

1. Read `~/.claude/furca/profile.md` → `forge_home`, then
   `<forge_home>/config.defaults.md`; profile values override defaults.
   Read `language` for owner communication and project output, including the log
   (any profile language, English fallback), `test_platform` to distinguish the
   test platform from the target and avoid deploying onto the test instance itself,
   and `telegram` to determine whether to send the report.
2. No profile → stop and tell the owner to run `install.sh` from the system
   repository. Without `forge_home`, the notification protocol and state-file
   integrity checker cannot be located; do not guess their paths.
3. `telegram: on` → **probe the channel by running a command**, rather than
   relying on settings being present in the session:

   ```bash
   set -a; . ~/.claude/furca/channel.env; set +a
   curl -s --max-time 8 "$CHANNEL_URL/healthz"
   ```

   If the result is not `status: ok`, tell the owner **in the terminal**, in one
   explicit line, that the deployment report will only be recorded in chat and files.
   Explain `503` with `polling down` separately: the channel is alive and sending
   works, but a second bot listener has taken over receiving replies. The owner
   can receive the report and reply, yet the reply will not arrive. Sending rules:
   `<forge_home>/templates/telegram-protocol.md`.

## Step 1 — confirm this is a FURCA project ready for deployment

1. Verify that `docs/furca/` and `tasks.md` exist. If they do not, explain that
   this is not a FURCA project and stop without creating anything.
2. Read `docs/furca/intake.md`, `docs/furca/spec.md`, `docs/furca/plan.md`,
   `tasks.md`, `progress.md`, `docs/furca/questions.md`,
   `docs/furca/decisions.md`, `CHANGELOG.md`.
3. **No intake** (`docs/furca/intake.md` is missing) → stop: it is the source
   of the target platform. If the owner can name the target now, first record it
   in the intake using section E's format (step 3), and only then deploy: the
   next session must find the target in a file, rather than in correspondence
   it will not have.
4. **Verify that there is something to deploy.** Inspect `tasks.md`:
   - all tasks are `done` → continue;
   - any `todo` / `in_progress` / `failed` / `blocked:Qnnn` → list them for the
     owner (id, block, status) and **stop by default**. Deploying an unfinished
     product is the worst outcome because it looks complete to outsiders.
     The owner may explicitly require deployment as is; record that decision
     in `decisions.md` with `кто: owner`, disclose the unfinished work in the
     report and `CHANGELOG.md`, and continue.
5. **Verify that the product has worked at least once.** `progress.md` must
   contain the marker `Продукт запущен и проверен на тестовой площадке` — the
   build workflow writes this exact text at its final step. If absent, say so
   directly rather than guessing. A product never checked on the test platform
   may be deployed only at the owner's explicit request; record that request
   in `decisions.md` with `кто: owner` as well.
6. Log the state on arrival at deployment: what is ready and what is not.
   Deployment starts with an honest record of the state, rather than with a
   deployment command.

**Log role.** Every entry made by this command uses role `deploy` and the format
`YYYY-MM-DD HH:MM [deploy] event`. The role belongs to the canonical list
(`<forge_home>/templates/state/progress.md`); do not invent roles. The build
summary reads the log, and an unknown role becomes noise in that summary.

## Step 2 — deployment target: verify access against the intake

Intake section E is the source of truth for the target and access. Each subsection
has fields for availability, resource details, variable name, value location,
smoke command, and result (existing input labels: `есть?`, `что именно`,
`имя переменной`, `где значение`, `смоук-команда`, `результат`).

1. Examine **E2, the target platform**:
   - `есть? = да` and result `✅` → access is claimed, but **recheck it right
     now** by running the intake's smoke command. The intake may be weeks old;
     tokens can expire and hosts can move. A failed smoke check means access
     is missing; proceed to step 3.
   - `есть? = нет` / `не знаю` / empty / result `❌` or `не проверялось` → access
     is missing; step 3. **Not checked does not mean available.**
   - **The target is the test platform** (`test_platform` in settings and E2
     refer to the same host): normal for personal projects, but do not deploy
     over the working test instance and erase what was used for verification.
     Tell the owner the platforms coincide and ask how production differs from
     the test instance: a separate address or domain, database, or directory.
     If the answer is that nothing differs, ask explicitly whether any deployment
     is needed at all. Record the answer in the intake and `decisions.md`:
     every subsequent deployment will need it.
2. Examine the remaining subsections and select resources **required for the
   product to work on the target**: `E3` database, `E4` domain, `E5` third-party APIs,
   `E6` payments, `E7` analytics, `E1` GitHub (if deployment uses the repository),
   `E8` existing data (if the product reads it). Skip resources marked as
   unnecessary for the product in the intake; that is intentional.
3. **Actually run** the intake's smoke command for each selected resource and
   record the result. Read values from the project's `.env` using the variable
   names in the intake; owner-facing output contains only the variable name
   and result (`✅`/`❌`), never the value.
4. Before any deployment, show the owner one table: resource · intake claim ·
   current smoke result. These resources will support the product; the owner
   must see this before deployment rather than discovering it afterward.
5. All smoke checks pass → step 4. Any check fails or cannot be performed →
   step 3 for each affected resource. Do not deploy without a required database
   on the promise of configuring it later: a deployed but broken product is
   worse than an absent one.

## Step 3 — obtain missing access with the owner

This is a **small repeat of section E for missing resources only**, rather than
a new intake. Do not ask again about resources already filled in and verified.

For each missing resource, in order:

1. Ask for section E's fields: the specific host, database, or domain, variable
   name, value location, and availability check. Include a recommendation with
   each question so that an instruction to decide autonomously can be acted on.
2. **Put secret values directly in the project's `.env`**; record only variable
   names in the intake. Before the first write, verify that `.env` is in
   `.gitignore` and absent from `git ls-files`. If tracked, stop and tell the
   owner: a secret in history must be revoked, not removed in a later commit.
3. **Actually run the smoke check** and record `✅` or `❌` in the intake. Never
   record `✅` without running the command: a false access claim will surface
   during deployment, after it has started. If no check exists, record
   `не проверялось`; that resource is still missing, not obtained.
4. Update **the same row** in subsection E rather than appending a new one:
   two rows about one resource with conflicting results destroy the source of truth.
5. A `❌` remains, or the owner cannot provide access now → **do not deploy**.
   State exactly what is missing; create a verifiable `tasks.md` task to obtain
   access to the resource and get a successful response from <команда>, status
   `todo`. If waiting for the owner, create question `Qnnn` in `questions.md`
   with status `open`. Leave the product on the test platform. This is an honest
   outcome, not a failure; describe it that way.
6. If the owner delegates the choice of target, there is only one accepted
   default: **stay on the test platform and postpone deployment**. Record the
   decision in `decisions.md` with `кто: auto` and create a task in `tasks.md`.
   Delegation does not authorize choosing hosting, buying a domain, or creating
   a paid resource on the owner's behalf.
7. Every intake change requires a log entry and a commit **immediately**.
   Uncommitted access information is not considered collected; the next session
   would otherwise ask for it again.

## Step 4 — deployment plan (before approval)

Prepare a short plan and show it to the owner in full. It must include:

- **What will be deployed** — branch and commit; only committed and pushed work.
  A dirty working tree (`git status` is not empty) means stop until committed:
  code absent from the repository cannot later be reproduced or rolled back.
- **Where** — the E2 target and its external address.
- **How** — the method from `docs/furca/plan.md`: containers, hosting CLI, or host
  login. Do not invent a method. If the project plan lacks one, ask the owner
  and **record the answer in `plan.md`** so the next deployment does not repeat
  the same question.
- **Required environment variables on the target** — names from section E and
  the source of each value.
- **What happens to the existing service.** If the product already runs there,
  list the intake's scenarios that must keep working; these become mandatory
  smoke checks in step 7.
- **Data** — if real data exists on the target: back it up before deployment,
  apply schema changes only in reversible steps, and do not load demo seeds.
- **Rollback** — concrete steps. A deployment without a way to restore the
  previous state is a hope, not a plan.

## Step 5 — owner approval

Hard stop. Continue only after **explicit approval** to deploy to <площадка>
in this same conversation.

- Tentative interest, a suggestion to take a look, silence, or a reaction is
  not approval. No answer → do not deploy; say that you are waiting for an answer.
- **A log entry from a previous session does not count here**, unlike the
  pre-build gate. Both product and target can change between sessions, so
  request approval afresh each time.
- Once the owner approves, log
  `YYYY-MM-DD HH:MM [deploy] Owner approved deployment to target platform <имя>`
  and commit **before** the first deployment command. If deployment fails
  midway, the log must show that it began with permission and where it
  stopped.
- Never deploy on a schedule, merely because tests are green, by analogy with
  an earlier deployment, or based on approval from anyone other than the owner.

## Step 6 — deploy

1. Deploy **strictly using the method in `plan.md`**, step by step.
2. Set environment variables using names from section E and values from `.env`
   or a secret manager. No value may enter chat, the log, or a commit.
3. **Log as you go, rather than afterward.** If deployment fails midway, its
   state must be recoverable from the file: what was applied and what was not.
4. **A command fails → stop at the first error.** Do not retry blindly or carry
   on with the remaining steps: a half-deployed product is worse than no deployment.
   Investigate the cause. If it cannot be resolved, roll back using step 4's plan,
   log the cause, send the owner an alert under
   `<forge_home>/templates/telegram-protocol.md`, and stop. Never silently leave
   the target in an intermediate state.

## Step 7 — smoke checks on the target

Check **on the target platform**, externally, by actually exercising it. Results
from the test platform, assumptions based on code, or green tests do not establish
this: they prove something else.

1. Walk through the main `spec.md` scenario as a user: call the endpoint,
   open the page at its external address, or send the bot a command.
2. Check from outside, **using the external address or domain**, not only from
   the target itself: a successful response inside the host does not establish
   availability to users.
3. Check `spec.md`'s acceptance criteria and, if the product already ran there,
   the intake's scenarios that must keep working.
4. **Smoke checks pass** → step 8.
5. **Smoke checks fail** → deployment failed; describe it as such, rather than
   presenting it as deployed with a minor caveat. Roll back using step 4's plan,
   log exactly what differed, alert the owner, and create `tasks.md` tasks for
   the findings. Leave a broken version on the target **only** at the owner's
   explicit request, recorded in `decisions.md` (`кто: owner`).

**Smoke checks must remain repeatable.** Do not just inspect and close the page:
store a single command in the repository (`scripts/smoke` or a target alongside
the unified check command) so it can be run tomorrow when something breaks.
An audit of 16 owner repositories found **none** with a repeatable post-deploy
smoke check. DORA findings associate resilience with recovery speed, rather than
the absence of failures: can you determine what broke within a minute?
Basis: `docs/research/2026-08-28-testing-industry.md`.

**Record the rollback method too**, in the same run rather than when it is needed:
the command to restore the previous version, how to handle the data schema, and
how long it takes. A rollback invented during an incident is not a rollback plan.

## Step 8 — record the outcome

1. **`progress.md`** — a `[deploy]` entry: what was deployed (commit), where,
   and **exactly what was checked**, by command or scenario. A claim of successful
   deployment without the check is useless for reconstructing what happened.
2. **`CHANGELOG.md`** — deployment entry: date, version, target, and known
   discrepancies. No secret values.
3. **`docs/furca/intake.md`** — verify that section E records the smoke results
   from steps 2–3 and that they match the actual state.
4. **`decisions.md`** — decisions made along the way: the chosen deployment
   method, a resource declined, or deployment of unfinished work at the owner's
   request.
5. **`tasks.md`** — close tasks to establish access before deployment and to
   deploy to the target (`done`), along with their corresponding GitHub Issues
   if present.
6. **Integrity check:**
   `bash <forge_home>/test/state-format.test.sh <путь к проекту>` → expect
   `PASS`. Fix failures here: a dangling state-file reference can make the next
   session wait for a task that does not exist.
7. **Commit**, and `git push` if the project has a GitHub repository: deployment
   state must be visible to the owner from a phone, not only on this machine.
8. **Owner notification** under
   `<forge_home>/templates/telegram-protocol.md`: success uses the readiness
   template (external link, checks performed, known discrepancies); a stop or
   failure uses the alert template (what happened, what you are doing, what the
   owner needs to provide). With `telegram: off`, do not send the notification,
   but tell the owner the same information in chat. Never end deployment silently.

## If something goes wrong

- **The session fails midway through deployment.** Restart this command by
  establishing **the target's actual state**, rather than repeating the steps:
  what is running now and which version? Only then decide whether to finish,
  roll back, or start over. A new deployment requires fresh owner approval
  (step 5).
- **The target is unavailable.** Do not choose another one or deploy to the
  test platform instead: the owner chooses the target. State exactly what is
  unavailable and which command established that; leave the product on the
  test platform and create a task.
- **Never present a partial result as a success.** If the owner learns the
  truth from other people who opened the link, this command has made its most
  costly possible mistake.
