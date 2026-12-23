# Decision IDs across independent branches

Backlog: GarroV/backlog#2462 (Item107). Previously instructions selected the
next free Dnnn in the current file; the write guard only saw the current checkout.
Scanning remote refs cannot reserve a number for simultaneous or offline writers.

New decisions use `D-` followed by UUID4 hex (32 lowercase characters), generated
by Python standard-library `uuid.uuid4()` through
`templates/state/new-decision-id.py`. Each call allocates one ID independently of
branch name, clock or remote availability. UUID collisions remain theoretically
possible; duplicate checks remain mandatory after merging. T/Q allocation is
unchanged. No registry service or new dependency is introduced.

Existing numeric IDs (`D001`, including numbers longer than three digits), table
rows, Markdown decision sections and references remain supported. No automatic
renumbering or consumer migration. Use the full ID in question answers, task and
progress text and requirement source references (`decisions.md#<ID>`); retain
existing link spelling. These source references identify a decision, not a promise
that Markdown table cells expose browser anchors.

Ordo copies the generator and standalone `check-state-ids.sh` into new projects.
Existing consumers are unchanged by this fix; adoption separately copies the new
checker/generator and updates their FURCA runtime as appropriate. Claude reads
source skills; Codex must regenerate its runtime with its documented installer.
The generated runtime includes templates and the updated state validator.

Run the standalone checker in project merge CI and the FURCA state validator at
acceptance. Both reject repeated decision IDs across table rows and headings,
even when the texts differ and Git merges cleanly. The write guard also recognizes
both formats, but cannot reserve IDs across checkouts or intercept all shell writes.
It is not a substitute for merge CI.

If a collision already exists, compare both source branches, retain the original
ID for one decision and generate a new ID for the other. Update only references
that mean the second decision in tasks, questions, progress, changelog and source
maps; never globally replace an ambiguous ID. Re-run the two bounded checks. To
roll back generation policy, stop allocating UUID IDs, but keep readers supporting
IDs already recorded; do not rename historical records.

Verification: `python3 test/decision-ids.test.py`,
`bash test/check-ids.test.sh`, `bash test/state-ids.test.sh`,
`bash test/state-decision-headings.test.sh`. The focused Python scenario creates
independent Git branches, merges distinct decisions and demonstrates refusal of a
clean Git merge that contains two different decisions under the same ID.
