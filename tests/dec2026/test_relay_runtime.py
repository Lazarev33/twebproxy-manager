#!/usr/bin/env python3
"""Private filesystem fixtures; process/service responses doubled explicitly.
Real systemd credential/crash/transport acceptance is recorded separately.
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('relay_runtime', ROOT/'tools/relay-runtime.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


@unittest.skipUnless(os.geteuid() == 0, 'root-owned filesystem fixture')
class Relay(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='twp-dec2026-')
        self.root = Path(self.temp.name)
        self.calls = []
        self.fail_new = False
        self.fail_check = False
        self.state = 'active'
        self.r = m.Runtime(self.root, self.run_command)
        for p in (self.r.instances/'local.example', self.r.bin.parent, self.r.metadata.parent):
            p.mkdir(parents=True, exist_ok=True)
        for name, raw in [('config.json', b'{"admin_listen":"127.0.0.1:19091"}'), ('profiles.json', b'{"private":"unchanged"}'), ('instance.env', b'LOCAL=preserved\n')]:
            p=self.r.instances/'local.example'/name;p.write_bytes(raw);p.chmod(0o600)
        self.r.bin.write_bytes(b'old');self.r.bin.chmod(0o755)
        self.r.metadata.write_bytes(b'TPROXY_UPSTREAM_COMMIT='+b'2'*40+b'\nCUSTOM=preserved\n');self.r.metadata.chmod(0o600)
        self.candidate=self.root/'candidate';self.candidate.write_bytes(b'new');self.candidate.chmod(0o755)
        self.original={p:p.read_bytes() for p in self.r.instances.rglob('*') if p.is_file()}

    def tearDown(self):
        self.temp.cleanup()

    def run_command(self, args):
        self.calls.append(args)
        rc=0;out=b''
        if args[:2]==['systemctl', 'show']:
            out=(self.state+'\n').encode()
        if '-check' in args and self.fail_check:
            rc=1
        if args[:2]==['systemctl', 'restart'] and self.fail_new and self.r.bin.read_bytes()==b'new':
            rc=1
        return SimpleNamespace(returncode=rc,stdout=out,stderr=b'')

    def preserved(self):
        for p,raw in self.original.items():self.assertEqual(p.read_bytes(),raw)

    def apply(self):
        return self.r.apply(self.candidate,m.SIGNED_PIN)

    def test_persistent_key_exact_private_and_not_rotated(self):
        p=self.r.ensure_key('local.example');raw=p.read_bytes()
        self.assertEqual(len(raw),32);self.assertEqual(p.stat().st_mode & 0o777,0o600)
        self.r.prepare('local.example');self.assertEqual(p.read_bytes(),raw);self.preserved()

    def test_existing_short_key_refused_not_replaced(self):
        p=self.r.key('local.example');p.write_bytes(b'bad');p.chmod(0o600)
        with self.assertRaises(m.Fault):self.r.ensure_key('local.example')
        self.assertEqual(p.read_bytes(),b'bad')

    def test_group_readable_key_refused(self):
        p=self.r.ensure_key('local.example');p.chmod(0o640)
        with self.assertRaises(m.Fault):self.r.ensure_key('local.example')

    def test_symlink_key_refused_and_target_preserved(self):
        target=self.root/'other';target.write_bytes(b'x'*32)
        self.r.key('local.example').symlink_to(target)
        with self.assertRaises(m.Fault):self.r.ensure_key('local.example')
        self.assertEqual(target.read_bytes(),b'x'*32)

    def test_hardlinked_key_refused(self):
        p=self.r.ensure_key('local.example');os.link(p,self.root/'duplicate')
        with self.assertRaises(m.Fault):self.r.ensure_key('local.example')

    def test_operator_dropin_conflict_preserved(self):
        p=self.r.dropin('local.example');p.parent.mkdir(parents=True);p.write_bytes(b'operator');p.chmod(0o644)
        with self.assertRaises(m.Fault):self.r.prepare('local.example')
        self.assertEqual(p.read_bytes(),b'operator')

    def test_old_configuration_enables_explicit_legacy_drain(self):
        self.r.prepare('local.example');self.assertTrue(self.r.existing_drain('local.example'));self.preserved()

    def test_fresh_signed_install_does_not_enable_legacy(self):
        self.r.metadata.write_bytes(b'TPROXY_UPSTREAM_COMMIT='+m.SIGNED_PIN.encode()+b'\n')
        self.r.config('local.example').unlink()
        self.r.prepare('local.example');self.assertFalse(self.r.existing_drain('local.example'))

    def test_success_updates_metadata_and_keeps_canonical_data(self):
        self.assertEqual(self.apply()['result'],'RELAY_UPDATE_SUCCESS')
        self.assertEqual(self.r.bin.read_bytes(),b'new');self.assertFalse(self.r.pending.exists())
        self.assertIn(b'CUSTOM=preserved',self.r.metadata.read_bytes());self.assertTrue(self.r.last.exists());self.preserved()
        self.assertTrue(self.r.existing_drain('local.example'))

    def test_check_failure_does_not_mutate_binary_or_service(self):
        self.fail_check=True
        with self.assertRaises(m.Fault):self.apply()
        self.assertEqual(self.r.bin.read_bytes(),b'old');self.assertFalse(self.r.pending.exists())
        self.assertFalse(any(c[:2]==['systemctl','restart'] for c in self.calls));self.preserved()

    def test_unsupported_custom_key_path_refuses(self):
        self.r.config('local.example').write_text('{"token_key_file":"operator.key"}')
        with self.assertRaises(m.Fault):self.apply()
        self.assertEqual(self.r.bin.read_bytes(),b'old');self.assertFalse(self.r.key('local.example').exists())

    def test_restart_failure_restores_binary_metadata_and_dropins(self):
        old=self.r.metadata.read_bytes();self.fail_new=True
        with self.assertRaisesRegex(m.Fault,'restored and ready'):self.apply()
        self.assertEqual(self.r.bin.read_bytes(),b'old');self.assertEqual(self.r.metadata.read_bytes(),old)
        self.assertFalse(self.r.dropin('local.example').exists());self.assertFalse(self.r.pending.exists())
        self.assertEqual(len(self.r.key('local.example').read_bytes()),32);self.preserved()

    def test_manual_rollback_keeps_key_and_new_operator_metadata(self):
        self.apply();key=self.r.key('local.example').read_bytes()
        self.r.metadata.write_bytes(self.r.metadata.read_bytes().replace(b'CUSTOM=preserved',b'CUSTOM=edited'))
        self.assertEqual(self.r.recover(True)['result'],'RELAY_ROLLBACK_SUCCESS')
        self.assertEqual(self.r.bin.read_bytes(),b'old');self.assertEqual(self.r.key('local.example').read_bytes(),key)
        self.assertIn(b'CUSTOM=edited',self.r.metadata.read_bytes());self.preserved()

    def test_pending_crash_recovery_restores_exact_old(self):
        self.r.snapshot(['local.example'],['local.example'])
        self.r.write_dropin('local.example',True);self.r.bin.write_bytes(b'new')
        self.assertEqual(self.r.recover()['result'],'RELAY_ROLLBACK_SUCCESS')
        self.assertEqual(self.r.bin.read_bytes(),b'old');self.assertFalse(self.r.pending.exists())

    def test_damaged_backup_refuses_recovery(self):
        rec=self.r.snapshot(['local.example'],[])
        (self.r.state/rec['id']/'previous').write_bytes(b'bad')
        with self.assertRaises(m.Fault):self.r.recover()
        self.assertTrue(self.r.pending.exists())

    def test_stopped_relay_not_started_by_upgrade(self):
        self.state='inactive';self.apply()
        self.assertFalse(any(c[:2]==['systemctl','restart'] for c in self.calls))

    def test_manual_rollback_does_not_start_operator_stopped_relay(self):
        self.apply();self.state='inactive';self.calls=[];self.r.recover(True)
        self.assertFalse(any(c[:2]==['systemctl','restart'] for c in self.calls))

    def test_changed_instance_scope_refuses_manual_rollback(self):
        self.apply();p=self.r.instances/'other.example';p.mkdir();(p/'instance.env').write_bytes(b'')
        with self.assertRaises(m.Fault):self.r.recover(True)
        self.assertEqual(self.r.bin.read_bytes(),b'new')

    def test_finish_legacy_retains_key(self):
        self.apply();key=self.r.key('local.example').read_bytes()
        self.r.finish('local.example');self.assertFalse(self.r.existing_drain('local.example'))
        self.assertEqual(self.r.key('local.example').read_bytes(),key)

    def test_later_signed_update_does_not_reenable_finished_drain(self):
        self.apply();self.r.finish('local.example');self.apply()
        self.assertFalse(self.r.existing_drain('local.example'))

    def test_remove_owned_dropin_preserves_unrelated(self):
        self.r.prepare('local.example');p=self.r.dropin('local.example').parent/'operator.conf';p.write_text('operator')
        self.r.remove('local.example');self.assertEqual(p.read_text(),'operator');self.assertFalse(self.r.dropin('local.example').exists())

    def test_status_never_contains_key_or_profile_secret(self):
        p=self.r.ensure_key('local.example');out=json.dumps(self.r.status('local.example'))
        self.assertNotIn(p.read_bytes().hex(),out);self.assertNotIn('private',out)
        self.assertEqual(json.loads(out)['client_application_result'],'NOT_EXECUTED')

    def test_no_pending_recovery_is_noop(self):
        self.assertEqual(self.r.recover()['result'],'NO_PENDING_RELAY_UPDATE');self.assertEqual(self.calls,[])

    def test_transitional_service_refuses_upgrade(self):
        self.state='activating'
        with self.assertRaises(m.Fault):self.apply()
        self.assertEqual(self.r.bin.read_bytes(),b'old')

    def test_failure_after_swap_leaves_actionable_pending_if_restore_fails(self):
        original=self.r.restore
        self.r.restore=lambda *a,**kw: (_ for _ in ()).throw(m.Fault('fault injection'))
        self.fail_new=True
        with self.assertRaisesRegex(m.Fault,'rollback incomplete'):self.apply()
        self.assertTrue(self.r.pending.exists())
        self.r.restore=original;self.fail_new=False;self.r.recover()
        self.assertEqual(self.r.bin.read_bytes(),b'old')


class ReleaseOrdering(unittest.TestCase):
    def test_prerelease_order(self):
        spec=importlib.util.spec_from_file_location('dec_engine',ROOT/'updater/engine.py');engine=importlib.util.module_from_spec(spec)
        import sys
        sys.modules[spec.name]=engine;spec.loader.exec_module(engine)
        labels=['0.9.0-alpha','0.9.0-beta','0.9.0-rc1','0.9.0-rc2','0.9.0-rc10','0.9.0']
        order=[engine.release_order({'version':'0.9.0','label':v}) for v in labels]
        self.assertEqual(sorted(order),order);self.assertEqual(len(set(order)),len(labels))
        for label in ('0.9.0-rc0','0.8.0-rc2','0.9.0-invalid'):
            with self.assertRaises(engine.Fault):engine.release_order({'version':'0.9.0','label':label})


if __name__=='__main__':unittest.main(verbosity=2)
