# Claude Code and Codex integrations

FURCA uses one build process and one set of project documents with separate runtime integrations. The default Claude installation remains supported. Codex does not borrow Claude's models, settings, usage history or credentials.

| Entry point | Purpose | Implementation |
|---|---|---|
| `bash install.sh` / `--runtime claude` | Existing Claude installation | Existing Markdown roles, skills and native Claude hooks |
| `bash install.sh --runtime codex` | Codex installation | `adapters/codex/install.py` |
| `python3 adapters/codex/install.py --check` | Verify generated artifacts and hook registrations | Source/policy hashes and exact generated output |
| `python3 adapters/codex/continuity.py --start . "$CODEX_THREAD_ID"` | Enable continuity for this checkout and session | Codex-local marker; shared continuity policy |
| `python3 adapters/codex/continuity.py --stop . "$CODEX_THREAD_ID"` | Stop this checkout's continuity | Codex-local marker only |
| `python3 adapters/codex/continuity.py --off` | Remove this integration's hooks and markers | Other Codex hooks and all Claude settings preserved |

Continuity start and stop compare the caller with the owned marker under a
per-project CLI lock. A different, missing or conflicting caller cannot change
an owned marker; the diagnostic names its owner. Stop without a marker is a safe
no-op. Use the same explicit session ID for both commands, or the runtime’s
`CODEX_THREAD_ID` (Codex) / `CLAUDE_CODE_SESSION_ID` (Claude). These environment
sources are independent. Existing ownerless markers retain their schema and
progress-based Stop ownership behavior; this is not cross-runtime coordination,
stale-owner recovery, or serialization of Stop-hook decisions.

## Installation and normal use

Run the installer for the selected runtime. With Codex, restart/reload the client, review its hooks through `/hooks`, and verify that a named native role can actually launch. Use the normal FURCA entry skills. A missing role or unsupported nested-worker operation is a reported limitation, not permission to substitute an unnamed worker silently. Worker batches respect the client's available slots.

Codex artifacts live under `$CODEX_HOME` (default `~/.codex`). Its profile is `furca/profile.md`, model policy is `furca/models.json`, native agents are `agents/*.toml`, generated skills are `skills/*/SKILL.md`, and the translated system view is `furca/runtime/`. The installer preserves profiles, policies and unrelated hooks. It refuses to overwrite foreign generated-target files or installation symlinks. Do not delete the source checkout while this integration points to it.

The source workflow and role instructions remain in `skills/`, `templates/` and `agents/`. `adapters/codex/render.py` translates runtime syntax and supplies a Codex contract. Generated artifacts are not edited by hand: edit the source or Codex policy and reinstall. `--check` fails after source, policy or artifact drift. Claude's existing files are not regenerated or moved by the Codex installer.

Codex updates replace each existing FURCA hook group at its current position;
missing groups are appended on first installation. Foreign groups, their order
and contents, and independent settings are preserved. Duplicate managed groups,
groups mixing managed and foreign hooks, or managed hooks under an unexpected
event cause installation to fail before any files are written. Resolve ownership
in the canonical hook configuration before retrying; do not delete unrelated
hooks or edit generated runtime files to bypass the refusal.
The Claude installer leaves settings and its backup byte-for-byte unchanged
when the existing registrations already match, including owner formatting.

Set common preferences such as language and stand location in the Codex profile. Configure them according to the machine's existing rules before starting a build; installation does not grant permission to start local containers. Channel credentials, when needed, belong in the Codex-local `furca/channel.env` or the existing environment. The adapter does not copy credentials from Claude and never starts a second Telegram listener.

## Canonical language and compatibility

Owned commands, templates, and repository entry-point documents have one English
canon. Owner communication and generated project documents use arbitrary profile
`language`, with English fallback; this does not restrict the supported languages
to the invocation aliases. RU/EN aliases, legacy intake labels, protocol markers,
state IDs, and placeholders remain input/compatibility data. Do not translate a
machine-recognized marker independently of its consumers or rewrite existing
project history. Intake examples are synthetic English instances of the same
section/resource contract, including distinct greenfield/brownfield branches.

After command wording changes, regenerate through the normal installer from the
permanent source checkout. Check the affected render, source/manifest hashes,
and preservation of profiles, model policy, settings, hook order, and native
configuration. Do not patch generated copies or infer live hook trust from files.
`python3 test/english-canon.test.py` checks the translated renderer boundaries
and intake examples offline, without model calls, target access, or deployments.

The runtime also includes executable `test/state-format.test.sh`, used by missio with an explicit project path. Its source and installed contents are included in `--check`; missing or changed helpers fail the check. Decision references accept legacy numeric IDs and new `D-` + UUID4 hex IDs in both table rows and Markdown decision sections, while duplicate IDs across the two formats remain invalid. The runtime templates include `new-decision-id.py`; existing state is not renumbered. Task and question table rows must match their header column count; escaped pipes and pipes inside inline code do not split columns. Stage comparisons use the same pipe handling for both the task and its dependencies.

The runtime templates include `check-decision-links.py`, shared by standalone state CI
and acceptance. Explicit cancellation markers and per-occurrence historical exceptions
follow the [decision cancellation contract](decision-cancellation.md); both runtimes
use the same source workflow and checker.

The runtime templates also include the opt-in read-only [tracker identity gate](tracker-issues.md), `check-tracker-issues.py`. Ordo requires it after mirroring, and fabrica before changing tracker issues through graph links. Offline state validation does not contact GitHub.

For public API or shared text-target/anchor changes, both runtimes use the same versioned
[direct-consumer manifest and focused receipt check](../skills/fabrica/references/direct-consumers.md).
`check-requirement-coverage.py --consumers <project-relative manifest>` reconciles
discovered production/test users, including non-importing text-patching mutation
checks, before requirement coverage and stand acceptance. It never runs
commands from metadata. The default requirement checker remains compatible.

## Models and role instructions

Codex model assignments live in its own JSON policy. The initial policy uses GPT-6.1 Sol for the dispatcher recommendation and ordinary worker roles, GPT-6 Luna for the read-only runner, and GPT-6 Astra for hard blocks. These are explicit starting assignments, not measured equivalence to Anthropic models. Model availability and quality must be checked on the account and task.

The five canonical roles render as native TOML definitions. `artifex-hard` is an additional native configuration of the same block-agent contract, used for core/security blocks and after two acceptance returns. A native definition can supersede a launch-time model override; using a separate role avoids silently missing escalation. Nonempty `agent_models` in the Codex profile is rejected: change its `models.json` and reinstall instead.

Historical Claude model names and cost measurements in source explanations are historical evidence, not OpenAI pricing or runtime instructions. The Codex runtime contract states that distinction explicitly. Exact current model observation is not inferred from a configured model name.

## Enforcement and limitations

`adapters/codex/hook.py` normalizes native Bash, worker launch, image read and `apply_patch` events into the shared guard policies. A patch is inspected without executing it: added/removed declarations become state-id checks. `artifex-hard` receives the same block-launch checks as `artifex`. Tool-policy translation errors refuse the call; continuity errors release the turn rather than trapping the user.

Codex Stop invokes the existing bounded continuity decision. Context size and compaction threshold are reported as unavailable; Claude transcripts and usage snapshots are never used as a substitute. Registration checks do not establish hook trust or interception in a live client. Test the actual paths used by that client, including shell calls through its orchestration layer.

Project task state and acceptance evidence stay in the existing project files. Runtime-local session/worker handles and continuity markers stay separate. To hand off, stop the old dispatcher and workers, preserve their output, then let the new runtime re-read state and enable its own continuity. A completed/interrupted Codex worker is continued by launching a fresh named role from those files, not by reviving its old handle through followup/send_input. Chat transcripts and worker handles are not portable. Simultaneous dispatchers on the same state are not supported; the existing ownership/concurrent-build backlog remains relevant (#124, #140, #160).

Lifecycle observations record native role ids and active model fields under Codex's local `furca/` directory. The Stop adapter releases the parent while recorded workers are running. A missing terminal event older than thirty minutes reports unknown liveness and releases rather than silently starting duplicate work. This applies only to an active build. Image-role exceptions use runtime-supplied role/unique child identity; the parent session id is never treated as proof of the caller's role.

## Validation

`python3 test/codex-install-order.test.py` checks fresh installation, updates
between foreign groups, repeat-update idempotence, and refusal without writes
for ambiguous managed ownership, plus unchanged Claude settings on a repeat
installation, using isolated fake homes only.

`bash test/codex.test.sh` exercises installation/profile isolation, preservation of unrelated hooks, stale artifact refusal, native role/effort selection, hard-block configuration, prohibited and permitted tool calls, patch inspection, image-role handling and stopping the adapter. Existing Claude tests remain part of regression validation. These tests use isolated homes and synthetic events; they do not by themselves prove live client hook support or a completed production build.

Codex CLI 0.165.0 and Claude Code 2.1.312 were present during development. Use native custom-agent support and lifecycle hooks as documented in [Codex agents](https://learn.chatgpt.com/docs/agent-configuration/subagents) and [Codex hooks](https://learn.chatgpt.com/docs/hooks); validate other clients/versions before declaring support.

The shared `skills/fabrica/worktree-readiness.py` is installed with its reference and block brief in both runtimes. It executes the explicit project locked setup and bounded check, writes a per-worktree receipt, and verifies local project hooks independently of prepare. See [worktree readiness](worktree-readiness.md).

Both runtimes share the [remote-host brief contract](remote-host-brief.md): short
relative control socket in a private block scratch, shell-quoted open/close
context, explicit IPv4 loopback bind/destination and adapter-gated secret transfer.
`python3 test/remote-host-brief.test.py` checks the documented shell argv offline
for both source and Codex render; it does not open a live SSH connection.
