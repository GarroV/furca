# Focused direct-consumer acceptance

When a block changes a public entry point, preserve a version 1 JSON manifest in
`docs/furca/blocks/<block>.consumers.json` and link it from both its brief and
handover. Inventory changed public entries and **all discovered direct production
and test importers**, including those absent from the worker's original check list.
The dispatcher reviews the diff and discovery output, rather than deriving the
inventory from the submitted receipts. Repeat discovery if the public diff changes.

For each entry record a reproducible search command, its scope and output in a
project-relative evidence file. Use language-appropriate searches across production
and test roots (including reexports where relevant). Review search results and
record limitations: static search is not a guarantee about dynamic imports or a
dependency engine. An empty consumer list is allowed only when reviewed discovery
output supports it. Do not omit a discovered importer because no check was run.

The manifest is a small recorded-state contract, not an executor. Never evaluate
search or receipt commands from metadata. Independently choose and run the narrow
checks; save their actual output and revision. Metadata is an assertion requiring
review against that output, not proof that a command really ran.

```json
{
  "version": 1,
  "revision": "tested-source-revision",
  "apis": [{
    "entry": "src/api.py",
    "search": {
      "command": "rg -n 'from src.api import' src tests",
      "evidence": "evidence/api-importers.txt"
    },
    "consumers": [
      {"path": "src/client.py", "kind": "production",
       "resolution": {"status": "checked", "receipts": ["client-test"]}},
      {"path": "tests/test_api.py", "kind": "test",
       "resolution": {"status": "checked", "receipts": ["api-test"]}}
    ]
  }],
  "receipts": [
    {"id": "client-test", "status": "pass", "executed": true,
     "exit_code": 0, "checks": 1, "revision": "tested-source-revision",
     "command": "python3 -m unittest tests.test_client",
     "consumers": ["src/client.py"], "evidence": "evidence/client-test.txt"},
    {"id": "api-test", "status": "pass", "executed": true,
     "exit_code": 0, "checks": 1, "revision": "tested-source-revision",
     "command": "python3 -m unittest tests.test_api",
     "consumers": ["tests/test_api.py"], "evidence": "evidence/api-test.txt"}
  ]
}
```

`checks` is the positive integer count actually executed by the targeted check,
not collected or skipped tests. Receipt IDs and entry/consumer paths must be unique
within their respective scopes. One receipt may cover multiple explicitly named
consumers when its real check covers them. Evidence files must exist, be nonempty
and resolve inside the project; Markdown anchors follow the existing evidence
checker contract. Use paths without anchors for public entries and consumers.

An importer may instead carry this explicit resolution:

```json
{"status": "non-applicable", "basis": "unchanged-contract",
 "reason": "This importer only uses the unchanged positional call; the changed keyword is not used here.",
 "evidence": "evidence/client-contract-review.md"}
```

Allowed bases are `unchanged-contract`, `removed-import`, `documentation-only`.
The dispatcher must review the concrete reason and evidence. These are contract
judgments, not environment waivers. Empty/placeholder reasons, unavailable
environments and checks that were not executed are incomplete, even with a reason
string. `environment-unconfirmed` never counts as passing execution. Restore the
environment and run the narrow check, or demonstrate an actual contract-based N/A.

Before the general gate or full wave check, run:

```
python3 <forge_home>/templates/state/check-requirement-coverage.py <project> --accept --block <block> --consumers docs/furca/blocks/<block>.consumers.json
```

Consumer reconciliation runs first, even for legacy projects without requirement
coverage maps. A missing resolution names the exact consumer and requests its
narrow passing check or justified N/A. Do not proceed to a full suite to conceal
that refusal. For changes without public API impact, the existing command without
`--consumers` remains compatible. Do not create a new whole-project gate.

Verification: `python3 test/direct-consumers.test.py` exercises discovery and real
targeted checks on two synthetic importers, including a test consumer, refusal
before the general gate, explicit N/A, incomplete receipts and inert metadata.
Set `FURCA_TEST_ROOT` to an installed runtime root to verify its checker with the
same fixtures. No consumer project is tested by this fixture suite.
