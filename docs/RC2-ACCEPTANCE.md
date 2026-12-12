# RC2 acceptance scope

The continuation starts from `9e620c88c7fe5d2ea1f772aa9fef9d586b97e04e`, with accepted RC1 base `8d7b131d2c1fc0aac3d667aa1a992577de335720`, roadmap checkpoint `cd5c0540328182a0ae4e18b10697fedf8b7756a7`, and official relay `c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8`. The ALL-IN-ONE handoff records the exact final commit, runtime checksum, commands, results and rollout conditions.

- Ubuntu 24.04 KVM exercises a real RC1 enrolled WireGuard node, authenticated RC2 agent and Manager migration, rollback, migration retry, and recovery after killing the updater between the two executable replacements. The lab checks byte equality of the profile, Bridge attachment, instance config, website, TLS certificate and management key.
- The installed RC2 Manager switches to SSH through the actual restricted management account, rotates the forwarding key and verifies rejection of the old key. Repair, reconnect and sequential guest reboots are checked using actual backend TCP, relay readiness and changed boot IDs.
- A separate canary on the two designated VPSs obtained nonce-matched Telegram DC responses through SSH and WireGuard. The public RC1 Bridge reported ready and returned a nonce-matched response over its existing public TLS path. Its transport and configuration stayed in place.
- The checkpoint's Ubuntu KVM relay update, persistent credential, legacy drain, rollback and SIGKILL recovery evidence remains applicable to the unchanged relay updater. The updated Bridge guest also exercises the relay update with the enrolled node present.

The original Android reports and intermittent management SSH timeouts remain open. The original observation of asymmetric WireGuard packet delivery and a later functioning WireGuard canary describe distinct flows and intervals. The available evidence does not establish a general block, Android regression or host-provider cause. A nonce-matched probe does not establish Telegram application acceptance.

[SSH operations](SSH-BRIDGE.md) · [RC1 Bridge migration](RC1-BRIDGE-MIGRATION.md) · [Distribution updates](DISTRIBUTION-UPDATES.md) · [Prior research](DEC2026-REPORT.md)

The exact candidate also passed fresh Advanced installation under systemd with no inherited HOME on Ubuntu 24.04 KVM. The bundled site, trusted lab TLS, active local backend and 0600 per-instance token key were checked independently.
