# Focused direct-consumer acceptance

When a block changes a public entry point **or a shared source file/anchor used
by a direct text-based test**, preserve a version 1 JSON manifest in
`docs/furca/blocks/<block>.consumers.json` and link it from both its brief and
handover. Inventory changed entries and **all discovered direct production and
test users**: importers/reexports and tests that read or patch the target as text
without importing it. A moved guard or changed anchor triggers this discovery
even when the public API is unchanged. Use the existing `apis[].entry` file path
and `kind: test` for a text-target mutator; no new manifest version is needed.

The dispatcher reviews the diff and recorded discovery output independently of
the submitted receipts. Repeat discovery when the relevant diff changes. For each
entry record reproducible search commands, roots, output and reviewed limitations
in a project-relative evidence file. Search production/test roots for imports and
bound the text-user search to existing test roots using the changed source path,
basename and relevant **old and new** anchor literals from the diff. For example:

```
rg -n -F -e src/auth/routes.ts -e routes.ts -e OLD_GUARD -e requireAdmin test tests
```

Use only roots that exist in the project, and shell-quote literal arguments when
choosing the command. Inspect matches for actual file reads/patches; record why
unrelated matches are excluded. A test may assemble paths or anchors, so review
nearby helpers where results require it and record any remaining uncertainty.
This bounded file/path/anchor search is not a dependency graph or a completeness
claim about dynamic dependencies. An empty list needs reviewed discovery evidence.
Do not omit a discovered user because no check was run; do not turn unrelated
mutation files into a mandatory whole-project mutation run.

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

A direct user may instead carry this explicit resolution:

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

Before the general gate, stand acceptance or any separately authorized full wave
check, run:

```
python3 <forge_home>/templates/state/check-requirement-coverage.py <project> --accept --block <block> --consumers docs/furca/blocks/<block>.consumers.json
```

Consumer reconciliation runs first, even for legacy projects without requirement
coverage maps. A missing resolution names the exact consumer and requests its
narrow passing check or justified N/A. Do not proceed to a full suite to conceal
that refusal. For changes without public API or shared text-target impact, the
existing command without `--consumers` remains compatible. Do not create a new
whole-project gate.

Verification: `python3 test/direct-consumers.test.py` exercises discovery and real
targeted checks on synthetic importers and a non-importing text mutator. An
anchor refactor demonstrates stale refusal and fixed passing execution before
the stand gate, with unrelated mutation files excluded. It also covers refusal
before the general gate, explicit N/A, incomplete receipts and inert metadata.
Set `FURCA_TEST_ROOT` to an installed runtime root to verify its checker with the
same fixtures. No consumer project is tested by this fixture suite.

## Corruption check isolation

Only an explicitly invoked corruption check uses this procedure. Work in an
exclusive source window; a hash comparison detects intervening edits, not an
atomic filesystem lock against a writer racing the write. Save a private
pre-check byte copy and its hash, compare the current source before mutation,
require exactly one target and changed bytes, and record the expected mutated
hash. If exclusive access cannot be established, stop dependent work.

For every relevant Python subprocess allocate a new private temporary cache
directory and pass its path as `PYTHONPYCACHEPREFIX` to that subprocess only.
Reuse within that invocation is allowed; reuse across invocations is not.
`PYTHONDONTWRITEBYTECODE=1` prevents writes but alone does not prevent reading
existing timestamp bytecode. Do not change normal test entry points or global
environment/cache policy, add mandatory campaigns/CI flags, or remove foreign
`__pycache__` directories.

Even after a failed check, compare current bytes with the expected mutated hash
before restoring the private copy. A mismatch stops restoration: preserve both
the concurrent source and private copy for reconciliation. Otherwise restore and
verify the original hash, never restore through Git. Clean up only owned scratch
after successful restoration.

`python3 test/acceptance-evidence.test.py CorruptionMethod` uses only stdlib and
private temporary synthetic sources. It primes timestamp bytecode, replaces
source at identical size/mtime, demonstrates stale reads including with writes
disabled, then reads changed source with fresh per-invocation cache namespaces.
It checks zero/multiple targets, unchanged bytes, concurrent delta refusals and
exact hash restoration. This proves the method, not a current product regression.

## Observable mutation

For an explicitly invoked corruption check, inspect the diff for the intended
location as well as requiring one target and changed bytes. Directly exercise
the target function/output in the chosen scenario before and after mutation;
require a changed observable result before evaluating the test verdict. An
unused branch, redundant guard or wrong location can leave behavior unchanged.
That ineffective mutation establishes neither test weakness nor testing success:
stop that assessment and choose a relevant mutation/scenario. Keep the private
preimage, fresh per-invocation Python cache and guarded exact restoration above.

`python3 test/acceptance-evidence.test.py ObservableMutationMethod` uses a private
stdlib synthetic module: a comment edit changes bytes but leaves `value()` at 1
and refuses a test verdict; changing the return value yields 2 before a test
expecting 1 is run and fails. Each case checks the intended replacement and exact
restoration. This is method evidence, not product corruption or a mutation campaign.

## Scoped measurement

Before a zero/count claim from a custom length, pattern or file-list filter,
inspect the discarded boundary and shorter eligible items. A retained subset's
zero is not evidence of absence across the original scope. If the inspection
does not establish that scope, use a cheap alternative count by another method
and reconcile discrepancies. Unavailable data limits the claim to what was
actually measured; do not silently treat it as zero.

Put subject/object, unit and scope on the result line itself. For example:
“Synthetic fixture: 2 qualifying labels in all 3 fixture labels” versus
“Synthetic fixture: 0 qualifying labels in the retained length > 6 subset”.
Both counts are correct only with their scopes attached. A count of matching
rows is a different measure from matching labels, and measurements of different
objects or denominators are not comparable recounts. Give a denominator only
when it affects the conclusion; do not introduce a ratio for its own sake.

`python3 test/acceptance-evidence.test.py MeasurementMethod` demonstrates a false
zero over tiny synthetic labels, eligible discarded items both at and below the
threshold, an independent set-based count and the row/label distinction. It
needs no second agent, historical audit or owner material. These are reporting
rules, not a new hook, validator or reporting service.
