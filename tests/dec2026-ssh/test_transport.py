"""Focused models for the transport transaction and old state compatibility."""
import base64
import copy
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'bridge'))
import agent

spec = importlib.util.spec_from_file_location('transport_controller', ROOT/'bridge/controller.py')
controller = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {'paramiko': types.ModuleType('paramiko')}):
    spec.loader.exec_module(controller)


def blob(byte):
    return base64.b64encode(b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00 '+bytes([byte])*32).decode()


def config(role):
    entry = role=='entry'
    return dict(schema=1, id='a'*32, generation=1, role=role,
                endpoint='192.0.2.1' if entry else '192.0.2.2',
                peer_endpoint='192.0.2.2' if entry else '192.0.2.1',
                own_ip='10.204.0.1' if entry else '10.204.0.2',
                peer_ip='10.204.0.2' if entry else '10.204.0.1',
                local_port=24917, client_port=24918, stats_port=24919, wg_port=51990,
                backend_id='example.invalid--default', public_key='', peer_key='')


class Transport(unittest.TestCase):
    def state(self):
        return {'entry':config('entry'), 'exit':config('exit'), 'phase':'active',
                'port':22,'host_key':blob(1),'hostname':'example.invalid','profile':'default'}

    def test_existing_wireguard_state_round_trips_byte_semantics(self):
        state=self.state()
        saved=copy.deepcopy(state)
        controller.set_transport(state,'ssh',22482,[blob(2)])
        self.assertEqual(agent.transport(state['entry']),'ssh')
        self.assertNotIn('ssh_data_keys',state['entry'])
        controller.set_transport(state,'wireguard')
        self.assertEqual(state,saved)

    def test_bad_forwarding_material_rejected(self):
        state=self.state()
        controller.set_transport(state,'ssh',22482,[blob(2)])
        for field,value in [('ssh_data_port',24918),('ssh_host_key','not-an-ed25519-key'),
                            ('ssh_data_keys',[blob(2),blob(2)]),('ssh_data_port',True),
                            ('ssh_data_keys',[[]])]:
            with self.subTest(field=field,value=value),self.assertRaises(agent.Fault):
                agent.validate({**state['exit'],field:value})

    def test_mux_uses_fixed_destination_and_disables_direct_fallback(self):
        state=self.state()
        controller.set_transport(state,'ssh',22482,[blob(2)])
        entry=state['entry']
        self.assertEqual(agent.ssh_destination(entry),'127.0.0.1:24918')
        self.assertEqual(agent.ssh_spec(entry),'127.0.0.1:24917:127.0.0.1:24918')
        self.assertIn('ProxyCommand=/bin/false',agent.ssh_control(entry))

    def test_legacy_executor_refusals_do_not_mutate_state(self):
        state=self.state()
        state['executor_digest']='0'*64
        before=copy.deepcopy(state)
        with patch.object(controller,'journal') as journal,self.assertRaisesRegex(agent.Fault,'re-enrollment'):
            controller.switch_transport(state,'ssh',22482)
        journal.assert_not_called()
        self.assertEqual(state,before)

    def test_interrupted_switch_restores_recorded_identity(self):
        state=self.state()
        before=copy.deepcopy(state)
        state['transport_undo']={role:copy.deepcopy(state[role]) for role in ('entry','exit')}
        controller.set_transport(state,'ssh',22482,[blob(2)])
        def journal(s,phase):s['phase']=phase
        with patch.object(controller,'journal',side_effect=journal),patch.object(controller,'activate_transport') as activate,patch.object(controller,'start_watch'):
            controller.restore_transport(state)
            activate.assert_called_once_with(state,change=True)
        self.assertEqual(state,before)


if __name__=='__main__':unittest.main(verbosity=2)
