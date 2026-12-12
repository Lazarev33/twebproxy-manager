# RC4 operator and update checks

Use `bash tests/tui-smart-defaults/run-local.sh`, then `python3 tests/rc4/test_rates.py`. The rate tests cover elapsed-time scaling, large counters, reset, invalid elapsed time and a different service invocation.

For the installed journeys, configure the retained Ubuntu 24.04 Entry/Exit KVM fixture described in `../rc3/README.md`. The tests use the separate lab control key, strict pinned keys, a machine-id marker and the `bridge-rc.invalid` HTTPS instance. The Entry initially runs RC3 with SSH selected and the enrolled Exit agent. Verify the fixture privately before starting. Never point either driver at a production system.

1. Extract the complete handoff into a clean directory, verify `python3 VERIFY.py .`, and pass its `runtime/` directory to `python3 tests/rc4/installed.py RUNTIME_DIR EVIDENCE_DIR`. The driver tests rejected packages, installation, state preservation and website changes with the actual installed Manager and Nginx. The loopback app is temporary. Keep the saved fixture state if you need to repeat the run.
2. Run `python3 tests/rc4/terminal.py EVIDENCE_DIR` once the first command finishes. This interacts with the installed Manager from English and Russian no-color PTYs. It declines to reveal the private link and cancels the proposed site replacement.
3. For an independent synthetic test, follow `../final-rc/live_transport_probe.py --help`. Choose the current profile carrier and use the fixture CA plus the pinned host mapping. Keep the disposable credential in a mode-0600 file and remove it afterward. The probe exercises the WEB carrier. It has no application-level validation scope.

## Focused installation reliability

Run `python3 tests/rc4/test_reliability.py`. These are scoped execution fixtures, not real-network acceptance. Run `python3 tests/rc3/test_management.py` and `python3 tests/distribution/test_engine.py` for unchanged transaction/retry contracts.

For an already authorized real installation, `terminal_remote.py EVIDENCE --host HOST --identity KEY --known-hosts PINNED_FILE --expected-hostname EXPECTED` records read-only principal menu journeys. Review the script before use. Do not copy keys into the evidence directory. Follow `docs/rc4/ACCEPTANCE.md` for the distinct fresh-image, native Local and two-host evidence scopes. Never classify QEMU user-mode NAT or synthetic protocol probes as real Telegram application acceptance.

The public release history is reconciled from existing published main/PR ancestry. Private local engineering commits remain recoverable without being uploaded as release attachments.
