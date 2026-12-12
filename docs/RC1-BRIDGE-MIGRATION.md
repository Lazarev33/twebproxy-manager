# Migrate an enrolled RC1 Bridge to RC2

The migration replaces two enrolled agent programs and then installs the complete RC2 Manager. It keeps the WireGuard transport selected. The agent migration preserves the node ID, management authorization, peer identities, backend, relay profile and existing services.

Use the independently verified RC2 runtime archive and extract it to a private, root-owned directory. Verify the archive SHA-256 against the independently supplied digest before extracting or executing code. The Entry administrator also needs an existing administrator SSH identity for the enrolled Exit. The tool uses the stored host key, rejects changes to that identity and checks the existing restricted management account before and after the operation. Exit administration may use root or an existing account with noninteractive sudo. The tool never installs a new administrator key.

Run from the verified extraction on Entry:

```bash
sudo /usr/bin/python3 -I ./tools/bridge-migrate.py apply \
  --archive /absolute/path/to/twebproxy-manager-distribution.tar.gz \
  --sha256 VERIFIED_RUNTIME_SHA256 \
  --identity /root/.ssh/exit-administrator
```

With a compatible RC1 milestone, the tool checks actual prior agent bytes on both hosts and writes a private recovery record before the replacement. It checks the archive again before distribution installation and preserves the existing distribution updater's digest gate. The tool requires the known accepted RC1 agent and an active WireGuard enrollment without pending changes. It never uses the forced command to upload or execute a new agent.

If connection or process loss interrupts migration, retain the archive, the extraction and the existing Entry and Exit credentials. Rerun the same command with the same archive to complete recovery and retry. Replace `apply` with `abort` to restore the previous agents and any interrupted Manager replacement. Once the migration committed, use `rollback` instead. Rollback verifies the pre-migration Manager backup and requires the original WireGuard enrollment. If the node was switched to SSH, first explicitly switch it back on a functional WireGuard path. Restore the relay separately with `twebproxy relay-rollback` when you also upgraded the binary. Verify the result with `twebproxy foreign-node diagnose` and an application test.

Use the ordinary `manager-update` path once the enrolled agent digest matches the candidate. A mismatch or pending migration deliberately refuses the ordinary path. Do not edit the recorded digest to force an update. The migration journal and RC1 backups are root-only state and should remain on their respective hosts.

A healthy public RC1 Bridge can be left on RC1. Confirm real protocol or client connectivity before deciding that a transport change is needed. The December incident was observed on the original WireGuard flow. Evidence does not establish a general WireGuard outage.
