# December 2026 — RC2 development status

Updated: 2026-12-11. **Development checkpoint, not a release.**

## Source and publication

| Item | State |
| --- | --- |
| GitHub main | v0.2.25-beta development source |
| Published review branch | v0.9.0-rc1 runtime, documentation-only updates |
| RC1 reference | `8d7b131d2c1fc0aac3d667aa1a992577de335720` |
| Saved local RC2 checkpoint | `9e620c88c7fe5d2ea1f772aa9fef9d586b97e04e` |
| RC2 deployment | NO-GO: migration and integrated acceptance remain open |
| Release | None published; PR #1 unmerged |

The owner-supplied `TWP-DEC2026-03-CHECKPOINT.zip` was verified against its external SHA-256 `919671f5cfded890aab20e52187ee2fb967840076b416df863798bfd23fec625` and all 44 internal manifest entries. The Git bundle identifies the saved integration checkpoint above. The archive is a private engineering handoff, not a public release or a claim that the checkpoint commit is on GitHub. This summary excludes deployment addresses, hostnames, raw captures and credentials.

## Incident and findings

On 11 December the observed public HTTPS and relay liveness checks succeeded, but backend readiness returned HTTP 503. Both existing WireGuard peers had stale handshakes. Simultaneous captures showed observed datagrams arriving in one direction and not arriving at the other host in the reverse direction during the overlapping interval. The watchdog stopped the forwarding listener. Both VPSs were online; interactive SSH was accessible. The responsible network or host component was not identified.

Restricted management RPC succeeded twice but comparative OpenSSH attempts timed out. The intermittent management failure remains unresolved. Entry MTProxy material refresh also failed; the isolated foreign MTProxy answered through the experimental transport, so that refresh failure does not explain the demonstrated Bridge backend outage.

In a separate isolated configuration on the same hosts a new WireGuard handshake succeeded. This does not establish a universal WireGuard blockade or prove functional MTProto service through the new WireGuard test path. Android reports remain unresolved; historical iOS/PC results are not current RC2 acceptance.

## Demonstrated evidence from the checkpoint report

| Experiment | Observation | Boundary |
| --- | --- | --- |
| Two-VPS OpenSSH PoC | Nonce-matched MTProto resPQ from Telegram DC | Synthetic protocol request, not a signed-in client |
| Eight concurrent probes | 168–279 ms | One short run |
| Four 8 MiB bulk streams | 93.12 Mbps aggregate, 86–292 ms first byte | Short test, no sustained-loss benchmark |
| SSH daemon interruption | Successful request observed after 4.44 s | Separate test daemon, PAM lifecycle issue corrected |
| MTProxy restart | Successful request observed after 1.25 s | Isolated backend |
| Managed components | Protocol success, watchdog closes and restores listener, component switching | Full CLI/RPC provisioning and switching not accepted |
| Negative security tests | Wrong key, unknown host identity and disallowed forwarding rejected in observed tests | Some repeat attempts timed out; inconclusive, not PASS |
| Ubuntu 24.04 KVM relay | Key handling, migration, rollback, exact RC1 binary restoration and SIGKILL recovery | Test loopback backend, not full Bridge acceptance |

The checkpoint also reports intermediate 81 Manager Python tests, 80 C1 assertions, 26 distribution tests, 26 relay runtime tests, five transport models, localization and ShellCheck error-severity checks. The final candidate has not rerun the complete affected suite. Results are reported evidence, not independent re-execution.

## Implementation and next work

- **DEC2026-01:** official relay revision `c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8`, persistent token keys, legacy drain, bounded relay update/rollback and prerelease ordering implemented in the local checkpoint; remaining real integration and client validation open.
- **DEC2026-03:** SSH additional transport, separate restricted data-plane credentials, reconnect, diagnostics, selection, switching and rotation implemented in the local checkpoint. WireGuard remains default; no automatic cross-transport failover.
- **Primary blocker:** the current updater intentionally refuses a mismatched remote agent digest. RC1-to-RC2 agent migration preserving identity, security and rollback needs real-host validation.
- Finish actual clean install, full management RPC lifecycle, transport switching, rollback, reboot recovery, revoked credential rejection, sustained load and four existing WEB carrier checks. Genuine Android/iOS results remain unverified.
- Complete final affected regressions, manifests, clean extraction and one ALL-IN-ONE artifact with separate SHA-256; obtain separate deployment/publication approval.

Engineering was paused by the owner after saving the checkpoint. Isolated PoC resources were cleaned up and the live Bridge was not switched, according to the stop report. Resume the saved source and evidence; reconcile this documentation-only remote update before pushing any implementation. Do not reset the local checkpoint or force-push. See [ROADMAP.md](ROADMAP.md), [RC1-FIELD-ACCEPTANCE.md](RC1-FIELD-ACCEPTANCE.md), and [PR #1](https://github.com/Lazarev33/twebproxy-manager/pull/1).
