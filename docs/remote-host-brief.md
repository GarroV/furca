# Remote-host brief

The canonical open/close commands are in `templates/block-agent-brief.md`;
`skills/fabrica/SKILL.md` supplies the dispatch requirements. Claude uses those
sources directly; Codex renders the same contract into its runtime bundle.

A block gets a private scratch directory and uses `./t.sock` after changing to
that directory for both opening and closing. Do not replace the socket with an
absolute path: a long scratch plus OpenSSH's temporary suffix can exceed the
Unix socket path limit. Supply complete POSIX shell arguments using `shlex.quote`
for scratch/host, including paths containing spaces and quotes. Forward ports
must be validated integers in the assigned range. Refuse an existing socket path,
including a dangling symlink, rather than reusing or removing another forward.
Only close a forward whose successful opening and original scratch/host context
are known. Uncertain ownership is a cleanup blocker, never permission to unlink
or kill. Keep the scratch directory until the forward is closed.

Both the bind and destination are explicit `127.0.0.1`. This avoids a wildcard
listener and IPv6 resolution of `localhost` when the remote service listens on
IPv4 loopback. Host-key and authentication checks remain in force; no global SSH
configuration changes are needed. `ExitOnForwardFailure=yes` reports bind/setup
failure; it does not prove the remote application is healthy.

Secret files stay outside Git. A secret guard refusal cannot be bypassed with a
rename, pipe, alternate transport or guard exception. Only an existing adapter
explicitly authorized in canonical project documentation may transfer them.
No such adapter is documented in the accepted FURCA/owner canon checked for this
change: report `blocked secret-transfer: adapter gap` and stop dependent setup.
Backlog 501 remains OPEN because its secret-transfer requirement is unresolved.

Offline verification: `python3 test/remote-host-brief.test.py`. It renders both
runtime views, executes the documented shell fragments with a fake SSH binary,
and checks exact argv/cwd for a long scratch containing spaces and quotes, IPv4
binding/destination, and refusal of foreign file/symlink entries. It creates no
sockets or SSH connections and starts no stands or services. Native SSH behavior
and a live remote application are outside this fixture's evidence.

Install from the permanent source checkout using the normal runtime installers;
see [runtimes.md](runtimes.md). Before installation retain a private exact snapshot
of affected generated files, existing symlinks and settings, plus hashes of
profiles, model policy and native trust configuration. Verify unchanged protected
bytes and foreign hook registrations afterward. For rollback restore only this
installation's changed paths from that snapshot, including prior absence/type,
without overwriting concurrent changes. Do not use an ephemeral worktree as the
installed source.
