# RC3 acceptance drivers

Run `python3 tests/rc3/test_management.py` for retry, definitive refusal and non-replay tests. Run `python3 tests/rc3/terminal-preview.py OUTDIR` for RU/EN no-color PTY previews at several widths. The PTY inputs and statuses are fixtures. The menu and renderers are the production Bash functions.

For the installed test, use the previously enrolled disposable Ubuntu 24.04 KVM pair from `tests/dec2026-completion`. Establish an active SSH Bridge on the verified RC2 Runtime, then update Entry with `manager-update --archive ... --sha256 ...`. Keep the old manager backup ID. Verify backend TCP and `/readyz` before and after restoring the old ID while SSH stays selected. Reinstall RC3 to continue.

`python3 tests/rc3/lab-management.py VERIFIED_RC3_RUNTIME EVIDENCE_DIR` operates only on the marked guest pair and reuses their strict SSH host pins. The transient Entry TCP gate cuts one or all management connections before the banner. Management is temporarily directed through the gate while the independent SSH data tunnel continues to use its original socket and key. The driver restores the exact node state and stops the gate before sequential guest reboots. It requires the already installed RC3 Manager. A live deployment must use the normal updater and must never use the gate.

Lab boot IDs, the unchanged forwarding service invocation during management interruptions and actual `/readyz` results establish the measured claim. No Telegram application is exercised. No public ACME issue is performed by these tests.

Earlier two-VPS component probes require explicit test inputs `TWP_POC_ENTRY`, `TWP_POC_EXIT`, `TWP_POC_ENTRY_HOSTNAME`, `TWP_POC_EXIT_HOSTNAME`, and `TWP_POC_BASELINE_NODE`. Their known_hosts file and SSH identity must refer to the expressly authorized canary hosts. These are engineering fixtures and do not install the product.
