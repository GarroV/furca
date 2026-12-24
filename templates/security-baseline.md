# Suppressed security scan findings

<!-- Template. Copied into the project being built as docs/security-baseline.md
     and maintained manually. One entry per finding in `.aitriage-baseline.json`:
     without a written rationale, a suppression silently dismisses a known
     finding, and a month later nobody remembers why. -->

Scans use [AITriage](https://github.com/dodobrands/aitriage). Known findings that
have been explicitly accepted are stored in `.aitriage-baseline.json` at the
repository root. **A green run means "no findings beyond this list", not
"no findings".**

## Running scans

```bash
aitriage scan . --baseline     # new findings only, known findings suppressed — routine command, including before push
aitriage scan .                # all findings, including suppressed ones — when reviewing the list
```

## What is suppressed and why

| rule | location | acceptance rationale |
|---|---|---|
| _(empty — fill in as suppressions are explicitly accepted)_ | | |

A suppression is **narrow and verified**: the same class of finding in another
file is reported as new and fails the run. Before adding an entry, run the scan
to verify that the suppression works and that a copy placed in another file
still fails the run.

## Reviewing the list

Review the list when:

- the implementation behind a suppressed finding changes;
- AITriage is updated: scanner rules and databases change, and a suppressed
  finding may be replaced by a more precise one;
- an entry cannot be explained in one line — it is then a deferred defect,
  rather than an accepted risk, and belongs in the tracker, not here.

Do not add an entry to the list without a row in this table: suppressions
without a rationale are precisely what causes people to stop reading scan results.
