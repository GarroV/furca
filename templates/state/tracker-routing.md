# Shared tracker contract

Used by ordo (list/create/check), fabrica (list/check and system retro) and cursus
(summary) in both runtimes. Configure each source project explicitly in
`.furca/tracker.json`, after checking its origin and existing agreed tracker:

```json
{"repository":"owner/product","tracker":"owner/private-backlog","project_label":"project:product"}
```

PUBLIC products use the existing agreed PRIVATE backlog and a required
`project:<name>` label. On this owner's projects that backlog is `GarroV/backlog`.
PRIVATE products use their own repository; `project_label` may be null, or an
explicit label consistently used for all operations. Never infer a tracker from
the current directory, a dependency issue or a public repository's origin.
The label must already exist; this helper does not create labels or repositories.
A different installation configures its own agreed backlog, never another owner's.

`tracker.py <source project> resolve|list|summary` emits JSON. `list` reads all
states by default (`--state open|closed|all`); `summary` counts open issues across
all pages. Both explicitly scope the API request to tracker and label and exclude
pull requests. `create --title "T001: Work" --body-file <path>` explicitly passes
repo and label to gh. Creation requires existing authorization for the content
and external write. Tests must substitute gh; never publish test issues.

Every invocation rechecks product visibility using authenticated gh. PUBLIC also
requires confirmed PRIVATE visibility of the configured backlog. Unknown,
inaccessible, invalid or unsafe routing exits 1 (`status: unconfirmed`) before
any issue read/write. No fallback to the product repo, no retry or cached success.
Configuration is not authorization to write or to access another owner's repo.

`check-tracker-issues.py <source project> [--repo <owner>/<tracker>] [--tasks T001,T002]`
uses this same resolver and scoped issue reader. `--repo` is an optional assertion,
not an override. Own task identity still requires a unique exact `Tnnn:` title
and the row's own number; dependency IDs never establish identity. Check immediately
before updates/closure, and pass the resolved tracker explicitly to the write.

System retro resolves the system's source checkout, not the product being built
or Codex's generated runtime bundle. Its source path is recorded by installation;
if unavailable, retain retro locally and report the unconfirmed tracker.

Missing config: recover the existing agreed repository/tracker/label from project
records; do not invent a new backlog. Visibility/access failure: restore access
and rerun the same command. No remote mutation is performed by resolve/list/summary
or the identity gate. Rolling back code requires no remote data migration; retain
the configuration and never substitute an unscoped command.
