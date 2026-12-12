# TWebProxy Manager — Development Roadmap

Updated: 2026-12-12.

## Product goal and status

A dependable, self-contained manager for Telegram native WEB Proxy: official tproxy-server, stock MTProxy, a real public HTTPS website, local single-VPS operation and optional managed foreign nodes. Quick Setup should require minimal technical input; Advanced mode remains available.

Published main source is 0.9.0-rc3 (DISTRIBUTION.json; VERSION is 0.9.0). RC4 is in progress and has not been accepted or published. Preserve the existing Local and Bridge architectures, including WireGuard and SSH transports. Distinguish management-channel failures from data-plane failures. Do not promise DPI invisibility.

## Release sequence

| Milestone | Status | Objective |
| --- | --- | --- |
| v0.9.0-rc3 | Published candidate; field failures reported | Investigation and upgrade baseline |
| v0.9.0-rc4 | IN PROGRESS | Product reliability, lifecycle, remaining UX |
| v0.9.0-rc5 | PLANNED after RC4 acceptance | Architecture and maintainability |
| v0.9.0-rc6 | PLANNED after RC5 acceptance | Release hardening and integrated acceptance |
| v1.0.0 | NOT ACCEPTED | First stable release after mandatory gates |

RC5/RC6 labels are provisional milestones, not authorization to expand RC4 or start parallel work. No stable release without explicit acceptance.

## RC4 — Product Reliability (active)

Task: TWP-UX-REDESIGN-02. Resume checkpoint: `c47b36721c6b0f8a04ca1306634d193dfa3e4c97`. Read RC4-RESUME.md in the development workspace; preserve completed work and any valid subsequent progress. The checkpoint is recorded from the engineering handoff, not asserted to be public main HEAD.

Owner testing of RC3 reported missing Caddy and no listeners on ports 80/443 despite an active relay/backend and successful local health checks. Instance creation and healthy status were misleading while public HTTPS/TLS failed. Later Caddy listened on port 80, but strict HTTPS still failed. Bridge enrollment with SSH transport reported PermissionError immediately after transport selection, before remote-address entry. Root causes remain unconfirmed; investigate separately rather than assume permissions or a shared cause.

Prioritize installation reliability over cosmetic UX:
- Automatically detect, install and verify dependencies, executables, permissions, runtime compatibility, filesystem prerequisites and service configuration.
- Propagate failures, detect partial installation, report accurate readiness and provide supported repair or rollback.
- Verify public DNS, valid TLS, public website and end-to-end proxy connectivity. Local HTTP 200 and active units alone do not prove readiness.
- Reproduce and correct Bridge enrollment failures. Preserve expected-refusal handling, meaningful CLI exit codes, localized sanitized errors, remote cleanup and security boundaries.
- Complete operator-facing labels, current CPU percentage, local/remote traffic rates and history, narrow-terminal layouts, RU/EN consistency and accurate degraded/unknown statuses.
- Preserve and finish checkpoint website functionality: custom site installation, default/previous site restoration and supported local web application integration. Preserve existing sites and edits.
- Add a visible Uninstall action and CLI equivalent, with optional retained configuration backups and explicit full project-owned cleanup including managed remote resources. Protect shared dependencies, unrelated services, independently managed sites and administrator SSH access. Report incomplete cleanup honestly.
- Verify existing-install upgrades, repair, simple backup/rollback and clean reinstallation without stale state.

### RC4 acceptance and delivery

Validate the actual release distribution and installer on authorized test infrastructure:

**Fresh OS → Install → Configure → Connect → Manage → Repair → Update → Uninstall → Reinstall.**

Use real VPSs, public DNS and strict TLS. A previously failed installation is investigation evidence, not a clean OS. Test Local mode and both supported Bridge transports, failure paths, upgrade preservation, security boundaries and actual connectivity. Do not manually compensate for installer defects and then report PASS.

Reuse valid existing evidence; rerun affected regression checks. Record PASS / FAIL / NOT_EXECUTED and distinguish real client evidence from synthetic protocol checks. Resolve genuine blockers without broad audit loops or unrelated refactoring.

After successful acceptance: commit and integrate into main, synchronize README/CHANGELOG/ROADMAP/version metadata, create RC4 tag and prerelease, upload matching distribution, installer and SHA-256 files, verify downloaded assets against the accepted commit, and provide one ALL-IN-ONE handoff ZIP with SHA-256 and concise report. Upgrade only previously designated live hosts under the owner's deployment authorization, with rollback and post-upgrade verification. No destructive tests on production.

## RC5 — Architecture & Maintainability (planned)

Reduce technical debt only after establishing the accepted RC4 behavioral baseline. The RC3 review identified a large Bash monolith, dense Python Bridge code, cross-language duplication, mixed presentation/control logic and limited isolated tests. These are engineering concerns, not proof of a new exploitable vulnerability.

- Establish explicit interfaces and regression baselines before extracting functionality.
- Progressively separate the Bash entrypoint, TUI/CLI, instances/profiles, installer, firewall/network, site/TLS, diagnostics, Bridge integration, updater and uninstaller where justified.
- Improve Python readability, package boundaries and testability; choose tooling based on actual needs, not a mandatory language rewrite.
- Consolidate shared contracts where safe: state transitions, paths, locks, validation and error reporting.
- Validate RU/EN translation coverage; add isolated tests for pure logic and state transitions alongside integration tests.
- Separate runtime distribution from developer/audit evidence where compatible with verified packaging.

Acceptance: same supported commands, configuration compatibility, lifecycle behavior and security invariants as RC4; targeted regression and real-environment checks for affected behavior. No feature or transport expansion.

## RC6 — Release Hardening (planned)

- Establish explicitly authorized release signing: pinned trusted keys, signed artifacts, key rotation/revocation policy and practical operator guidance. Retain fail-closed verification and the pinned SHA-256 path. Never publish private signing material.
- Verify version identity across code, documentation, distribution metadata, tags, installers and release assets; verify clean packaging and exact artifact checksums.
- Complete real two-server cold boot, restart and recovery tests for supported Bridge transports, including management-channel loss and data-plane status.
- Complete supported Telegram Desktop, iOS and Android client matrix: connection, media, sleep/reconnect and network changes. Record untested cases explicitly.
- Finish real-kernel firewall, backend exposure, TLS renewal and supported platform/frontend validation. Record actual OS/ABI/kernel scope.
- Perform independent security review of the exact candidate artifact. Consolidate threat model, privilege boundaries, procfs side effects, environment constraints and residual risks.
- Verify install, upgrade, rollback, repair, uninstall and reinstall against the packaged candidate.

Acceptance: all mandatory scope-specific tests executed and passing, no unresolved release-blocking defects, unsupported configurations and non-blocking limitations explicitly documented.

## v1.0.0 — Stable release gate

Release only after explicit acceptance of the final candidate: reliable real-world lifecycle, completed supported client/restart matrix, independently reviewed security boundaries, verified signed release/update path, consistent version identity and matching distribution/installer/checksums. Publish and deploy only within authorized scope.

## Non-negotiable engineering constraints

- Preserve stock MTProxy, supported Local/Bridge architectures, the existing security model and default-safe operation. Caddy is recommended for greenfield; Nginx remains supported within verified scope.
- Preserve six existing DPI mode IDs and pinned nfqws baseline; STOCK default and explicit shared-scope consent. No new DPI methods during RC4–RC6.
- Do not resurrect rejected advanced Stage 3 recovery, LKG, journal or generic exact-state engine. Use bounded operation-local transactions and simple backup-before-update / rollback-to-previous-version.
- Do not relax backend isolation, procfs/credential protection, SSH host identity, TLS verification, locking or update trust to pass tests.
- Protected updater changes require explicit supply-chain authorization. Retain fail-closed behavior until a signed path is accepted.
- No destructive testing or fault injection on live proxy hosts. Authorized test environments and authorized release deployment are distinct.
- Preserve Git history; no force-push or destructive synchronization. Keep release metadata and SHA-256 manifests coherent. Never publish credentials or private runtime evidence.
- Each stage requires a source checkpoint, targeted tests, honest PASS / FAIL / NOT_EXECUTED reporting and one verified delivery archive. Reopen accepted findings only on new evidence.

## Historical checkpoints

| Stage | Status / evidence |
| --- | --- |
| v0.2.9–v0.2.22 / A–H | Historical development; Stage H 98/98 model UX checks |
| v0.2.23 | Rejected after two reproduced P1 defects |
| v0.2.24 | Focused independent acceptance of both P1 corrections, not full RC |
| Bridge Gate 1 | CONDITIONAL GO, two-VPS server-side protocol evidence |
| Bridge Gate 2 | CONDITIONAL ACCEPTANCE: 17 PASS / 0 FAIL / 8 NOT_EXECUTED |
| Gate 3 / v0.2.25 | Development source, default site, operator-reported iOS connection with server-side corroboration; not full client matrix |
| Bridge menu correction | Local regression acceptance; live deployment not proven by that evidence |
| Smart Defaults / v0.2.26 | Historical development before 0.9 candidate series |
| v0.9.0-rc1 / rc2 | Earlier candidates; retain evidence without treating it as acceptance of later changes |

See [ARCHITECTURE.md](ARCHITECTURE.md), [CLIENT-VALIDATION.md](bridge-gate3/CLIENT-VALIDATION.md) and [DEFAULT-SITE.md](bridge-gate3/DEFAULT-SITE.md).

## Retained validation backlog

Retain previous unresolved release checks rather than reopening completed stages: isolated actual nftables transactions (invalid candidates, foreign-table invariance, lifecycle and rollback), systemd unit lifecycle/dependency propagation, actual ENOSPC interruption with state preservation, negative controls for unsafe test environments, external backend-port scans, supported WEB carriers (https, https-lanes, websocket, websocket-lanes), frontend paths, TLS renewal, website preservation and supported platform compatibility. Distinguish real kernel/client behavior from mocks. Earlier localization, Bash error-trap, test dependency and confirmation defects require regression coverage where relevant; do not label them open without checking current code.

## Historical core implementation stages (from the earlier B.1 plan)

| Stage | Scope | Acceptance principle |
| --- | --- | --- |
| **C1 — state and profiles** | Correct profile selection/clobbered globals, atomic profile/backend persistence, rotation races, local lifecycle locks, port allocation | No wrong target, lost secret, partial state or false success |
| **C2 — relay lifecycle** | Relay binary update, restart/health failure rollback, instance lifecycle failure propagation | Previous working binary/state retained on failure |
| **D — frontend / TLS** | Transactional Caddy managed markers, safe Nginx LE issuance/renewal, candidate validation, rollback | Existing website and TLS survive failed changes |
| **E — operations / diagnostics** | TUI EOF/default-no, read-only diagnostic timeouts, truthful status, logs/report handling | No false-green output, hangs or accidental yes |
| **F — updater / supply chain** | Explicitly authorized Stage 4 updater changes, lock cleanup, provenance/signatures or strong pinned artifact verification, rollback | Trusted, verifiable update with prior-version recovery |
| **G — hardening** | Privilege boundaries, config validation, ownership, bounded resources, remaining confirmed audit backlog | Safe defaults and predictable degradation |
| **H — user experience** | Main-menu Anti-DPI, guided quick setup, advanced controls, actionable statuses, RU/EN, desktop/mobile guidance | Novice usability without bypassing safety gates |

Historical stage IDs and acceptance criteria are retained as reference, not authorization to reopen completed stages. Only reproducible new blockers justify further changes before stable.

## Deferred research and features

Multi-node / multi-profile expansion, multiple exits, load balancing, automatic failover, alternate backends, lightweight Exit, new transports and DPI redesign remain outside the stable-release path. Site generator and additional templates beyond RC4's authorized site lifecycle are also deferred. See [roadmap-test.md](../roadmap-test.md). Consider only after stable acceptance and separate authorization.

## Historical roadmap notes (kept for continuity)

The earlier v0.2.6–v0.2.9 baseline delivered Caddy + HTTPS + stock MTProxy, systemd credential/AF_NETLINK fixes, isolation audit, compact diagnostics, field reboot/autostart checks, manager update channel and TLS/listener checks.

Earlier planned field tests remain relevant: `https-lanes`, `websocket`, `websocket-lanes`, Nginx + Let's Encrypt, large transfers, sleep/network switch, backend/relay crash, and external backend-port scans. These are incorporated into the client/lab matrix above.

The earlier `0.3 experiment branch` idea (`stock-mtproxy`, `telemt-direct`, `telemt-middle-end`) is **deferred research**, not an approved additional backend for the current 1.0 path. Only evaluate after the stock baseline and WEB/decoy roadmap are proven.
