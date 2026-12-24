---
name: cursus
description: Shows the current repository's autonomous FURCA build status — task counts by status, active blocks, open owner questions, autonomous decisions, and recent build-log events. Invocation aliases (RU) "статус стройки", "что происходит с проектом", "как дела со стройкой", "покажи статус форджа". Invocation aliases (EN) "forge status", "project status", "build status", "what's happening with the project". Read-only; reads state files, changes nothing, makes no commits, and does not start a build.
---

# cursus

Summarize the current autonomous FURCA build: tasks by status, active blocks,
questions awaiting the owner, autonomous decisions, and the logical next step.
The source of truth is the project's Markdown state files (state-first).
Read and interpret them rather than guessing from the codebase.

## Read-only boundary

This skill is **read-only**. It writes or edits no project file, does not
`git commit`/`git push`, launch block agents, or resume the build. Read state
with file/directory tools and show a chat summary. Do not fix or finish anything
encountered along the way; that belongs to another command.

## Step 1 — is this a FURCA project?

Inspect the working directory for `docs/furca/`.
If absent, show exactly one message in the configured owner language:

```
This is not a FURCA project: the current directory has no docs/furca/.
```

Then stop. Do not read `tasks.md`, `progress.md`, or anything else;
without `docs/furca/` there is nothing further to parse.

## Step 2 — optional configuration, never blocking

This only enriches the summary. If anything is missing, skip that information
and continue to step 3.

1. Check `~/.claude/furca/profile.md`.
   - Present: read YAML frontmatter and `forge_home`.
   - Missing: say once that the FURCA profile was not found and system defaults
     are being used. Locate defaults from the skill directory instead:
     `<forge_home>/skills/cursus/` is two levels below `config.defaults.md`
     (**the directory**, not the SKILL.md file). The launch context usually
     supplies the base directory, for example `.../skills/cursus`, hence
     `.../config.defaults.md`. If still unresolved, continue without optional settings.
2. If the defaults path is known and exists, read its YAML frontmatter:
   `converge_limit`, `telegram`, and `language`.
3. Profile values override defaults. Owner output uses arbitrary `language`
   with English fallback.

The optional `converge_limit` and `telegram` values enrich step 8; unknown is fine.

## Step 3 — read project state files

After confirming `docs/furca/` in step 1, read all four:

- `tasks.md` at project root.
- `progress.md` at project root.
- `docs/furca/questions.md`.
- `docs/furca/decisions.md`.

If a file is missing, do not invent contents. In the final summary replace its
section with one missing-file line (`<имя>`) and continue normally elsewhere:

- Missing `tasks.md`: one shared missing-file line replaces Tasks and Active
  blocks (steps 4–5), not one per section. Next step is fixed by step 9.
- Missing `progress.md`: replace Recent events; omit convergence-attempt count.
- Missing `questions.md`: replace Open owner questions; step 9's open-question
  rule does not trigger because no question data was found.
- Missing `decisions.md`: replace Decisions made without you.

When parsing tables, ignore separator rows `|---|---|...|` and commented examples
inside `<!-- ... -->`. Those are instructions, not records; they begin with
`<!--`, not `|`.

Only count `| Tnnn | ... |` tasks, `| Qnnn | ... |` questions, and
`| D-<32 hex> | ... |` or legacy `| Dnnn | ... |` decisions.

## Step 4 — tasks by status

If tasks are missing, do not silently drop the section; use step 3's shared line.
Otherwise count every contract status: `todo`, `in_progress`, `done`, `failed`,
`cancelled`, `blocked:Qnnn`, plus the total. Group all `blocked:Qnnn` under
blocked for counting; question IDs matter in the questions section.

**`cancelled` means removed by decision**, not failed: do not present it as a
failure requiring owner investigation. Do not count it as done either; the work
was not performed and the behavior need not exist in the product.

## Step 5 — active blocks

For missing tasks use step 3's line, not silent omission.
A block (task block column) is active if **at least one** task is
`in_progress`, `blocked:Qnnn`, or `failed`: work is happening or needs attention.
`cancelled` does not activate a block. Blocks containing only `todo` (not started)
or `done` (finished) are not active.

List each active block's activating tasks by id and status, so the owner sees
what is happening, not merely that something is happening.

## Step 6 — open owner questions, in full

For a missing questions file use step 3's line.
Select all `open` rows; show id, **full question text** without shortening or
paraphrase, and the blocked task IDs, or — if none are specified.
If the table is empty or contains only `answered`/`auto`, say there are no open questions.

## Step 7 — decisions made without you

For a missing decisions file use step 3's line.
After time away, the owner first needs to know what the system decided autonomously.
Select rows whose actor column is `auto`, not `owner`: owner decisions are not news.
Show the **last 3** in file order; state files are appended, so these are newest.
For each, show id, decision, and rationale. Contract wording is already concise:
neither shorten it nor expand it to three times its length.
If no auto rows exist, say no autonomous decisions were made.

## Step 8 — recent log events

For a missing log use step 3's line.
Skip headings and HTML comments; show the last **5** data lines, or all if fewer.
Show entire lines unchanged: `YYYY-MM-DD HH:MM [роль] событие` is already human
text; do not further parse or shorten it.

Separately count `[converge]` entries across **all of `progress.md`**, not only
the five displayed lines. Older attempts may have fallen outside that window.
If count is positive, show the count and, when step 2 found `converge_limit`,
its denominator (for example 1 of 3). Without a known limit show only the count.
For zero attempts, omit the line.

## Step 9 — next step

If tasks are missing, always say build state was not found and planning may not
have completed. Do not evaluate other next-step rules.

Otherwise use the **first** matching rule 1–3 (missing questions makes rule 1 false):

1. **An open question exists**: await the owner's answer, naming its id.
   If independent `in_progress` tasks exist, say they continue in parallel:
   a question blocks only dependent tasks, not the whole build.
2. **Otherwise a task is `failed`**: investigate its cause before the block can
   proceed; name the task and block.
3. **Otherwise a task is `in_progress`**: it continues; name task and block,
   and say no explicit owner decision is needed now.

**Always evaluate rule 4**, even if 1–3 matched. Find `todo` tasks whose **every**
dependency ID is `done` (or dependency column is empty/—). Those are ready now.
Any dependency in another status, including `todo`, `in_progress`, or especially
`failed`, means not ready.

- If 1–3 did not match, a ready task becomes the main next-step sentence:
  ready to start: <id> (<блок>).
- If 1–3 matched and an independent ready task exists, add a separate sentence:
  independently, task <id> (<блок>) is ready because its dependencies are complete.

For several ready tasks, name the **first in `tasks.md` row order**, then give
only the remaining count, not the entire list. The same state must produce the
same summary rather than an arbitrary selection.

Rule 5 fallback: if 1–4 do not match (no open questions, failures, in-progress
tasks, or ready todo work), say everything is complete only if all tasks are
`done`; otherwise say no work is currently ready (remaining todo dependencies
may still be incomplete).

## Step 9a — is the build actually running?

The graph describes remaining work, not whether anyone is doing it now.
Distinguishing an active build from one awaiting the owner's message matters
more than a table.

```bash
python3 <forge_home>/hooks/keep-building.py --status .
```

- Output `непрерывный режим выключен`: work will not continue by itself after
  the current turn. Say so explicitly in one line, with remaining available work.
  Open tasks alone do not establish that the build is running.
- Marker JSON: mode is enabled. Useful fields are `released_reason` (the guard
  released work after several turns without progress) and `last_hold_at`
  (last return to work).
- Missing or failed command: say so in one line; do not guess. The rest of the
  summary remains valid without this observation.

`--status` is read-only. Enabling/disabling mode belongs to the build, not this summary.

## Step 9c — unprocessed owner answers

Only the build consumes channel answers. While stopped, answers can remain queued
indefinitely without notice: delivery is visible to the owner, but the system
never applies them. Measured examples sat four or five days; the owner believed
one was already acted upon. A requested summary is the cheapest time to expose this.

```bash
curl -s "$CHANNEL_URL/healthz"
```

- Positive `pending_answers`: show count and oldest age (`oldest_pending_sec`).
  If the build is stopped (9a), say the answer awaits the command that consumes it.
- **Display, never acknowledge.** `ack` without applying an answer silently
  consumes it; the recipient cannot distinguish no answer from already consumed.
  This report is read-only; only the build applies answers.
- No response or unset `CHANNEL_URL`: say the check was not performed.
  Inspect `last_poll_ok_at` separately: it is stored in the database and records
  the last working poll even when the channel is currently silent.

## Step 9b — has the graph fallen behind the tracker?

Tracker findings, tasks taken directly, and issue-linked commits can bypass the
graph. The failure looks like success: a nearly-complete summary while the
dispatcher has nothing useful to assign.

Use `.furca/tracker.json` under the single contract
`<forge_home>/templates/state/tracker-routing.md`: PUBLIC → private backlog
and project label; PRIVATE → the product repository. Compare `open_issues` from:

```bash
python3 <forge_home>/templates/state/tracker.py <путь к проекту> summary
```

with graph tasks not `done`. The helper reads every page and scopes by project
label, excluding neighboring backlog projects. UNKNOWN/unavailable visibility
or configuration means unconfirmed; never substitute the remote or count the
entire shared backlog.

- Comparable counts: no extra summary line.
- **Tracker open count is several times larger**: say the graph has fallen
  behind and starting a build is pointless; it may select obsolete work and stall.
  A measured case had 171 done graph tasks and 74 tracker-open issues, stalled
  for a month and a half until the owner asked.
- No tracker, missing `gh`, or unresolved repository: one line saying the
  comparison was not performed; no guessing.

The task `issue` column makes reconciliation precise: it distinguishes represented
tracker issues from those absent from the graph.

## Step 9d — abandoned block worktrees

Accepted block worktrees should be cleaned up. Interrupted sessions leave
unmerged work while tasks still say in_progress, indistinguishable from active
work. On 03.09.2026, five abandoned copies were found; two held code that had not
reached main for two and a half weeks. The owner found them manually because
summaries did not mention worktrees.

```bash
git worktree list
```

For each project worktree (name `<репозиторий>-<блок>`), inspect:

```bash
git -C <копия> log --oneline <основная ветка>..HEAD | wc -l   # unmerged commits
git -C <копия> status --short | wc -l                          # dirty files
```

- Worktree exists but block is accepted (tasks done): say cleanup remains;
  mention any unmerged commits, which hold work that never arrived elsewhere.
- Worktree exists and block is active: no extra line.
- Unmerged commits, tasks in_progress, **and the build stopped** (9a): the most
  costly case, completed work lost from view. Name worktree, branch, and count.

Also identify processes surviving their worktree: deleting a directory does not
stop its development server (one still held a port an hour after acceptance on 11.09.2026).

```bash
lsof -a -d cwd -Fpn 2>/dev/null \
  | awk '/^p/{pid=substr($0,2)} /^n/{print pid"\t"substr($0,2)}' \
  | grep -F "<имя репозитория>-" \
  | while IFS=$'\t' read -r pid path; do [ -d "$path" ] || echo "orphan: $pid $path"; done
```

`lsof` still reports deleted working-directory paths; this identifies orphans.
Report pid and port, but **stop nothing**: the build or owner owns cleanup.
Missing `git`/`lsof`: say the check was not performed.

## Step 10 — present the summary

Use configured arbitrary `language`, English fallback, in one readable summary.
Avoid internal skill, executor-role, and command names. Keep roles in original
log lines unchanged: they are file excerpts. Keep status literals `done`,
`in_progress`, `todo`, `failed`, `blocked` unchanged for visual comparison.
The following gives section order/content, not wording to copy verbatim;
missing-file lines may replace any section as specified in step 3:

```
Build status: <имя каталога проекта>

[profile-not-found line only when applicable — step 2]

Tasks (total N): done — X, in_progress — X, blocked — X, todo — X, failed — X, cancelled — X

Active blocks:
- <блок> — <какие задачи держат его активным>
(or no active blocks: all current work is completed or not yet started)

Open owner questions:
- <Qnnn>: <вопрос полным текстом> (blocks: <id задач или «—»>)
(or no open questions)

Decisions made without you:
- <decision-id>: <решение> — <почему>
(or no autonomous decisions)

Recent log events:
<до 5 строк progress.md как есть>
[convergence-attempt count when applicable — step 8]

Next step: <фраза по правилам шага 9>
```

Do not add sections or offer to perform the next step. Decisions and actions
belong to the owner or `/fabrica`; this is a read-only report.
