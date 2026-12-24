# Quality gates: Deno

Checked 26.08.2026. Sources, versions, and recheck procedure:
`docs/research/2026-08-26-quality-gates.md`.

The runtime covers three of six roles without dependencies and covers three
poorly. Know the gaps before acceptance. Verified on deno 2.8.3.

## Mandatory set

| Role | Command | Note |
|---|---|---|
| Formatting | `deno fmt --check` | built in |
| Lint | `deno lint` | built in; rule sets and exclusions in `deno.json` |
| Types | `deno check` | built in; also checks remote modules |
| Tests | `deno test --coverage=cov` | built in |
| Coverage floor | `deno coverage --lcov --output=cov.lcov cov`, then check report | gap below: runtime has no floor |
| Dead code | gap below | |
| Boundaries | gap below | |

## Three gaps and how to address them

**Coverage floor.** `deno coverage` has no threshold flag:
`--threshold=N` fails with `error: unexpected argument`. Without an external
check it prints a report and **always succeeds**, leaving the role unfulfilled.
Compute the floor from lcov lines found (`LF`) and lines hit (`LH`).

```sh
#!/usr/bin/env sh
# gate-coverage.sh N [отчёт] — fail if line coverage is below N percent.
set -eu
MIN="${1:?threshold in percent}"; REPORT="${2:-cov.lcov}"
awk -F: -v min="$MIN" '
  /^LF:/ { found += $2 }
  /^LH:/ { hit   += $2 }
  END {
    if (found == 0) { print "coverage: no data — empty report"; exit 1 }
    pct = hit * 100 / found
    printf "line coverage: %.1f%% (floor %s%%)\n", pct, min
    if (pct + 0.0001 < min) exit 1
  }' "$REPORT"
```

An empty report fails; zero found does not mean everything covered. Otherwise a
broken test run appears successful. Verified on deno 2.8.3: 50% with floor 80 gives
`exit=1`; floor 50 gives `exit=0`; an added test raises coverage to 83.3%;
an empty report gives `exit=1`.

**Dead code.** No ready-made equivalent exists. `deno info <точка входа>`
builds a module graph; a project file absent from it is unused. Compare the graph
to the file list with a roughly ten-line script rather than another tool.
For npm-compatible projects (`node_modules`, `package.json`), `knip` works.

**Module boundaries.** No established tool: graph analyzers expect relative and
package imports, not URLs. Keep inter-block imports through each block's entry
point (`mod.ts`); forbid deep imports with the same `deno info` graph script.
Derive the rule from the technical plan's block graph as for other stacks;
only enforcement differs.

Fill gaps with a project script rather than importing another runtime's tool:
`dependency-cruiser` reads local files but silently skips URL imports, yielding
a false clean result.

## Pitfalls

- `deno coverage` has **no** threshold flag, neither `--threshold` nor an
  equivalent. Recheck `deno coverage --help` on runtime updates. An unsupported
  flag fails loudly (`unexpected argument`); simply removing it silently removes
  the floor and leaves an always-green command.
- Bare `deno check` does not check everything: specify entry points.
- `deno lint` enables rules through `tags` and individually; list them with
  `deno lint --rules`. Recheck on updates because rules are added between versions.

## Conditional

| Check | Tool | Condition |
|---|---|---|
| API contract diff | `oasdiff` on generated schema | frontend and backend deploy separately |
| Budgets | Lighthouse CI | live traffic and a web interface |
| Accessibility | axe in a browser run | screens exist |

There is no mature mutation runner for this runtime. For a critical module
without a tool, apply the constitution's rule: a check that passes corrupted
input is not a check. Introduce corruption manually and verify it applied.
