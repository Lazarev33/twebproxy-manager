#!/usr/bin/env python3
"""Exercise bounded recovery and distinguish security refusals from transport loss."""
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'bridge'))
# The production launcher verifies the dependency tree. Unit tests replace
# only the SSH connection boundary and use no system-wide Python packages.
sys.modules.setdefault('paramiko', types.ModuleType('paramiko'))
import controller as bridge


class ManagedRecovery(unittest.TestCase):
    def failure(self, category='BANNER_FAILED', retryable=True):
        return bridge.ManagementConnectionError('failed', category, retryable)

    def test_interrupted_establishment_recovers(self):
        session = object()
        with mock.patch.object(bridge, 'managed_once', side_effect=[self.failure(), session]) as connect, \
             mock.patch.object(bridge.time, 'sleep'):
            self.assertIs(bridge.managed({}), session)
            self.assertEqual(connect.call_count, 2)

    def test_permanent_failure_is_bounded(self):
        with mock.patch.object(bridge, 'managed_once', side_effect=self.failure()) as connect, \
             mock.patch.object(bridge.time, 'sleep') as sleep:
            with self.assertRaises(bridge.ManagementConnectionError):
                bridge.managed({})
            self.assertEqual(connect.call_count, 3)
            self.assertEqual(sleep.call_args_list, [mock.call(.25), mock.call(1)])

    def test_security_refusals_do_not_retry(self):
        for refusal in (bridge.Fault('HOST_IDENTITY_CHANGED; no authentication attempted'),
                        bridge.Fault('AUTHENTICATION_FAILED'),
                        self.failure('NEGOTIATION_INCOMPATIBLE', False)):
            with self.subTest(refusal=str(refusal)), mock.patch.object(bridge, 'managed_once', side_effect=refusal) as connect:
                with self.assertRaises(bridge.Fault):
                    bridge.managed({})
                connect.assert_called_once()

    def test_readonly_request_can_recover_channel_loss(self):
        with mock.patch.object(bridge, 'rpc', side_effect=[self.failure('CHANNEL_FAILED'), {'id': 'node'}]) as call:
            self.assertEqual(bridge.management_status({}), {'id': 'node'})
            self.assertEqual(call.call_args_list, [mock.call({}, 'status'), mock.call({}, 'status')])

    def test_mutation_is_submitted_once_even_if_channel_fails(self):
        session = mock.Mock()
        transport_type = type('SSHException', (Exception,), {})
        with mock.patch.object(bridge, 'paramiko', mock.Mock(SSHException=transport_type)), \
             mock.patch.object(bridge, 'managed', return_value=session):
            session.command.side_effect = EOFError
            with self.assertRaises(bridge.ManagementConnectionError):
                bridge.rpc({'exit': {}, 'executor_digest': 'digest'}, 'remove')
            session.command.assert_called_once()
            session.close.assert_called_once()


if __name__ == '__main__':
    unittest.main(verbosity=2)
