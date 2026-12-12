# RC4 engineering acceptance — 2026-12-12

RC4 is a prerelease. This document records bounded engineering acceptance, not stable production certification. The handoff RESULTS.json records the final source, runtime digest, evidence and grouped result counts.

## Installation and lifecycle

- PASS — Ubuntu 24.04 official-image KVM started without product files or prepared binaries. The packaged normal Quick Setup downloaded verified upstream sources, built the dependencies, installed Caddy, issued public ACME TLS and served the bundled site. Its user-mode NAT protocol attempt timed out; this does not prove a relay regression or successful Telegram connectivity.
- PASS — The development VPS separately had no native Local installation. The same normal Quick Setup completed, automatically installed Caddy, validated public DNS/TLS/site, and returned exit 0. A native public HTTPS request received a nonce-matched Telegram DC response with strict TLS verification. This host also hosts a separately owned temporary Exit; resources were isolated.
- PASS — The authorized Russian lab VPS underwent supported product uninstall, verified absence of owned local units, and normal reinstall with exit 0. Shared Caddy, SSH and unrelated monitoring survived. Its initial absence of product files does not establish a fresh OS. Direct DC connectivity timed out; no cause beyond the observed network behavior is established.
- PASS — Real two-host provisioning selected SSH. Public HTTPS protocol verification passed. Manager switched to WireGuard, received a functional public protocol response, and restored SSH. Repair and forwarding credential rotation completed through the supported interface.
- PASS — Exact packaged installer upgraded an active SSH Entry from RC3 while preserving canonical Bridge state, profile, Caddy configuration and website hashes. Previous installed-KVM evidence covers actual website deployment, built-in/previous recovery, loopback app, failure refusal and SSH-compatible rollback. Those unchanged website/updater paths retain that evidence.
- PASS — An incoming Exit owned by another Entry blocks product-wide uninstall before mutation. Failed managed removal also blocks local destruction and preserves identity for retry. The product never describes retained active incoming resources as fully uninstalled.

## Interface and diagnostics

Actual installed no-color PTY walks cover the principal English journeys at 78 columns and Russian live monitoring at 46 columns. Captures are in ../previews/; domains/SSH addresses are replaced with documentation examples. Final subjective UX and genuine RC4 Telegram application validation belong to the operator.

The dashboard shows verified infrastructure, HTTPS, selected transport, backend and management separately. Unknown application/protocol checks remain unverified. A management failure does not restart healthy data transport. Remote throughput/resource history is not available from a reliable source and remains explicitly unavailable; local rates, CPU percentages and recent traffic observations are measured, not estimated. History is collected while monitoring, with no fabricated gaps.

## Root-cause limits

The missing-executable Caddy acceptance, readable/non-executable Manager callback failure, unexpected noninteractive wizard, Quick Setup fallthrough and retained Caddy reinstall refusal were independently reproduced and corrected. An actual package lock was observed and bounded installation waiting added. The original failed RC3 installation/logs were absent when the new VPS became accessible; its precise original Caddy/PermissionError cause cannot be established retrospectively.

## Preserved boundaries

The enrolled agent, updater engine, relay runtime, transport implementations, MTProxy placement, default website assets, deferred experimental roadmap and selected firewall/procfs/recovery functions match RC3. Only callback execution/error handling changes in the controller. Real external probes had reachable positive controls and closed public backend ports. Unprivileged procfs checks had an own-process control and no readable backend command lines. Existing profile/link/TLS/website state survives supported updates.

## Remaining limits

- NOT_EXECUTED — new RC4 physical Telegram application and subjective UX acceptance; prior genuine client reports are retained as historical evidence only.
- NOT_EXECUTED — a fresh-OS direct-public-IPv4 Local protocol test in one environment. The fresh image establishes installation/public ACME; native VPS separately establishes Local end-to-end connectivity. QEMU user-mode NAT is not an advertised deployment.
- NOT_EXECUTED — additional platform recertification and new four-carrier campaign. Existing accepted evidence is reused for unchanged transports/carriers; Ubuntu 24.04 is newly exercised.
- NOT_EXECUTED — future natural certificate renewal event. Existing renewal configuration was checked; no unnecessary replacement of a working certificate.

No new reproduced product blocker remains in the verified scope. RC4 engineering recommendation: CONDITIONAL GO for prerelease and operator review. Publication and live-deployment outcomes are recorded separately in the final handoff; this source document does not invent their results.
