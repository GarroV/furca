<!-- managed by furca: do not change the row format below — fabrica and cursus parse this file -->
# Decisions

<!-- id: new decisions use D- + UUID4 as 32 lowercase hex characters; generate with python3 scripts/new-decision-id.py. Existing D001, D002, ... IDs and references remain valid; never renumber them. who: owner (the owner decided) | auto (decided autonomously by the dispatcher). -->

<!-- Cancellation is append-only: add a NEW decision row with [cancels:D001] in its decision cell, date, rationale and who. Never edit the original. Process every referencing task in the same work step and run state integrity before dispatch/acceptance. No inference from prose. -->

| id | date | decision | why | who |
|---|---|---|---|---|
<!-- | D001 | 2026-07-29 | Example decision | Example rationale | owner | -->
