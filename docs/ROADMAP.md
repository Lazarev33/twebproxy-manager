# TWebProxy Manager — Development Roadmap

Updated: 2026-12-12.

## Product goal and status

A dependable, self-contained manager for Telegram native WEB Proxy: official tproxy-server, stock MTProxy, a real public HTTPS website, local single-VPS operation and optional managed foreign nodes. Quick Setup should require minimal technical input; Advanced mode remains available.

Published prerelease is v0.9.0-rc4 ([release](https://github.com/Lazarev33/twebproxy-manager/releases/tag/v0.9.0-rc4), source `b3dab89b2c816919bed5764bf83ba417346071af`; VERSION is 0.9.0). RC4 is CONDITIONAL GO: engineering delivery and deployment reported complete, initial owner feedback positive, final client/UX acceptance pending. Preserve the existing Local and Bridge architectures, including WireGuard and SSH transports. Distinguish management-channel failures from data-plane failures. Do not promise DPI invisibility.

## Release sequence

| Milestone | Status | Objective |
| --- | --- | --- |
| v0.9.0-rc3 | Published candidate; field failures reported | Investigation and upgrade baseline |
| v0.9.0-rc4 | PUBLISHED / CONDITIONAL GO | Product reliability, lifecycle, remaining UX; operator acceptance pending |
| v0.9.0-rc5 | PLANNED after RC4 acceptance | Architecture and maintainability |
| v0.9.0-rc6 | PLANNED after RC5 acceptance | Release hardening and integrated acceptance |
| v1.0.0 | NOT ACCEPTED | First stable release after mandatory gates |

RC5/RC6 labels are provisional milestones, not authorization to expand RC4 or start parallel work. No stable release without explicit acceptance.

## Review synthesis and scope decisions

The consolidated RC3 review separates reported functional failures, maintainability debt, unverified risks and deliberate product limits. Review observations are inputs to engineering, not independent proof of vulnerabilities or current RC4 failures. Reproduce relevant defects on the actual revision; do not reopen accepted work without new evidence.

- RC4: resolve reported install/readiness/enrollment failures and complete the ordinary operator lifecycle. Preserve truthful errors and supported platform constraints.
- RC5: reduce coupling across presentation, orchestration, node execution, provisioning and runtime supervision. Preserve externally observable behavior and security boundaries rather than simply splitting large files.
- RC6: finish authenticated distribution and integrated real-world acceptance. Investigate credible security findings promptly at any stage; confirmed release-blocking vulnerabilities must not be deferred by milestone labels.
- Post-1.0: consider scaling only under separate authorization. A trusted Exit, single-node/single-profile Bridge and limited Linux scope are deliberate current constraints, not bugs by themselves.

Preserve Local and Bridge as first-class modes; maintain the official proxy components, separate management/data paths, UUID ownership, typed node operations, bounded jobs/receipts, PARTIAL cleanup, safe defaults and fail-closed behavior. Do not equate UNKNOWN with failure, a clean code layout with security, or pinned source commits with reproducible builds.

## RC4 — Product Reliability (published; conditional acceptance)

Task: TWP-UX-REDESIGN-02. Resume checkpoint: `c47b36721c6b0f8a04ca1306634d193dfa3e4c97`. Read RC4-RESUME.md in the development workspace; preserve completed work and any valid subsequent progress. The checkpoint is recorded from the engineering handoff, not asserted to be public main HEAD.

Owner testing of RC3 reported missing Caddy and no listeners on ports 80/443 despite an active relay/backend and successful local health checks. Instance creation and healthy status were misleading while public HTTPS/TLS failed. Later Caddy listened on port 80, but strict HTTPS still failed. Bridge enrollment with SSH transport reported PermissionError immediately after transport selection, before remote-address entry. Root causes remain unconfirmed; investigate separately rather than assume permissions or a shared cause.

Prioritize installation reliability over cosmetic UX:
- Automatically detect, install and verify dependencies, executables, permissions, runtime compatibility, filesystem prerequisites and service configuration. Expose unsupported OS/CPU/Python combinations before mutation with actionable messages; the RC3 Bridge launcher is limited to x86_64 CPython 3.12/3.14. Do not silently broaden compatibility or substitute incompatible dependencies.
- Propagate failures, detect partial installation, report accurate readiness and provide supported repair or rollback.
- Verify public DNS, valid TLS, public website and end-to-end proxy connectivity. Local HTTP 200 and active units alone do not prove readiness.
- Reproduce and correct Bridge enrollment failures. Preserve expected-refusal handling, meaningful CLI exit codes, localized sanitized errors, remote cleanup and security boundaries. Distinguish an operation's failure from successful return to the menu; never represent a failed operation as successful.
- Preserve noninteractive command behavior. Explicitly identify prerequisites and required input; do not unexpectedly invoke an interactive setup wizard from a noninteractive operation. Fix demonstrated functional defects only, not the general controller/UI refactor.
- Complete operator-facing labels, current CPU percentage, local/remote traffic rates and history, narrow-terminal layouts, RU/EN consistency and accurate degraded/unknown statuses. Explain UNKNOWN/WARNING and practical next steps without inventing metrics. Verify sanitized errors and support bundles on changed paths; any reproduced secret exposure is a blocker.
- Preserve and finish checkpoint website functionality: custom site installation, default/previous site restoration and supported local web application integration. Preserve existing sites and edits.
- Add a visible Uninstall action and CLI equivalent, with optional retained configuration backups and explicit full project-owned cleanup including managed remote resources. Protect shared dependencies, unrelated services, independently managed sites and administrator SSH access. Report incomplete cleanup honestly.
- Verify existing-install upgrades, repair, simple backup/rollback and clean reinstallation without stale state.

### RC4 acceptance and delivery

Validate the actual release distribution and installer on authorized test infrastructure:

**Fresh OS → Install → Configure → Connect → Manage → Repair → Update → Uninstall → Reinstall.**

Use real VPSs, public DNS and strict TLS. A previously failed installation is investigation evidence, not a clean OS. Test Local mode and both supported Bridge transports, failure paths, upgrade preservation, security boundaries and actual connectivity. Do not manually compensate for installer defects and then report PASS.

Reuse valid existing evidence; rerun affected regression checks. Record PASS / FAIL / NOT_EXECUTED and distinguish real client evidence from synthetic protocol checks. Resolve genuine blockers without broad audit loops or unrelated refactoring.

After successful acceptance: integrate current main documentation without overwriting subsequent owner-approved updates, commit and integrate into main, synchronize README/CHANGELOG/ROADMAP/version metadata, create RC4 tag and prerelease, upload matching distribution, installer and SHA-256 files, verify downloaded assets against the accepted commit, and provide one ALL-IN-ONE handoff ZIP with SHA-256 and concise report. Upgrade only previously designated live hosts under the owner's deployment authorization, with rollback and post-upgrade verification. No destructive tests on production.

### RC4 execution checkpoint — 2026-12-12

The RC4 continuation reproduces and corrects frontend prerequisite, enrollment callback and Quick Setup result propagation defects. Measured monitoring, website operations and supported uninstall/reinstall are implemented. Ubuntu 24.04 fresh-image public TLS, native Local protocol and both real two-host transports have separate evidence. Device-level RC4 UX/application acceptance remains operator-dependent. See [RC4 acceptance](rc4/ACCEPTANCE.md). Final release source: `b3dab89b2c816919bed5764bf83ba417346071af`. The final engineering matrix reports 27 PASS / 1 FAIL / 4 NOT_EXECUTED, 126 Python tests and 80 state/port checks passed. The retained QEMU/NAT protocol timeout is not a PASS; separate native and two-host protocol probes passed. A single fresh-OS direct-public-IPv4 protocol scenario, broader client/platform/reboot verification and natural renewal remain unexecuted. The owner reported initial operation was satisfactory; final acceptance is not implied. The original RC3 incident root causes could not be established from missing historical logs.

## RC5 — Architecture & Maintainability (planned)

Start only after an accepted RC4 behavioral baseline. The review identifies a large Bash monolith, dense Python Bridge components, duplicated policy, mixed presentation/control logic, generated executables, build-on-host provisioning and several independent upgrade paths. These are engineering concerns and hypotheses about failure modes, not proof of new exploitable vulnerabilities.

Target logical layers: CLI/TUI and localization → management core and explicit operation contracts → lifecycle, profiles, Bridge, frontend, backend, DPI, updates and diagnostics → narrowly scoped common contracts and Linux infrastructure. Prefer incremental extraction with compatible entrypoints. Consider a Python management core with thin Bash bootstrap, but choose the language and migration strategy based on evidence from RC4; no mandated rewrite or all-purpose shared privileged library.

### RC5-A — Baseline and contracts

Inventory current commands, state schemas, resource ownership, privileges, dependency graph, operation results, rollback behavior and supported platform scope. Capture regression baselines and define stable contracts before modifying structure. Retain the proven security and lifecycle invariants.

### RC5-B — Presentation and common foundations

Separate input/confirmation, output/translation and orchestration. Noninteractive operations must not start interactive wizards. Define structured operation outcomes, error categories, state transitions and RU/EN coverage. Consolidate validation, safe filesystem operations, locks, redaction and resource identity only where equivalent trust and privilege boundaries permit; avoid coupling updater privileges to unrelated network operations.

#### Focused operator setup improvements (owner request, 2026-12-12)

Owner's subsequent RC4 terminal observation: Advanced / manual setup, with the bundled site and Caddy selected, already displays an email prompt labelled “Email для Let’s Encrypt:”. Quick Setup does not display that prompt in the supplied earlier transcript. Reuse and unify the existing input and validation logic where appropriate instead of implementing another independent ACME workflow. Inspect actual behavior before refactoring; the prompt alone does not establish correct contact registration, storage or renewal. Use provider-appropriate ACME wording, shared validation and configuration contracts across interactive setup paths; do not require ACME contact input for manual certificates that do not use ACME.

- Quick Setup: immediately after accepting the hostname, explicitly ask the operator for their own ACME contact email. Explain its purpose in RU/EN, validate a nonempty address and allow correction before mutation. Allow an explicit empty/skip choice only where the selected ACME provider and workflow support it; otherwise explain why an address is required. Never silently substitute a developer or previous operator address.
- Pass the chosen contact to the supported automatic certificate issuance path (Caddy or Nginx/Certbot as applicable), persist the operator-selected setting with appropriate access controls, and provide a supported way to inspect/change it. Verify the actual ACME account/contact behavior, including existing accounts and renewal; do not imply that changing a local setting automatically changes every existing ACME account. Preserve existing valid certificates and settings during upgrades, and never require certificate reissuance merely to change a contact address without a documented reason. Keep noninteractive commands noninteractive with explicit input/default rules.
- Accept valid Unicode internationalized hostnames (including Cyrillic) as well as existing ASCII/ACE names. Use standards-compliant IDNA conversion and validation, display the resulting canonical lowercase ASCII/ACE hostname before confirmation, and use it consistently for DNS checks, TLS, state, frontend configuration and client links. Reject invalid names before mutation; prevent duplicate identities across Unicode/ACE representations. Do not silently reinterpret invalid input.
- Replace vague listener-conflict errors with actionable diagnostics: affected port/address, owning process/service where detectable, and safe next steps. Keep refusal-before-mutation behavior; never automatically stop, move or reconfigure unrelated services to free ports 80/443.
- Remove real personal contact addresses from maintained source, examples, fixtures and distributable reports; use reserved example addresses for tests. Scan current tree and release inputs without printing detected personal data. Treat any cleanup of already published Git history as a separate owner decision; do not rewrite history automatically.
- Acceptance: focused RU/EN Quick Setup and Advanced input/skip/retry/cancel, shared contact handling and noninteractive regressions, Unicode/ACE equivalence and invalid-name tests, real certificate issuance/contact handling and existing-install preservation in authorized test environments, actionable port-conflict refusal, and privacy checks. These are targeted RC5 UX improvements, not a new network feature or a separate release.

### RC5-C — Manager modularization

Separate installer/uninstaller, instances/profiles, frontend/TLS, backend lifecycle, firewall, DPI, diagnostics and update integration behind clear interfaces. Maintain Caddy/Nginx and supported manual configurations; keep DPI opt-in and its failure domain isolated. Replace avoidable runtime-generated executable code with versioned components and reviewed templates; retain legitimate host-specific configuration rendering. Preserve required manager-copy integrity and existing rollback guarantees unless a separately reviewed compatible replacement is justified.

### RC5-D — Bridge modularization

Separate Controller orchestration from interactive UI/localization and instance setup. Improve Agent boundaries for validation, ownership, RPC, jobs/receipts, lifecycle, watcher and transport-specific execution; separate provisioning/build concerns from runtime supervision where justified. Formalize and version internal Manager/Bridge operation contracts (including bridge-internal); test compatibility, error propagation, upgrade skew and state transitions. Preserve restricted management access, non-replay guarantees, typed requests, data/management separation and current transport behavior. Identify actual forwarder usage before evaluating changes; require measurements and separate authorization for network-path changes.

### RC5-E — Component lifecycle and distribution design

Unify the operator-facing install, repair, update, migration and removal workflow without hiding special migration prerequisites or weakening trust boundaries. Inventory build-on-host paths for both tproxy-server and MTProxy, runtime dependencies, verified wheel bundles, platform constraints, unit templates and helper scripts. Evaluate prebuilt artifacts for supported platforms with pinned inputs, provenance, compatibility and integrity verification. Do not replace the proven installation path until the alternative is accepted; trusted distribution and signing belong to RC6. Separate runtime distribution from developer/evidence bundles without losing necessary verification and support files.

#### Minimal installable runtime package (owner requirement, 2026-12-12)

A field RC4 installation on Ubuntu 24.04 downloaded Go for 15m51s, built both upstream components successfully, then stopped because four HTTPS connection attempts to core.telegram.org timed out. Network filtering is a possible cause, not established by this log. Package installation also triggered a restart of an unrelated YChiZi service through needrestart. Preserve these as field observations, not proof that every host or network behaves this way.

- Publish a small, versioned, independently installable runtime package through this repository's GitHub Releases. Keep the bootstrap, package manifest, build recipes and supported platform contract in Git; prefer release assets for compiled binaries rather than growing Git history with binary revisions. Determine the actual package contents and size from measured runtime requirements, not an arbitrary size target.
- Separate common Manager/relay/frontend runtime, Local backend and managed Exit requirements. Permit explicit Local or Bridge selection before downloading or installing mode-specific dependencies. An Entry-only setup must not require building or starting an unnecessary Local MTProxy backend or obtaining backend-only runtime materials. Verify actual upstream requirements rather than assuming every dependency can be removed. Preserve supported transitions, including restoring Local after Bridge removal where prerequisites are available; report unmet prerequisites before mutation.
- Include verified, compatible prebuilt runtime components where supported, with pinned versions, hashes, upstream licenses, build-input provenance and platform checks. Retain the proven source-build fallback where appropriate; do not silently run an unverified binary or make compilers/Go mandatory for a supported prebuilt path. Preserve the existing release trust model until RC6 signing is accepted.
- Do not embed private credentials, operator secrets, personal contact addresses, or stale dynamic Telegram backend configuration as fixed release data. Define the authoritative acquisition and refresh lifecycle for required upstream runtime materials on the host that actually consumes them, including explicit failure and safe recovery behavior. Do not substitute unverifiable mirrors or weaken TLS.
- Check external prerequisites, disk space, runtime compatibility and reachable required resources early. Explain failures by dependency and installation mode; minimize unrelated package changes and unplanned service restarts. Do not claim a fully offline installer if OS packages, certificate issuance or other required services still need network access.
- Acceptance: test the exact published minimal package on a supported fresh VPS, including a controlled unavailable backend-only resource, real service readiness for the selected mode, failure before unnecessary mutation, update/repair/uninstall/reinstall, and safe Local/Bridge transitions. Verify artifact hashes, package contents, actual installed dependencies and size against RC4. No new transport or proxy engine is authorized.

#### Confirmed Bridge-first installation and retry defect (field follow-up, 2026-12-12)

A second owner-provided RC4 terminal transcript records the first-run path Foreign Nodes / Bridge > Add foreign node > SSH. Before requesting the remote address, the Manager invokes ordinary local Quick Setup. After confirmation it repeats the base installation: apt reports no new packages or upgrades, Go 1.27.5 is downloaded again (67.4 MB, approximately 15 seconds on this attempt), relay tests use cached results, and MTProxy compilation and installation run again. Acquisition of the official Telegram backend materials then fails with four approximately eight-second HTTPS connection timeouts. The Manager reports exit code 1 and explicitly states that Bridge setup can continue only after successful Local setup. An automatic failure snapshot is reported; its contents were not supplied. This confirms the current workflow dependency and repeated work, not the cause of the network failure or a failure of an already established Bridge. The original private transcripts are not published here.

A third owner-provided RC4 transcript reproduces the failure from first-run option 2, “Только установить основу” (Install base only). Apt reports 0 upgraded and 0 newly installed; the installer again downloads Go 1.27.5 (67.4 MB, approximately seven seconds), runs relay tests with cached results, recompiles MTProxy and then fails on four approximately eight-second HTTPS connection timeouts while acquiring Telegram backend materials. Exit code 1 is reported. This confirms that base-only setup also performs backend-specific installation and repeats work, even without configuring a hostname. Define and document the base-only contract as installing the common Manager/runtime prerequisites; mode-specific backend installation must be explicit, not an unconditional prerequisite of the common base. Verify the actual dependency graph and preserve existing security and lifecycle contracts.

Treat this as a mandatory RC5 installation acceptance regression, rather than a cosmetic issue. In addition to the minimal runtime requirements above:

- Reproduce the first-run Bridge menu failure, the base-only menu failure, and the retry after an interrupted Local setup. Establish which setup stages are necessary for the selected mode and which are incidental legacy coupling.
- Define explicit installation stage outcomes and safe retry semantics. Validate already installed components against the intended version, integrity and readiness; reuse only verified compatible artifacts. Resume or repair incomplete stages without unconditional downloads, recompilation, duplicate resources or loss of user configuration. A partially installed component must never count as a working proxy.
- Provide early dependency diagnostics and concise stage-based progress in interactive setup. Keep compiler, package-manager and technical failure details in a bounded, appropriately protected log. Report the failed stage, reason, retry/repair options and log location without exposing credentials. Noninteractive commands retain truthful exit codes.
- Regression acceptance must include initial Local, Bridge and base-only setup, interruption at dependency/material acquisition, subsequent retry, invalid/corrupt cached artifacts, and an existing working installation. Base-only setup must report common-runtime readiness separately from configured proxy readiness. Verify no unnecessary repeat work or false readiness, preserve fail-closed verification and rollback/repair behavior, and avoid unrelated service disruption. Record measured download, compilation and installation times rather than assuming improvement.
- This field failure remains open for RC5; existing RC4 deployment results and the historical acceptance matrix remain unchanged. RC4 is not an unconditional fresh-install PASS for this environment. No immediate RC4 code change or new release is authorized by this documentation entry.

### RC5-F — Integrated acceptance

Add focused unit/contract tests for validation, state transitions, receipts, ownership, localization, operation results, migration and redaction alongside integration and real-environment regression tests. Verify unchanged commands/configuration compatibility, existing-install migration, lifecycle behavior and security invariants against accepted RC4. These are internal work packages of one milestone, not six releases or six general audit cycles. No feature or transport expansion.

## RC6 — Release Hardening (planned)

- Establish explicitly authorized release signing: pinned trusted keys, signed artifacts, key rotation/revocation policy and practical operator guidance. Retain fail-closed verification and the pinned SHA-256 path. Never publish private signing material.
- Verify version identity across code, documentation, distribution metadata, tags, installers and release assets; verify clean packaging and exact artifact checksums.
- Complete verified distribution of prebuilt upstream components only if RC5 establishes a compatible replacement for build-on-host. Pin and record build inputs, toolchains/dependencies, artifact provenance and platform tests; distinguish reproducible builds from pinned source. Keep a verified fallback if replacement is not accepted.
- Test diagnostic/support bundle redaction, including representative credentials, tokens, private keys, client secrets and sensitive configuration in safe/full modes. Never publish private evidence; confirm no unintended disclosure.
- Reconcile existing cold-boot/restart evidence with the final revision; earlier tests are not blanket acceptance of later changes. Complete real single-host and two-server cold boot, restart and recovery tests for supported Bridge transports, including management-channel loss and data-plane status.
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

Post-1.0 product direction (not authorized implementation): multi-node and multi-profile management with independent lifecycle/state, then a management API and WebUI over the established core, and centralized infrastructure monitoring. Load balancing and automatic failover require separate architecture and acceptance after multi-node. Wider platforms are demand-driven, not a 1.0 requirement. Alternate backends, lightweight Exit, new transports, DPI redesign, site generators and additional templates beyond RC4's authorized scope remain deferred research; see [roadmap-test.md](../roadmap-test.md). Universal VPN functionality is not the product goal. Consider new work only after stable acceptance and separate authorization.

## Historical roadmap notes (kept for continuity)

The earlier v0.2.6–v0.2.9 baseline delivered Caddy + HTTPS + stock MTProxy, systemd credential/AF_NETLINK fixes, isolation audit, compact diagnostics, field reboot/autostart checks, manager update channel and TLS/listener checks.

Earlier planned field tests remain relevant: `https-lanes`, `websocket`, `websocket-lanes`, Nginx + Let's Encrypt, large transfers, sleep/network switch, backend/relay crash, and external backend-port scans. These are incorporated into the client/lab matrix above.

The earlier `0.3 experiment branch` idea (`stock-mtproxy`, `telemt-direct`, `telemt-middle-end`) is **deferred research**, not an approved additional backend for the current 1.0 path. Only evaluate after the stock baseline and WEB/decoy roadmap are proven.
