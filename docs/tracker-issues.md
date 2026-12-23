# Tracker routing and task-to-issue identity check

All operations use the [shared routing contract](../templates/state/tracker-routing.md)
and explicit `.furca/tracker.json`. PUBLIC projects use an agreed private backlog
with a project label; PRIVATE projects use their own repository. Unknown visibility
stops issue operations. Both runtime bundles ship the same resolver.

Ordo mirrors a task graph to the agreed GitHub tracker. Each `issue` cell must
identify that row's own issue, never an issue belonging to its dependency.
After writing the cells, run:

```bash
python3 <forge_home>/templates/state/check-tracker-issues.py <project> --repo <owner/tracker>
```

Use the actual configured tracker repository, which may be a private backlog
separate from the product repository. The command requires authenticated `gh`
with read access and Python 3, and never creates, edits or closes tracker issues
or writes the graph. It is a separate online gate; ordinary state validation
remains offline. Both runtime installations expose the helper under
`templates/state/` (Codex uses its generated runtime bundle).

The helper reads `tasks.md` using the `id` and `issue` headers. Escaped and
inline-code pipes follow the existing state validator contract. One paginated
`gh api` invocation reads all open and closed issues, excluding pull requests;
there is no first-page limit. Only issue numbers, titles and labels enter the checker.
A title must start with the exact row ID followed by `:` and whitespace or the
end of the title: `T001: Work`, never `T0010: Work` or `Depends on T001: Work`.
The title match must be unique within the configured project label (or repository
when no label is configured). Other projects cannot satisfy own-issue identity.
Duplicate titles inside that scope remain unconfirmed.

Accepted cells are `#15`, `owner/tracker#15` and
`https://github.com/owner/tracker/issues/15`. Qualified references must belong to
the selected repository. A missing cell (`—`), foreign reference, missing issue,
ambiguous title or wrong number fails the gate. Tasks intentionally not mirrored
must not be included in a claimed complete mirroring result.

For a bounded operation on existing issues, select the graph rows explicitly:

```bash
python3 <forge_home>/templates/state/check-tracker-issues.py <project> --repo <owner/tracker> --tasks T001,T002
```

Fabrica requires this check before changing or closing issues through those
links. It establishes identity only: task completion, permissions and approval
for writes remain separate requirements. A read-only check grants no write access.

Exit 0 emits JSON with `status: verified`, the repository and verified task-number
mapping. Exit 1 emits `status: unconfirmed` and a stable machine code such as
`wrong_issue` (with task, recorded and expected numbers), `missing_issue`,
`ambiguous_issue` or `tracker_unavailable`. The JSON codes are a program contract;
agents explain them in the profile's language. Tracker errors and titles are not
printed. Network/auth failures, a 30-second timeout or invalid responses cannot
produce a verified result. Fix the proven link or restore access and rerun this
same gate; do not close anything through an unconfirmed reference. No retry loop,
background synchronization or cached success is used. A later tracker edit can
invalidate identity, so check again immediately before using the link.

Verification is bounded to `bash test/tracker-issues.test.sh` and
`python3 test/tracker-routing.test.py`. Its isolated `gh`
adapter covers a dependency's number in another row, a valid own issue,
unavailable/missing/ambiguous responses, exact task prefixes, qualified links
and selected tasks; it also asserts the graph remains byte-for-byte unchanged.
To remove the gate, revert its helper and workflow references; no remote state or
project data needs migration or restoration. Installation and configuration
preservation follow [runtimes.md](runtimes.md).
