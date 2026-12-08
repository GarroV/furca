# Clarification and acceptance coverage

Use this procedure when preparing a project or changing a requirement that could
be interpreted in materially different ways. Keep the effort proportional to the
change. A clear, reversible fix does not need another interview.

## Resolve meaning before implementation

Read existing project docs, decisions, relevant closed issues and code first.
Facts that can be established there are not questions for the owner. Distinguish
current behavior from the intended change; a contradiction is a concrete question,
not permission to overwrite either silently.

For an ambiguous term, state the competing meanings and test the distinction with
a realistic example. For example, does cancelling an order initiate a refund, or
does it only change the order status? Probe the nearest meaningful failure case,
boundary or forbidden action, not an exhaustive catalogue of hypothetical cases.
Ask only unresolved product decisions, with a recommendation. Dependent questions
wait for their prerequisites. Existing delegated decisions remain delegated;
this procedure does not add approval gates or require every detail to be asked.

When a meaning or requirement is settled, record it immediately in its canonical
project document, in neutral language. Preserve numeric limits, ordering,
exceptions and negative requirements. Do not wait for the end of the conversation.
Reuse a glossary section if one exists; add a small glossary only when terms need
stable definitions. Link to it elsewhere instead of repeating definitions.

Keep ordinary requirements in the spec/intake and decisions in the existing
decision register. A separate ADR is useful only for a costly-to-reverse choice
with a real trade-off whose rationale a future maintainer would otherwise miss.
That threshold never excludes ordinary product requirements from persistence.

## From a requirement to its proof

The acceptance coverage table in `docs/furca/spec.md` is the canonical list of
checkable criteria. Each row has six cells:

`id | sources | criterion | block | tasks | verification`

- IDs are unique `AC001`, `AC002`, etc. Sources are existing project-relative
  Markdown files, optionally followed by an anchor; separate sources with `;`.
  A decision reference such as `docs/furca/decisions.md#D001` also checks that ID.
- State the observable behavior and its important limits precisely. Link each row
  to one existing block and its task IDs (comma-separated). Split a criterion if
  it spans independently accepted blocks/stages.
- Name the smallest meaningful verification: a real flow, command, or relevant
  test plus its nearest failure case. This is not authorization for a full suite.
- Block contracts link to these IDs; they do not restate the requirements. At
  handover the block's evidence table records `id | result | evidence` using
  `pass`, `fail` or `unverified`. Evidence references existing project-relative
  Markdown files containing the actual output/observation, revision, and scope.
  A screenshot can be linked from that Markdown evidence when the flow is visual.
  Evidence is internal project material, not an unsolicited owner-facing report.

The table delimiters are machine-readable and stay unchanged; headings and column
labels may use the project's language. Literal pipes inside cells must be encoded
as `&#124;`. Keep evidence concise and update it after relevant changes.

During preparation, compare all resolved requirements against the criteria,
including exclusions and defaults. This semantic comparison is the agent's job:
the checker validates links, not whether the owner was understood correctly.

Run `python3 <forge_home>/templates/state/check-requirement-coverage.py <project>`
before package approval. It rejects empty/malformed maps, duplicate IDs, missing
sources, invalid decision/task/block references and unspecified verification.
The existing package check calls it too.

Before accepting a block, review the evidence against the exact criterion and run
the same command with `--accept --block <name>`. For staged work, add
`--tasks T001,T002` with the cumulative completed/current task IDs due in that stage;
only criteria whose task set is included are due. Check every criterion at final
acceptance with `--accept`. A passing link check does not prove that the evidence
is truthful, current, or satisfies the criterion: inspect the actual result.

## Existing projects and installation

Packages without the coverage delimiters are explicitly reported as legacy and
remain compatible. Do not backfill every historical requirement for a small
change. Add coverage for the changed scope when needed, then use the same checks;
the map's scope is not proof about the rest of the product.

The reference and checker are shipped by both runtime installers; no external
skill dependency is required. Projects may copy the checker to
`scripts/check-requirement-coverage.py` for independent use. It needs Python 3 and
reads only the selected project. No service, database or network access is needed.

If a check fails, repair the named reference or record the actual missing/failing
verification; do not label an unverified criterion `pass`. Removing the opt-in
delimiters to bypass a failing new map is not a migration strategy. Backup and
restore are ordinary Git operations for these Markdown documents.

Maintainers verify this flow with `bash test/requirement-coverage.test.sh`: the
bounded fixture check exercises preparation, staged acceptance, rejection of
broken links/evidence, legacy compatibility and the installed Codex command.

Design references: [grill-with-docs](https://www.aihero.dev/skills-grill-with-docs),
[grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md)
and [domain-modeling](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md).
The procedure above is adapted to FURCA's existing state and authorization model.
