# Quality gates: Python

Checked 26.08.2026. Sources, versions, and recheck procedure:
`docs/research/2026-08-26-quality-gates.md`.

## Mandatory set

| Role | Command | Tool |
|---|---|---|
| Formatting | `ruff format --check .` | Ruff also handles lint: one tool instead of three |
| Lint | `ruff check .` | explicitly enable rule sets in `pyproject.toml` |
| Types | `mypy --strict .` | start new projects with `--strict`; difficult to retrofit wholesale |
| Tests and floor | `pytest --cov --cov-fail-under=N` | `pytest-cov`; floor from measured coverage, rounded down |
| Dead code | `vulture .` and `deptry .` | `vulture`: code; `deptry`: unused and undeclared dependencies |
| Boundaries | `lint-imports` | `import-linter`; contracts in `.importlinter` or `pyproject.toml` |

## Boundary pitfalls

- `root_packages` is a **list**. A single-line `root_packages = myproject` is
  parsed character by character, failing with `Could not find package 'm' in your Python path`
  before checking contracts. Indent its value on a new line (below), or use
  singular `root_package`. The consequence is silent: contracts appear to exist
  but module boundaries are not checked.
- Imports under `if TYPE_CHECKING:` also violate boundaries (verified:
  `exit=1`, naming the link and line). This is correct but nonobvious: a type
  dependency means the lower layer knows the upper layer's shape. Use a
  `Protocol` in the lower layer, not a configuration exception.
- An intermediate module in the same layer does not bypass checks:
  `core.mod -> core.utils -> api` is caught and printed in full.

## Boundaries from the block graph

`import-linter` describes contracts in words, so the block graph maps almost
directly to it:

```ini
[importlinter]
root_packages =
    myproject

[importlinter:contract:layers]
name = Blocks are layered; reverse imports are forbidden
type = layers
layers =
    myproject.web
    myproject.api
    myproject.core

[importlinter:contract:core-independent]
name = The core does not know about delivery
type = forbidden
source_modules = myproject.core
forbidden_modules =
    myproject.web
    myproject.api
```

`layers` directly expresses the graph: upper layers know lower ones, never the
reverse. Use `forbidden` for pairs with no graph edge.

## Ruff rule sets to enable explicitly

| Set | Detects |
|---|---|
| `E`, `F` | basic errors and unused code |
| `I` | import ordering |
| `B` | bugbear pitfalls: mutable defaults, untyped `except` |
| `S` | security rules ported from Bandit; no separate tool needed |
| `ASYNC` | blocking calls within `async` |
| `RUF` | Ruff-specific rules, including unused `noqa` |

## Pitfalls

- `mypy --strict` yields hundreds of errors on existing code. Enable it before
  the first line or module by module via `[[tool.mypy.overrides]]`; the exception
  list must then shrink, not grow.
- `vulture` produces false positives for dynamic handlers, plugins, and framework
  entry points. It needs an allowlist, with a reason for every line.
- `--cov-fail-under` without `--cov` silently checks nothing; use both flags.
- Security rules `S` are noisy in tests (`assert`, temporary files); exclude
  the test directory, not the entire project.

## Conditional

| Check | Tool | Condition |
|---|---|---|
| Mutation run | `mutmut`, limited to a critical module | an error in a module costs money |
| API contract diff | `oasdiff` on the generated schema | frontend and backend deploy separately |
| Package quarantine | pinned lockfile; disable code execution during installation | product is in production |

## Rejected

- Separate Bandit: Ruff's `S` set covers its rules.
- Separate isort and Black: Ruff covers them.
- Duplication threshold: the same rationale as for other stacks.
