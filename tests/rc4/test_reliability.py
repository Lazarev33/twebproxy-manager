"""Scoped execution tests. No package installation, public host or firewall changes."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[2]

class Reliability(unittest.TestCase):
    def shell(self,code):
        return subprocess.run(['bash','-c','source "$1"; ui_language_load; disable_colors; BRIDGE_AGENT_STATE_ROOT=/nonexistent-rc4-unit-fixture; '+code,'_',str(ROOT/'twebproxy-manager.sh')],capture_output=True,text=True,env={**os.environ,'TWEBPROXY_NO_LOG':'1','TWEBPROXY_ERROR_SNAPSHOT':'1','TWEBPROXY_UI_LANGUAGE':'en'})

    def test_caddy_package_success_without_executable_refused(self):
        result=self.shell('command(){ if [[ "$*" == "-v caddy" ]]; then return 1; fi; builtin command "$@"; }; apt-get(){ return 0; }; systemctl(){ return 0; }; install_caddy')
        self.assertNotEqual(result.returncode,0)

    def test_dashboard_https_failure_is_not_healthy(self):
        result=self.shell('''tcore_reset overview global
 tcore_add_check relay.service.active OK critical hostname:fixture.invalid systemd active active ok none
 list_hosts_array(){ printf 'fixture.invalid\\n'; }; bridge_managed(){ return 1; }
 cert_status_summary(){ :; }; website_http_code(){ return 1; }
 load_instance(){ ADMIN_PORT=18081; }; curl(){ return 0; }
 tui_render_dashboard''')
        self.assertIn('[ERROR]',result.stdout)

    def test_cpu_uses_elapsed_counter_difference(self):
        result=self.shell('tui_cpu_percent "same 1000000000 1 1 100000000" "same 3000000000 1 1 1100000000"')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.strip(),'50.0%')
        for current in ('changed 3000000000 1 1 1100000000','same 1000000000 1 1 1100000000','same 3000000000 1 1 unknown'):
            with self.subTest(current=current):
                result=self.shell('tui_cpu_percent "same 1000000000 1 1 100000000" "'+current+'"')
                self.assertEqual(result.returncode,1)
                self.assertEqual(result.stdout,'')

    def test_quick_setup_returns_its_operation_status(self):
        result=self.shell('need_root(){ :; }; add_instance_cmd(){ printf "CREATED\\n"; }; require_instance(){ printf "UNEXPECTED_VALIDATION"; return 91; }; bridge_internal_cmd quick-setup')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn('UNEXPECTED_VALIDATION',result.stdout)

    def test_uninstall_refuses_empty_confirmation(self):
        result=self.shell('need_root(){ :; }; need_systemd(){ :; }; printf "\\n" | product_uninstall_cmd --purge')
        self.assertEqual(result.returncode,130,result.stderr)
        self.assertNotIn('UNINSTALL_SUCCESS',result.stdout)

    def test_remote_cleanup_failure_blocks_local_uninstall(self):
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);(base/'bridge').mkdir();(base/'bridge/node.json').write_text('{}')
            result=self.shell('need_root(){ :; }; need_systemd(){ :; }; BASE_DIR="'+str(base)+'"; foreign_node_cmd(){ return 37; }; printf "yes\\n" | product_uninstall_cmd --purge')
            self.assertEqual(result.returncode,37,result.stderr)
            self.assertTrue((base/'bridge/node.json').exists())
            self.assertNotIn('UNINSTALL_SUCCESS',result.stdout)

    def test_reinstall_reuses_only_package_default_caddy(self):
        import hashlib
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);config=base/'Caddyfile';original=b':80 {\n respond "default"\n}\n'
            config.write_bytes(original+b'\n\n')
            binary=base/'dpkg-query'
            binary.write_text('#!/bin/sh\nprintf "%s\\n" " '+str(config)+' '+hashlib.md5(original).hexdigest()+'"\n')
            binary.chmod(0o700)
            code='PATH="'+name+':$PATH"; CADDYFILE="'+str(config)+'"; caddy_package_default'
            result=self.shell(code)
            self.assertEqual(result.returncode,0,result.stderr)
            config.write_bytes(original+b'other.invalid { respond "independent" }\n')
            result=self.shell(code)
            self.assertNotEqual(result.returncode,0)

    def test_traffic_history_bounds_and_symlink_refusal(self):
        import json
        with tempfile.TemporaryDirectory() as name:
            state=Path(name)/'state'
            code='UPDATE_BACKUP_PARENT="'+str(state)+'"; for i in {1..62}; do tui_traffic_history fixture.invalid record "2.0 $i 800" || exit 91; done; tui_traffic_history fixture.invalid show'
            result=self.shell(code)
            self.assertEqual(result.returncode,0,result.stderr)
            records=json.loads((state/'monitor/fixture.invalid.json').read_text())
            self.assertEqual(len(records),60)
            self.assertEqual(records[-1][2],62)
            self.assertEqual(len(result.stdout.splitlines()),12)
            victim=Path(name)/'victim';victim.write_text('canary')
            target=state/'monitor/fixture.invalid.json';target.unlink();target.symlink_to(victim)
            result=self.shell('UPDATE_BACKUP_PARENT="'+str(state)+'"; tui_traffic_history fixture.invalid record "2.0 4 8"')
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(victim.read_text(),'canary')

    def test_incoming_exit_prevents_misleading_complete_uninstall(self):
        import json
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);(base/'owned').mkdir();config=base/'owned/config.json';config.write_text(json.dumps({'role':'exit'}))
            result=self.shell('need_root(){ :; }; need_systemd(){ :; }; BRIDGE_AGENT_STATE_ROOT="'+str(base)+'"; product_uninstall_cmd --purge')
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertTrue(config.exists())
            self.assertNotIn('UNINSTALL_SUCCESS',result.stdout)
            self.assertIn('another Entry',result.stdout+result.stderr)

    def test_manager_callback_accepts_nonexecutable_source(self):
        sys.path.insert(0,str(ROOT/'bridge'))
        spec=importlib.util.spec_from_file_location('reliability_controller',ROOT/'bridge/controller.py')
        controller=importlib.util.module_from_spec(spec)
        with mock.patch.dict(sys.modules,{'paramiko':types.ModuleType('paramiko')}):spec.loader.exec_module(controller)
        with tempfile.TemporaryDirectory() as name:
            script=Path(name)/'manager.sh';script.write_text('printf "%s\\n" "$*"\n');script.chmod(0o600)
            with mock.patch.object(controller,'MANAGER',str(script)):
                self.assertEqual(controller.manager('inspect','fixture.invalid').strip(),'bridge-internal inspect fixture.invalid')

    def test_os_error_does_not_disclose_arguments(self):
        sys.path.insert(0,str(ROOT/'bridge'))
        spec=importlib.util.spec_from_file_location('error_controller',ROOT/'bridge/controller.py')
        controller=importlib.util.module_from_spec(spec)
        with mock.patch.dict(sys.modules,{'paramiko':types.ModuleType('paramiko')}):spec.loader.exec_module(controller)
        with mock.patch.object(controller.subprocess,'run',side_effect=PermissionError('synthetic-secret-canary')):
            with self.assertRaises(controller.Fault) as caught:controller.local(['program','synthetic-secret-canary'])
        self.assertNotIn('synthetic-secret-canary',str(caught.exception))
        self.assertIn('Verify the complete',str(caught.exception))

    def test_noninteractive_enrollment_never_starts_setup(self):
        sys.path.insert(0,str(ROOT/'bridge'))
        spec=importlib.util.spec_from_file_location('noninteractive_controller',ROOT/'bridge/controller.py')
        controller=importlib.util.module_from_spec(spec)
        with mock.patch.dict(sys.modules,{'paramiko':types.ModuleType('paramiko')}):spec.loader.exec_module(controller)
        with mock.patch.object(controller,'INTERACTIVE',False),mock.patch.object(controller.Path,'glob',return_value=[]),mock.patch.object(controller.subprocess,'run') as run:
            with self.assertRaises(controller.Fault):controller.choose_instance(types.SimpleNamespace(instance=None))
            run.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)
