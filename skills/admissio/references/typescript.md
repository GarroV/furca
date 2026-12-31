# Quality gates: TypeScript and Node

Checked 26.08.2026. Sources, versions, and recheck procedure:
`docs/research/2026-08-26-quality-gates.md`.

Lint packages: `eslint`, `typescript-eslint`, `eslint-plugin-sonarjs`,
`eslint-plugin-unicorn`, `eslint-plugin-depend`, `@eslint/json`. The last is
essential: without it `package.json` is not linted and dependency bans never
execute; see the configuration skeleton below.

## Mandatory set

This is a tool catalog for check roles, not a full suite for every push.
Ordinary CI selects a bounded profile and applicable core tests; full
integration/coverage/mutation runs require a separate request. Declare profile
and budget before wiring commands into CI or pre-push.

| Role | Command | Tool |
|---|---|---|
| Formatting | `prettier --check .` | Prettier defaults; debating configuration costs more than accepting it |
| Type-aware lint | `eslint .` | ESLint 10 flat config, `typescript-eslint` presets `strictTypeChecked` + `stylisticTypeChecked` |
| Types | `tsc --noEmit` | strict tsconfig; enable `noUncheckedIndexedAccess` before code exists |
| Tests and floor | `vitest run --coverage` | `coverage.thresholds`; root config only in a monorepo (below) |
| Dead code | `knip` | workspaces, CI annotations, gradual adoption |
| Boundaries | `depcruise apps packages` | `dependency-cruiser`, or `eslint-plugin-boundaries` for editor diagnostics |

**The formatter must not touch FURCA state files.** Their row formats are
parsed by scripts, and `prettier --write .` rewrites markdown tables (it once
detached the data rows of `questions.md` from their header with a blank line).
Install `.prettierignore` together with Prettier:

```text
tasks.md
progress.md
questions.md
decisions.md
CHANGELOG.md
docs/furca/
```

**Run the gates over the files already in the repository** right after wiring
them, and require green (except checks that must be red on an empty project;
name them). A format gate that was only proven to fail on "nothing to check" can
sit red on dozens of existing files from the day it is installed, unnoticed
because no code existed and nobody called `scripts/check`.

## Rules that belong in configuration rather than prose

Each row replaces a paragraph of machine-enforceable project prose. Do not
enable whole presets: they exceed project policy and overlap.

| Rule | Identifier |
|---|---|
| function exceeds understandable complexity | `sonarjs/cognitive-complexity` (threshold 15) |
| branches with identical bodies | `sonarjs/no-duplicated-branches`, `sonarjs/no-all-duplicated-branches` |
| nested `if` without `else` can merge into its parent | `sonarjs/no-collapsible-if` |
| do not invert a condition merely for an `else` | `sonarjs/no-inverted-boolean-check` |
| return booleans as expressions | `sonarjs/prefer-single-boolean-return` |
| `switch` inside `switch` | `sonarjs/no-nested-switch` |
| nested ternary | `no-nested-ternary` (ESLint core) |
| truthiness only for actual booleans | `@typescript-eslint/strict-boolean-expressions` |
| list `key` from data, not index | `@eslint-react/no-array-index-key` |
| do not define components inside components | `@eslint-react/no-nested-component-definitions` |
| do not leak numbers into markup through `&&` | `@eslint-react/no-leaked-conditional-rendering` |
| avoid recreating objects/functions in context and props | `@eslint-react/no-unstable-context-value`, `no-unstable-default-props` |
| safe external links in new tabs | `@eslint-react/dom-no-unsafe-target-blank` |
| do not construct markup from strings | `@eslint-react/dom-no-dangerously-set-innerhtml` |
| buttons specify a type | `@eslint-react/dom-no-missing-button-type` |
| built-in modules use `node:` | `unicorn/prefer-node-protocol` |
| access from the end with `at(-1)` | `unicorn/prefer-at` |
| deep copy with `structuredClone` | `unicorn/prefer-structured-clone` |
| do not add packages replacing platform APIs | `depend/ban-dependencies` |
| no import cycles | `import-x/no-cycle`, `import-x/no-self-import` |

**Already covered by `strictTypeChecked`; do not restate in prose:**
`no-unnecessary-condition` (always-true/false conditions),
`no-unnecessary-boolean-literal-compare` (comparisons with `true`/`false`),
`no-misused-spread`, `no-deprecated`, `no-non-null-assertion`,
`no-explicit-any`, `only-throw-error`; enable `switch-exhaustiveness-check`
separately because presets do not include it.

## Version pitfalls

- `eslint-plugin-unicorn` requires ESLint 10.4 or newer; check before installing.
- `eslint-plugin-sonarjs` README lists ESLint 8/9, but its `package.json` peer
  range includes 10. Trust `package.json`.
- `eslint-plugin-react` does not work on ESLint 10. Use
  `@eslint-react/eslint-plugin`, preset `recommended-typescript`; avoid
  duplicating `eslint-plugin-react-hooks`, the hooks canon that also feeds React's compiler.
- `eslint-plugin-jsx-a11y` lacks ESLint 10 support; its last release was October
  2024. Check accessibility through execution rather than static lint.

## Monorepositories

The six-role set assumes a single package. Three commands do not work unchanged
in workspaces, making gates fail for non-code reasons and encouraging removal.

| Failure | Correct approach |
|---|---|
| Nowhere to put coverage thresholds | Vitest 4 has no `defineWorkspace` (4.1.11 `dist/config.d.ts` exports `defineConfig` and `defineProject`). Declare projects through root `test.projects`. One coverage report per run means the floor belongs at root, not per application. |
| `tsc --noEmit` fails in a Next workspace | Next 16 generates route types separately: run `next typegen` before type checking. Otherwise imports of generated types fail. |
| `next lint` does not exist | Removed in Next 16: `packages/next/src/bin/next.ts` has `lint` in v15.5.4, not v16.3.3. Run ESLint directly. |

Add **workspace hygiene**, a separate role whenever more than one workspace exists:

| Check | Command | Detects |
|---|---|---|
| Installed packages match the lock | `yarn install --immutable` in CI | developer/CI lockfile drift |
| One dependency version across workspaces | `yarn constraints` (built into Yarn 4) | TypeScript/React version drift between applications |

Neither fits the six roles: boundaries concern imports; dead code concerns unused items.

## Lint skeleton

Executed with eslint 10.9.1, typescript-eslint 8.68.0, sonarjs 4.2.0, unicorn 73.0.0,
depend 1.5.0, typescript 6.0.3: all listed rules detect violations; lint runs on
`package.json`, `src/`, and the config itself without fatal errors.

```js
// eslint.config.mjs
import tseslint from "typescript-eslint";
import sonarjs from "eslint-plugin-sonarjs";
import unicorn from "eslint-plugin-unicorn";
import depend from "eslint-plugin-depend";
import json from "@eslint/json";

export default tseslint.config(
  {
    // files is required: otherwise typed presets apply to untyped package.json
    // or eslint.config.mjs and fail with missing type information. A gate that
    // appears broken for reasons unrelated to code tends to get removed.
    files: ["**/*.ts", "**/*.tsx"],
    extends: [tseslint.configs.strictTypeChecked, tseslint.configs.stylisticTypeChecked],
    languageOptions: { parserOptions: { projectService: true } },
    plugins: { sonarjs, unicorn, depend },
    rules: {
      // Avoid whole plugin presets: they exceed policy and duplicate diagnostics.
      "sonarjs/cognitive-complexity": ["error", 15],
      "sonarjs/no-collapsible-if": "error",
      "sonarjs/no-inverted-boolean-check": "error",
      "sonarjs/prefer-single-boolean-return": "error",
      "sonarjs/no-nested-switch": "error",
      "sonarjs/no-duplicated-branches": "error",
      "no-nested-ternary": "error",
      "unicorn/prefer-node-protocol": "error",
      "unicorn/prefer-at": "error",
      "depend/ban-dependencies": "error",
      "@typescript-eslint/switch-exhaustiveness-check": "error",
    },
  },
  {
    // Without this block, ESLint ignores package.json for lack of matching
    // configuration and depend/ban-dependencies silently never checks it.
    files: ["**/package.json"],
    language: "json/json",
    plugins: { json, depend },
    rules: { "depend/ban-dependencies": "error" },
  },
);
```

`unicorn/no-negated-condition` is intentionally omitted because it duplicates
`sonarjs/no-inverted-boolean-check`.

Findings from execution:

- `depend/ban-dependencies` bans **axios** by default (listed as `preferred` in
  `module-replacements` alongside roughly four hundred names). For an intentional
  choice, allow only that package: `["error", { allowed: ["axios"] }]`.
- `sonarjs/no-duplicated-branches` misses single-statement branches
  (`if (a) return "x"; else return "x";` passes); it catches two or more statements.
- `cognitive-complexity` counts branching: seventeen sequential `if` statements
  score 17 and fail a threshold of 15.

## Conditional

| Check | Tool | Condition |
|---|---|---|
| Mutation run | `@stryker-mutator/core` + `@stryker-mutator/vitest-runner`, critical-module `mutate`, `thresholds.break` | an error costs money |
| API contract diff | `oasdiff` on generated schema | frontend and backend deploy separately |
| Budgets | Lighthouse CI with `budget.json`, `size-limit` for bundle | live traffic |
| Accessibility | `@axe-core/playwright` on key screens | screens exist |
| Disable install scripts | package-manager `ignore-scripts` | discuss alongside release quarantine: quarantine delays releases; disabling scripts prevents installation-time code execution |

## Rejected

- `jscpd` duplication threshold: conflicts with abstraction after stable repetition.
- `eslint-plugin-jsx-a11y`: no ESLint 10 support.
- `@typescript-eslint/explicit-module-boundary-types`: noise on every export for
  little benefit when return types are already visible.
