# Decision cancellation and task constraints

A decision can stop applying while its original record remains useful history.
Cancellation therefore adds a **new decision**, never changes the original row.
The five decision columns and seven task columns remain unchanged. This contract
uses explicit markers, not words such as “cancelled”, “resume” or “superseded”.

## Dispatcher workflow

1. Generate a new decision ID. Append a row with its date, rationale and `who`;
   put `[cancels:D001]` in the decision cell, replacing D001 with the full target
   ID. Multiple targets require one marker each. Numeric Dnnn and D-UUID4 hex
   IDs work in either position. Markdown decision sections remain supported;
   put the marker, date, rationale and author in the new section.
2. Inspect every task row referencing the target, including done and cancelled
   tasks. Remove an obsolete active reference or update the task to the new
   governing decision. Keep genuinely historical occurrences only as
   `[historical:D001:Completed before cancellation; no execution constraint remains]`.
   Replace the occurrence itself: an exception does not cover another active
   occurrence of the same ID elsewhere in the row. Each exception needs a
   specific rationale reviewed against the task; never create exceptions by
   automatic repair. Empty, false and placeholder reasons are refused. Structural
   validation cannot establish the truth of arbitrary natural-language reasons.
3. Run `bash <forge_home>/test/state-format.test.sh <project>`. A stale reference
   fails with the task, cancelled ID and cancelling ID. Fix affected rows before
   dispatch or acceptance. Commit cancellation and task updates together. If the
   affected references cannot be resolved, withhold the whole change; do not
   dispatch from or publish the intermediate state. This is a workflow transaction,
   not a multi-file filesystem transaction or a concurrent-writer lock.

The append-only record gives the cancellation's author and date through the new
record. Cancellation does not remove the original ID from reference history.
Changing a task status alone cannot discharge its active decision reference.
A cancellation target must exist and be distinct, with only one cancelling
record. Cancelling a cancellation is refused: append a new substantive decision
with a new ID to introduce a requirement again. Comments are ignored.

## Compatibility, installation and checks

Uncancelled legacy references and historical prose retain their meaning. Old
prose describing cancellation is **not** automatically interpreted or migrated.
Adoption adds explicit markers after review; no consumer files are rewritten by
installation. No new project language or dictionary registry is introduced:
markers are machine syntax and diagnostics follow the existing checker languages.

`templates/state/check-decision-links.py` is a dependency-free, read-only Python
checker shared by state acceptance and the standalone ID check. New projects
copy it beside `scripts/check-state-ids.sh`; existing consumers adopting the new
shell checker must copy both files. Missing helpers fail rather than silently
skip validation. Run the standalone check with its existing three optional paths:
`bash scripts/check-state-ids.sh [tasks [questions [decisions]]]`.

Claude uses source skills/templates; Codex renders the same source via its
installer, including the helper and acceptance entry point. See
[runtimes](runtimes.md) for installation and verification. Runtime registration
checks do not prove native hook trust; this change does not alter trust settings.
Rollback restores the previous source/runtime snapshot together. Consumers with
new cancellation markers must retain the new checker to keep enforcement; do not
remove historical rows or renumber IDs on rollback.

Focused verification: `python3 test/decision-cancellation.test.py` creates
synthetic project states, checks stale references, updated/removed links and
justified historical exceptions, and asserts that original decision bytes remain
intact. Both ID formats are used in target and cancelling positions. Invalid
reasons, exceptions next to active links, nonexistent/self/malformed cancellation
and legacy prose are checked through acceptance and standalone CI entry points.
`FURCA_TEST_ROOT` can select an installed runtime for the same changed-flow test.
