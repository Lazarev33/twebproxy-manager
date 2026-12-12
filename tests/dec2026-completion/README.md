# RC2 disposable KVM verification

These drivers target the two Ubuntu KVM guests created by create_lab.py on the
authorized development VPS. Their administrative ports bind to development
loopback. Their interguest path uses a QEMU socket LAN. The only approved test
hostname on these guests is bridge-rc.invalid.

1. Prepare the Ubuntu 24.04 image and exact RC1 runtime at the paths and hashes
   checked by create_lab.py and lab_access.py. Build the candidate using
   tools/build-distribution.py and independently check the SHA-256.
2. Run create_lab.py and lab_access.py. The SSH trust anchor comes from each
   guest serial console. A no-HOME failure on the baseline installer can be
   retried with continue_lab.py after writing the original Advanced Setup
   answers (see tests/final-rc/install_clean_entry.py). It also enrolls a
   disposable administrative key on Exit.
3. Run provision.py and wait for twp-rc1-provision.service. Then run
   run_update.py. It verifies baseline and state preservation, wrong digest,
   interruption between the two installed Manager copies, abort/resume and
   the coordinated explicit rollback. The deliberate SIGKILL hook is test
   code only and runs on the marked guest.
4. Run `TWP_TEST_SKIP_REMOVE=1 python3 full_lifecycle.py` for Manager switching,
   rotation, reconnect and reboot. Run `relay_and_carriers.py` for the TLS
   matrix, then `reprovision_ssh.py` for the explicit switch to WireGuard,
   removal, new SSH enrollment and cleanup. Record network path and timeouts
   separately for each test.
5. Power off the disposable guests. Retain the disks and raw output privately.
   Use only sanitized evidence outside the lab. Never export private lab
   keys, proxy credentials or serial console output in the handoff.

The scripts are sequential test drivers. A failed stage must not be marked
successful because a later cleanup passes.
