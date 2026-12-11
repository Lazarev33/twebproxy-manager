# TWebProxy Manager — Development Roadmap

Updated: 2026-12-11. RC2 continuation after the SSH Bridge experiment. Preserve the RC1 recovery baseline; complete the pending transport, relay and migration work before deployment approval.

2026-11-02 field continuation: real two-host OS reboot/recovery and clean
Debian12/Ubuntu22.04 local installs are now exercised. Three platform compatibility
blockers are corrected without policy/topology changes; public Quick ACME/site
passes while its complete native public-IP Telegram journey remains unconfirmed.
See [RC1-FIELD-ACCEPTANCE.md](RC1-FIELD-ACCEPTANCE.md) and the final handoff matrix
for application results and remaining gates. This remains unpublished RC1,
not an accepted stable release; deferred experiments remain deferred.

## Active development — December 2026

**Decision:** resume engineering from accepted RC1 source `8d7b131d2c1fc0aac3d667aa1a992577de335720` (PR #1, `release-prep/v0.2.26-beta`). Keep that exact checkpoint available. The next candidate is provisionally `0.9.0-rc2`; verify numeric version and updater ordering semantics before changing version metadata. No runtime release or deployment is performed by this documentation change.

Current local engineering checkpoint: `9e620c88c7fe5d2ea1f772aa9fef9d586b97e04e` (owner-provided verified checkpoint bundle; not yet published on GitHub). Development is paused at the owner's instruction. [December status and evidence boundaries](DEC2026-STATUS.md) is the authoritative continuation summary. PR #1 remains unmerged; RC2 deployment is NO-GO at this checkpoint.

### Current evidence and problem

- November field acceptance: 74 PASS / 3 FAIL / 10 NOT_EXECUTED. The three recorded FAILs concern unsuitable lab conditions; no unresolved reproduced product blocker was established in that scoped review. Public two-host reboot/recovery and operator-confirmed iOS/PC traffic with the four existing carriers are retained evidence, not a fresh December certification. See [RC1 field acceptance](RC1-FIELD-ACCEPTANCE.md).
- On 2026-12-11 the owner reports that affected Android users have lost connectivity while iPhone continues working. Exact client builds, WebView versions, network conditions and failure layer are not yet established. November Android acceptance was not executed. Do not equate this symptom with a confirmed server defect or a proven network-filtering mechanism.
- Published RC1 pins official relay `2873a08806d6e4d84830b9b5c4b0ec0f46af91f8` (2026-08-18). The reviewed official head `c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8` (2026-09-29) is 14 commits ahead. The local RC2 checkpoint integrates the reviewed revision; final runtime validation is pending.
- Android 13.4.4 introduced per-account server-config selection of the Rust MTProto engine; 13.4.6 was the latest reviewed source (2026-12-08). The engine-mode documentation says its native WEB/HTTP transports are not used by the Android integration. The current Java WEB adapter also has a Base64 fallback absent from the initial POC assumptions. Investigate actual routing and compatibility; do not assume the engine is enabled on affected accounts or that it caused the failure.

### P0 — TWP-DEC2026-03: SSH Bridge transport and connection recovery

The owner has selected OpenSSH TCP Forwarding as an additional managed interserver transport, retaining WireGuard as the default. Isolated two-host PoC and component-level protocol evidence exist; the full product lifecycle remains unfinished. No automatic cross-transport failover in this milestone.

1. Resume from the saved local checkpoint. Reconcile this documentation-only remote update without discarding local work; regenerate manifests after integration. Do not restart the PoC phase or overwrite the remote branch by force.
2. Highest priority: supported RC1-to-RC2 migration across Entry and Exit agent versions. Keep digest and identity verification, existing profiles/credentials/links, security boundaries and a tested rollback path. The current safe digest-mismatch refusal is a deployment blocker, not permission to bypass verification.
3. Finish actual clean provisioning, management RPC, explicit switching and rollback, repair, rotation/revocation, removal and reconnection/reboot tests. Preserve separate management/data-plane credentials and the existing public frontend and stock MTProxy contract.
4. Investigate intermittent management SSH and the original transport outage separately. Complete functional WireGuard protocol validation; the isolated fresh handshake does not explain the old outage. Restore a healthy Bridge before attributing failures to Android.
5. Integrate with DEC2026-01, rerun affected tests on the final candidate, verify four WEB carriers and prepare a reversible owner-approved recovery/migration procedure. No deployment, stable publication or main merge without separate approval.

**Status:** SSH technical feasibility demonstrated; integrated RC2 not accepted. See [checkpoint status](DEC2026-STATUS.md) for precise measurements and pending gates.

### P0 — TWP-DEC2026-01: Upstream Synchronization & Android Compatibility

Partially implemented in the saved RC2 checkpoint, with real KVM relay migration/rollback and interruption evidence. Complete remaining integration and genuine client validation jointly with DEC2026-03; reuse scoped results rather than restarting the milestone.

1. Establish the exact running manager/relay identities, relevant settings and sanitized service health. Collect affected-device Telegram build, Android/WebView provider/version, network type and failure time with consent; compare real Android and iOS on equivalent conditions where available. Distinguish application/WebView initialization, DNS/TLS/HTTP, relay session establishment and backend reachability. Use available real clients or an appropriate Android test environment; label synthetic evidence and unavailable tests honestly. Preserve the working iOS setup.
2. Review upstream protocol, Android adapter, Rust-engine integration and relevant relay commits. Reproduce the actual compatibility problem where possible. If the root cause belongs upstream, document evidence and prepare a minimal upstream issue/reproducer without private connection data.
3. Integrate the validated official relay revision using the manager's existing install/update/repair paths. Do not simply change `TPROXY_INSTALL_COMMIT` or run the standalone upstream installer over managed installations. The current `write_instance_config()` and `relay_update_apply()` must be assessed against new persistent token-key requirements, compatible configuration and per-instance systemd credentials.
4. Implement safe, bounded relay migration and rollback across binary, configuration and required credential state. Preserve existing profile identity, keys, connection links, site edits, TLS and backend mapping. Follow upstream token lifecycle requirements; ensure secrets remain private and the new key survives restart, repair and update. Reuse accepted manager-distribution transaction mechanisms where appropriate; do not revive the abandoned generic recovery engine.
5. Validate both clean installation and upgrade of existing local and Bridge instances, the existing four carriers, Caddy/Nginx and failure/rollback paths. Compare with RC1; application tests are distinct from transport probes. No automatic broad changes to client settings or service policies.
6. Deliver one verified ALL-IN-ONE ZIP and SHA-256, source commit, upstream provenance, targeted regression results, actual client evidence, residual limitations and GO / CONDITIONAL GO / NO-GO recommendation. Repair reproduced defects autonomously; do not halt at a research-only report when a safe in-scope implementation is feasible.

**Exit criterion:** a compatible, reproducibly built candidate with safe install/update/rollback; no regression of the proven iOS/PC or Bridge baseline. Android recovery must be demonstrated by a real client or explicitly remain unverified/unresolved; an emulator or synthetic probe is not a substitute for missing field evidence. No claim that an upstream upgrade alone solves the December symptom.

### P1 — TWP-DEC2026-02: Connection Reliability & Diagnostics

Fold incident-specific diagnostics into DEC2026-03 now; defer broader measurement improvements until the integrated candidate is ready.

- Extend existing CLI/TUI diagnosis with independently meaningful DNS, TLS, site, relay, MTProxy and Bridge results; separate service readiness from actual client success. Identify version/health evidence and timestamp operator-confirmed client checks.
- Add a bounded, privacy-preserving diagnostic export: versions, error categories, aggregate counters and resource usage, not secrets, connection links, token-bearing URLs, client messages or raw personal traffic.
- Measure session recovery after sleep, network changes, idle periods and service restarts; evaluate memory/CPU, queue/stream limits and cleanup, and MTProxy material-refresh interruptions. Reuse upstream fixes and existing evidence. Implement improvements supported by reproducible defects or measurable benefits.
- Keep default behavior safe and the RU/EN interface simple. Avoid speculative tuning or new protocols.

### P2/P3 — Bridge evolution and optional improvements

These are future priorities, not permission to implement all archived designs during P0/P1. The first accepted stable release or a separate owner decision is required to reopen each structural research gate.

| Priority | Direction | Boundary |
| --- | --- | --- |
| P2 | Multi-Profile | Research against the selected Bridge architecture; preserve profile isolation and lifecycle |
| P2 | Linux compatibility | Test dependencies and security prerequisites on each claimed platform; core and Bridge matrices remain separate |
| P2 | Lightweight Foreign Exit | Architecture research only; compare against the existing proven Bridge before choosing a design |
| P3 | Multi-Exit | Deferred until earlier architecture and profile gates |
| P3 | Site Manager | Usability and website management, preserving deployed edits |
| Parked | Full Go/Zig rewrite, replacement backends, other new transport experiments | No current implementation authorization; SSH Bridge is the explicit DEC2026-03 exception |

See [roadmap-test.md](../roadmap-test.md) for preserved proposals and their prerequisites. In particular, do not change the existing Bridge topology merely to investigate Android.

### Release integration — next RC then stable

Use one integrated review of the next candidate instead of repeated whole-project correction passes. Reuse the RC1 archive and valid previous tests; rerun affected regression scope and prioritize actual blockers. Publish a candidate only after owner approval, with its precise verified scope and known limitations. Keep Android, fresh direct-public-IP Quick Setup, unavailable client/network variants and actual future certificate renewal explicit when not executed; do not require indefinite repetition merely because a test device is unavailable. A persistent client failure is a real unresolved issue, not a cosmetic checklist gap. Stable `1.0.0` requires a separate acceptance decision after field experience. Do not promote a prerelease through the stable auto-update channel.

### Technical references (reviewed snapshots)

- [Upstream relay comparison](https://github.com/telegramdesktop/tproxy-server/compare/2873a08806d6e4d84830b9b5c4b0ec0f46af91f8...c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8)
- [Protocol](https://github.com/telegramdesktop/tproxy-server/blob/c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8/PROTOCOL.md), [Android POC](https://github.com/telegramdesktop/tproxy-server/blob/c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8/ANDROID.md), [upstream migration and hardening](https://github.com/telegramdesktop/tproxy-server/blob/c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8/HARDENING.md)
- [Android 13.4.4 engine change](https://github.com/TelegramMessenger/Telegram-Android/commit/7606ec2c479e52973bb7f6bee76ce30dfa925370), [13.4.6 engine documentation](https://github.com/TelegramMessenger/Telegram-Android/blob/4a0740dc2a41e53bbb563eee9dafdcf3999bb8d7/TMessagesProj/jni/tgnet/ENGINE_MODE.md), [13.4.6 WEB adapter](https://github.com/TelegramMessenger/Telegram-Android/blob/4a0740dc2a41e53bbb563eee9dafdcf3999bb8d7/TMessagesProj/src/main/java/org/telegram/utils/proxy/WebProxyTransport.java)
- [AndroidX WebViewFeature](https://developer.android.com/reference/androidx/webkit/WebViewFeature)
- [Project architecture](ARCHITECTURE.md), [complete-distribution updates](DISTRIBUTION-UPDATES.md), [RC1 field evidence](RC1-FIELD-ACCEPTANCE.md)

## Repository publication and evidence

**RC2 continuation:** preserve the Gate 3 public frontend/backend placement and security invariants; DEC2026-03 explicitly authorizes adding SSH as a second interserver transport. Owner-authorized SSH/root engineering access on designated project infrastructure remains available; this document does not grant blanket live deployment or destructive experimentation. Use disposable environments for destructive tests, preserve recoverability of existing installations, and obtain owner approval for release/deployment. Structural experiments remain gated by [roadmap-test.md](../roadmap-test.md).


GitHub `main` now contains **v0.2.25-beta** with `bridge/`, `sites/` and the Bridge TUI refusal correction; it is development source, not a stable Release. The focused v0.2.24 backend isolation/procfs P1 fixes were accepted independently for their scope; v0.2.23 was rejected. Bridge Gate 1 was CONDITIONAL GO, Gate 2 CONDITIONAL ACCEPTANCE (17 PASS / 0 FAIL / 8 NOT_EXECUTED). Gate 3 includes a public test site/TLS and operator-reported iOS 13.1.2 connection with server-side corroboration, not independent end-to-end file integrity proof or full client acceptance.

## Product goal

A dependable, easy-to-operate manager for Telegram native WEB Proxy: official `telegramdesktop/tproxy-server` + stock MTProxy, HTTPS/WebSocket transports, Caddy/Nginx, a real public website on the same hostname, optional carefully scoped anti-DPI methods, secure updates and meaningful diagnostics.

Two supported user journeys:
- **Quick setup:** domain → HTTPS → real website → WEB proxy → client connection information, with safe defaults.
- **Advanced administration:** instances, profiles, keys, carriers, backend isolation, diagnostics, certificates, optional anti-DPI and rollback.

Keep the public website genuinely functional; do not claim that HTML alone can hide the server's IP, SNI, TLS fingerprint or traffic characteristics. Do not promise complete DPI invisibility.

## Current checkpoints and release status

| Stage | Status | Remaining limitations |
| --- | --- | --- |
| v0.2.9–v0.2.22 / A–H | Historical development | Stage H 98/98 model UX checks |
| v0.2.23 | REJECTED | Two reproduced P1 issues |
| v0.2.24 | FOCUSED ACCEPTANCE | Both P1 corrections, not full RC |
| Bridge Gate 1 | CONDITIONAL GO | Two-VPS WG/TCP and server protocol |
| Bridge Gate 2 | CONDITIONAL ACCEPTANCE | 17 PASS / 0 FAIL / 8 NOT_EXECUTED |
| Gate 3 / v0.2.25 | DEVELOPMENT SOURCE IN MAIN | Default site, Bridge and operator-reported iOS test |
| Bridge menu fix | LOCAL REGRESSION PASS | Not confirmed deployed on RU Entry |
| Smart Defaults / TUI | UNPUBLISHED v0.2.26-beta CANDIDATE | Safe defaults/presets implemented; focused confirmation/localization/ERR corrections; no live deployment |
| First RC | 0.9.0-rc1 FIELD CHECKPOINT / CONDITIONAL GO FOR PRE-RELEASE | Public two-host recovery, iOS/PC four-carrier operator evidence; Android and other explicit gaps; see RC1-FIELD-ACCEPTANCE.md |
| December compatibility (01) | IMPLEMENTED IN PART / VALIDATION OPEN | Relay migration KVM evidence; full integration and Android cause unresolved |
| SSH Bridge (03) | TECHNICAL PoC GO / RC2 DEPLOYMENT NO-GO | Local checkpoint; agent migration, full lifecycle and final validation open |

Current tasks: complete the December P0 milestones above, with the explicitly authorized additional SSH transport; preserve the existing client-facing path. Reuse completed RC1 evidence. Structural changes remain deferred to [roadmap-test.md](../roadmap-test.md). See [ARCHITECTURE.md](ARCHITECTURE.md) and [CLIENT-VALIDATION.md](bridge-gate3/CLIENT-VALIDATION.md).

## Non-negotiable engineering constraints

- Use owner-authorized SSH/root access for necessary engineering on designated hosts; preserve live recoverability and coordinate interruptions. Destructive fault injection belongs only on disposable hosts. No unrelated changes or unapproved production deployment.
- No resurrection of rejected advanced Stage 3 recovery, LKG, journal or generic exact-state engine. Use bounded, operation-local transactions and the simple backup-before-update / rollback-to-previous-version approach.
- Preserve stock MTProxy as the backend baseline; Caddy is the recommended greenfield frontend, Nginx remains supported for existing setups.
- The six existing DPI mode IDs and pinned nfqws binary remain stable until a separately approved change.
- Anti-DPI on local outgoing IPv4 TCP:443 may affect unrelated services on the same IP. STOCK default; explicit shared-scope consent; no automatic aggressive DPI changes.
- Preserve the accepted complete-distribution updater contract. Change it only as necessary for an authorized milestone and test affected integrity/rollback paths.
- Any new runtime candidate has coherent `VERSION`, `MANAGER_VERSION`, release label, updater ordering and component/source manifests. Documentation-only commits do not change runtime version.
- Every stage requires its own source checkpoint, targeted tests, error-path evidence and honest PASS / FAIL / NOT_EXECUTED reporting. No claim of kernel behavior from mocks alone.
- No unreviewed merge, push to `main`, automatic deployment or release from an engineering checkpoint.
- **Release-first freeze:** DEC2026-03 is the bounded exception for an additional SSH transport and the migration/diagnostic changes it requires. Preserve WireGuard and stock MTProxy placement; no unrelated policy routing/NAT, trust-boundary relaxation, Multi-Profile, Multi-Exit or other transport redesign before separate approval. Experimental designs: [roadmap-test.md](../roadmap-test.md).

## Historical work: Bridge Gate 3, TUI and RC

Actual Bridge route: RU HTTPS front end → tproxy-server → loopback TCP forwarder → WireGuard → private stock MTProxy on Foreign Exit → Telegram DC. The website and one client link remain on RU Entry. The local single-VPS mode is retained.

The November field checkpoint subsequently covered real two-host reboot/recovery, local platform corrections and operator-confirmed iOS/PC use. Remaining limitations are retained in RC1-FIELD-ACCEPTANCE.md. Keep synthetic protocol evidence distinct from genuine application tests and operator reports.

Smart Defaults is implemented in the unpublished v0.2.26-beta candidate: input inventory, safe defaults/presets, Advanced mode and explicit security/destructive approvals. The focused correction pass fixes restore affirmatives, localization audit, CLI ERR handling and standalone test dependencies. Existing six DPI methods/defaults and the working network path are unchanged. Public Quick TLS, a new two-VPS deployment and application tests are not claimed for this candidate.

Do not conflate a GitHub development source commit with a stable signed Release or trusted automatic update. Prior accepted P1 corrections need a new reproducer before reopening.

## v0.2.26 bounded integration result

The corrected Smart Defaults candidate is integrated for review; it is not in
main or a stable Release. The original pre-RC reproduced PRERC-UPDATE-01:
script-only self-update left the newly pinned Bridge bundle absent. A subsequent
explicitly authorized distribution/updater correction implements authenticated
complete runtime delivery, versioned components, transaction-local crash undo
and verified offline rollback. Genuine Ubuntu24.04 KVM upgrade/failure tests are
recorded separately from models. Legacy v025 requires a verified full-distribution
bootstrap; passing a new bare script fails health and rolls back. See
[current update acceptance](PRERC-UPDATE01-RESULT.md) and the retained
[initial pre-RC scope](PRERC-v0.2.26.md). PR1 was moved to ready for review in November without merging; December development returns it to draft. Later field
results and remaining gaps are recorded in RC1-FIELD-ACCEPTANCE.md. Release-first network/
security freeze remains in force except for the explicit DEC2026-03 SSH transport scope; other roadmap-test proposals remain deferred; this is not a
general Stage3 recovery system or a new topology.

## Historical low-risk corrections — no network architecture changes

The following earlier correction scope is retained as historical reference. December P0/P1 above now takes precedence; the following describes historical RC1 scope. Preserve the local single-VPS mode and the existing WireGuard option while completing the authorized SSH option:

- Align explicit `yes`/`да` confirmation handling without changing safe default-no and EOF behavior.
- Fix user-facing RU/EN localization errors and require `tests/localization-static-audit.sh` PASS.
- Eliminate the reproduced `pop_var_context` CLI error-trap noise without changing real exit codes, structured outputs or the tested Bridge menu recovery.
- Make Bridge menu tests reproducible from a clean source checkout with isolated, verified dependencies or narrowly scoped test doubles; do not require global `pip install`.
- Correct misleading manager-update guidance, while retaining signing/key/SHA verification requirements.
- Complete authorized **TUI & Smart Defaults**: fewer unnecessary inputs, safe presets, preserved Advanced path, explicit SSH host-key verification, approval and STOCK/default-no behavior.
- Improve **read-only compatibility preflight** messages for Python ABI, active swap, systemd/BPF/procfs, DNS/TLS and occupied ports. Do not relax security, switch off swap, install new backend stacks or silently broaden OS support.
- Finish existing real-client, TLS, reboot, site preservation and backend-exposure acceptance on isolated approved hosts. Report PASS/FAIL/NOT_EXECUTED exactly.

**Acceptance:** bounded RED/GREEN regressions, no changed runtime topology, no lost profiles or settings, no changed firewall/routing/daemon policy, one complete tested source ZIP and SHA-256 manifests. Cosmetics do not block the release. An actual new safety/state regression requires reproduction before correction.

## Retained disposable Linux regression requirements

Use a separate sacrificial Linux VM/host with an isolated firewall/network, root test privileges and controlled test filesystems. **Never use the live Telegram proxy VPS.**

- Actual nft kernel transactions: valid replacement, invalid candidate, deliberately failed batch, initial install, zero/one/multiple backends, foreign table invariance, restart/reload/uninstall behavior, postconditions.
- Actual systemd unit lifecycle: normal start/reload/restart/stop and dependency propagation; no unexpected service disruption during routine firewall rebuilds.
- Actual DPI verifier with nft JSON and rendered rules (F12); six existing modes and scope collisions.
- Actual ENOSPC interruption using an isolated filesystem or mount namespace; state preservation and truthful test result.
- Negative control: prove test runner refuses unsafe environments.

Record commands, pre/post states, exit codes and exact environment. An unavailable test is NOT_EXECUTED, not PASS. Reuse valid historical results for unchanged components; actual kernel/systemd validation remains required when an affected security or lifecycle behavior changes.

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

## Existing WEB transport and Anti-DPI acceptance

Validate **existing** `https`, `https-lanes`, `websocket`, `websocket-lanes` and the six shipped Anti-DPI modes without changing their public contract or defaults. Official relay compatibility/security fixes and the explicitly authorized SSH interserver transport are in scope for P0; unrelated transport experiments are not. STOCK remains default and shared-IP consent remains mandatory. Run real Telegram Desktop/Android/iOS connection, media, sleep/reconnect and failure-path tests. Distinguish systemd/TLS/relay readiness from genuine client success; mark unexecuted cases NOT_EXECUTED.

New carrier/protocol experiments, alternate backends, `base_path`, CDN changes, nfqws2 and aggressive DPI redesign are archived in [roadmap-test.md](../roadmap-test.md) until after stable release and a separate authorization.

## Website: bundled default and future Site Manager

**Implemented:** `sites/podmoskovye/` provides the fixed default «Культурные маршруты Подмосковья»; Quick Setup uses it, and repair preserves edited deployed sites. Custom directories and loopback upstream sites remain available. [DEFAULT-SITE.md](bridge-gate3/DEFAULT-SITE.md).

**Before stable:** preserve the installed bundled site, custom sites and existing edits; only low-risk UI/docs corrections. New templates, upload/edit/generator and broader site lifecycle are deferred to [roadmap-test.md](../roadmap-test.md). HTML does not hide IP, SNI or TLS characteristics or guarantee DPI bypass.

## Release candidate and v1.0 gates

After implementation milestones, perform an **integrated validation campaign** instead of repeated all-project audit loops after every small stage:

- Fresh Debian/Ubuntu installs and safe upgrades preserving existing profiles and sites.
- Disposable kernel nft/systemd/ENOSPC failure injection and reproducible test isolation.
- Independent code/security review of real candidate artifacts; every confirmed blocker has a reproducer and a regression test.
- Four WEB carriers, desktop and eligible mobile client matrix, sleep/reconnect, media transfer, firewall external scans, cert renewal and restart/crash behavior.
- Real website and WEB bridge coexistence on a single hostname, no secrets in publicly served content.
- TUI RU/EN, 40/80/120-column terminal behavior, installation, logs, errors and rollback.
- Supply-chain and artifact checks: exact pinned dependencies, manifests, reproducible version identity, rollback.
- Preserve the `0.9.0-rc1` checkpoint, prepare the next versioned RC, then `1.0.0` only with explicit acceptance. Retain the December release decision and documented limitations above.

## Historical roadmap notes (kept for continuity)

The earlier v0.2.6–v0.2.9 baseline delivered Caddy + HTTPS + stock MTProxy, systemd credential/AF_NETLINK fixes, isolation audit, compact diagnostics, field reboot/autostart checks, manager update channel and TLS/listener checks.

Earlier planned field tests remain relevant: `https-lanes`, `websocket`, `websocket-lanes`, Nginx + Let's Encrypt, large transfers, sleep/network switch, backend/relay crash, and external backend-port scans. These are incorporated into the client/lab matrix above.

The earlier `0.3 experiment branch` idea (`stock-mtproxy`, `telemt-direct`, `telemt-middle-end`) is **deferred research**, not an approved additional backend for the current 1.0 path. Only evaluate after the stock baseline and WEB/decoy roadmap are proven.

## Historical owner-authorized RC1 checkpoint

The November target was **0.9.0-rc1**, not publication of 1.0.0. Work continued from
446032d and reuse accepted UPDATE01/Gate1–3 evidence. The clean Foreign bootstrap
permissions correction and bounded real KVM checks are recorded in
[FINAL-RC-ACCEPTANCE.md](FINAL-RC-ACCEPTANCE.md). This does not authorize a merge,
stable release or experiments from roadmap-test.md. Unavailable application,
public deployment and platform checks remain explicit in the acceptance matrix.

The current corrected RC has an operator-confirmed iOS HTTPS application test:
VPN then mobile without VPN, messages in both directions, media and a file.
Server observations are corroboration, not a replacement for that report.
Exact client version and full relaunch were not confirmed in that test. Later field acceptance is recorded in RC1-FIELD-ACCEPTANCE.md; December work is governed by the active development section above.
