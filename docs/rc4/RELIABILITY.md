# RC4 installation and lifecycle continuation

The owner reported RC3 frontend and enrollment failures. Current development retains the accepted relay and both Bridge transports. The release acceptance matrix distinguishes completed engineering verification from operator application validation.

## Reproduced defects

- A readable Manager script without executable permission caused a real `PermissionError` when the controller invoked it directly. The callback now explicitly uses Bash. A missing or unstartable program produces an actionable, sanitized message. The original host incident could not be tied to this cause because the prior installation and logs were absent when access was granted.
- Bridge CLI enrollment without an existing profile invoked a setup wizard. It now refuses the missing prerequisite. Interactive enrollment retains the normal guided setup.
- Internal Quick Setup completed installation, then fell through into a second handler with an empty hostname. This produced a false failure after successful TLS and isolation checks. It now returns the operation result.
- A package manager success alone did not prove the Caddy executable existed. Installation now checks the executable, version and service. On the real Ubuntu 24.04 host, an unattended package transaction held the dpkg lock. Required package installation waits up to 180 seconds. Caddy is checked before instance state creation.
- Dashboard infrastructure could remain healthy when public HTTPS was unavailable. The dashboard now considers the verified website response. Failed public TLS stops setup with an incomplete-installation message and a repair path.
- Quick Setup rejected reinstall after uninstall retained the packaged Caddy service. It now recognizes the package-default Caddyfile using dpkg's recorded content digest, allowing only trailing whitespace variation left by removal of generated blocks. Edited independent sites retain the Advanced workflow.

These are executable reproductions and development corrections. Their verification scope is recorded in the handoff evidence.

## Operator operations

The monitored CPU percentage uses the difference in systemd CPU usage over the actual sampling interval. 100% corresponds to one CPU core. Service invocation changes, unavailable data and counter resets suppress the measurement until comparable samples exist. Relay sessions and streams are separate from unique users. Traffic totals cover the current relay process. Persistent remote traffic history remains pending.

`sudo twebproxy uninstall` asks for explicit confirmation and keeps a private configuration and website backup under `/var/backups/twebproxy`. `--purge` skips that backup. Successful managed remote removal precedes local deletion. Failure retains node identity and credentials. Local profiles use their existing removal path, then core removal checks for active owned services. Accounts are removed only when their creation and UID were recorded by this installation. Shared packages and pre-existing accounts are retained. An incoming Exit managed by a different Entry refuses product-wide uninstall until its owner removes it. Current host procfs protection remains active, and the Manager-owned persistent fstab line is removed after backend shutdown. Root SSH and independently managed websites are outside removal scope.

Review retained backups as sensitive material. They contain private settings and must stay outside public artifacts. A partial cleanup returns a failure and retains the available ownership record for retry. A successful return to the menu has a separate `TUI_LAST_OPERATION_RC` value, preserving the child outcome for interactive orchestration.

Recent traffic observations are now stored as a bounded private file with exclusive locking, atomic replacement and symlink refusal. Up to 60 observations from the last 24 hours are retained. The screen shows the last 12, their measured intervals, both rates and UTC timestamps. Recording occurs only when the operator samples traffic. Remote resource history remains unavailable.

The temporary acceptance Bridge uses the new RU Entry and the development host as its expressly authorized temporary Exit. Public synthetic SSH evidence succeeded with nonce matching and verified TLS. This scope does not constitute a real Telegram application result. The original public Bridge is preserved independently.

The RC4 terminal captures in `../previews/` come from the actual installed candidate on the authorized RU test host. The public domain was replaced with `proxy.example` for publication. Both languages ran in no-color terminals, including the 46-column monitor.
