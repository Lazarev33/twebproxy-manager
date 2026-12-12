# SSH Bridge in the unpublished RC2 candidate

TWebProxy can wire the existing loopback relay backend to an isolated SSH forwarder. WireGuard remains the default. Both modes use the same managed hostname, Telegram link, profile, TLS, site and stock MTProxy backend.

## Provision a new node

Run `twebproxy foreign-node add --transport ssh --ssh-data-port 22482`, or select **SSH TCP forwarding** when adding a node in **Foreign Nodes**. Verify the displayed Exit ED25519 fingerprint against a trusted source before entering credentials. Inspect the plan before approving. Entry and Exit need IPv4 connectivity to the data port and to the existing management SSH port. Permit the data port from the Entry address only if your perimeter firewall needs an explicit rule.

Management uses the enrolled restricted RPC account. The application data plane uses its own key and separate Exit `sshd`, which accepts public-key authentication only from Entry and permits one destination, the Exit MTProxy loopback address and client port. Server and key restrictions deny command sessions, SFTP, remote forwards, agent forwarding, X11, tunnels and Unix-socket forwards. The Entry listener is bound to numeric loopback. Backend filtering uses both the owned nftables table and the per-service systemd IP allow-list. The stock backend may show a wildcard socket in `ss`, so verify the kernel restrictions and test from an external peer.

The SSH master uses Curve25519 with strict ED25519 host-key verification. Keepalive and systemd retries restore the connection after interruption. The Entry watchdog opens the loopback listener only when OpenSSH confirms a direct TCP channel to the backend. A backend outage can close the listener while the tunnel is still alive. Existing TCP sessions can be lost when a tunnel restarts.

## Operate

`twebproxy foreign-node status` and `diagnose` report the current transport, management result, backend TCP channel, owned listener, relay health and readiness. For WireGuard, compare interface and route status with the handshake timestamp. For SSH, compare mux status with direct channel confirmation. Diagnose a persistent lack of Telegram traffic with an authorized semantic probe and a genuine client. A TCP channel or `/readyz` alone does not prove service at Telegram DC.

- `foreign-node reconnect` reestablishes the selected forwarder.
- `foreign-node repair` reconciles owned services. A pending switch is restored from its recorded prior transport.
- `foreign-node rotate-transport-key` replaces the dedicated data key after confirmation. It briefly enrolls both keys, verifies the replacement session and removes the old authorization. The management key has a separate lifecycle.
- `foreign-node switch --transport ssh --ssh-data-port 22482` asks for confirmation before reconfiguring a compatible enrolled node. `--transport wireguard` requests the reverse transition. Test the destination path and plan for a brief interruption. An unsuccessful transition attempts to restore the previous transport. Keep a pending record for Repair if restoration cannot be verified.
- `foreign-node remove` restores the previous local profile using the existing Bridge workflow and removes owned remote resources.

An installed RC1 agent uses a different digest. The ordinary updater refuses an incompatible active node. Use the [verified RC1 migration procedure](RC1-BRIDGE-MIGRATION.md) with an authenticated Exit administrator session to update the agents and Manager together.

## Relay update

`manager-update` installs the complete authenticated Manager distribution. Separately, `twebproxy update` builds the pinned official relay and verifies each active instance after it swaps the binary. RC2 adds a permanent per-instance root-only 32-byte key. systemd loads it as a credential. A service-only `0700` runtime directory contains the `0600` copy expected by the upstream binary. The canonical profile, website and key files stay in their existing locations.

`twebproxy relay-token status HOST` reports the migration state without printing key bytes. With legacy drain enabled, wait for legacy clients, including sleeping browser pages, to reconnect using freshly loaded pages before confirming `relay-token finish HOST`. `twebproxy relay-rollback` restores the previous verified relay binary and reloads its credential configuration. The persistent key is retained for later updates.

Reference: [OpenSSH client configuration](https://man.openbsd.org/ssh_config), [sshd configuration](https://man.openbsd.org/sshd_config), [authorized_keys restrictions](https://man.openbsd.org/sshd), [official relay token lifecycle](https://github.com/telegramdesktop/tproxy-server/blob/c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8/HARDENING.md).
