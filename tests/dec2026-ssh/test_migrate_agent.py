"""Filesystem tests for the pinned RC1 -> RC2 agent replacement protocol."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'bridge'))
import migrate_agent


@unittest.skipUnless(os.geteuid()==0,'root-owned fixture required')
class Migration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir='/root' if Path('/root').is_dir() else None)
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.owner='b'*32
        self.config=dict(schema=1,id=self.owner,role='exit',generation=1,endpoint='192.0.2.21',
            peer_endpoint='192.0.2.20',own_ip='10.1.1.1',peer_ip='10.1.1.2',wg_port=51990,
            client_port=24990,stats_port=29990,local_port=24820,backend_id='test.invalid--default',
            public_key='a',peer_key='b')
        self.record=self.root/'var/lib/twebproxy-bridge'/self.owner/'config.json'
        self.agent=self.root/'usr/local/libexec/twebproxy-bridge'/self.owner/'agent.py'
        self.user='twb'+self.owner[:10]
        self.write(self.record,json.dumps(dict(self.config,executor_sha256=migrate_agent.RC1,
                                              management_user=self.user,material_updated=12)).encode(),0o600)
        legacy=ROOT/'tests/dec2026-ssh/rc1-agent.py'
        self.old=legacy.read_bytes() if legacy.is_file() else subprocess.check_output(
            ['git','show','8d7b131d2c1fc0aac3d667aa1a992577de335720:bridge/agent.py'],cwd=ROOT)
        self.assertEqual(hashlib.sha256(self.old).hexdigest(),migrate_agent.RC1)
        self.write(self.agent,self.old,0o755)
        (self.root/'run').mkdir()
        new=(ROOT/'bridge/agent.py').read_bytes()
        self.request={'config':self.config,'candidate':base64.b64encode(new).decode(),
                      'digest':hashlib.sha256(new).hexdigest(),'management_user':self.user}

    def write(self,path,raw,mode):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
        path.chmod(mode)

    def call(self,action):
        return migrate_agent.migrate(dict(self.request,action=action),self.root)

    def test_apply_and_restore_preserve_scope(self):
        original=json.loads(self.record.read_bytes())
        self.assertEqual(self.call('inspect')['digest'],migrate_agent.RC1)
        self.assertEqual(self.call('apply')['digest'],self.request['digest'])
        pending=json.loads(self.record.read_bytes());pending['executor_sha256']=migrate_agent.RC1
        self.assertEqual(pending,original)
        self.assertEqual(self.call('restore')['digest'],migrate_agent.RC1)
        self.assertEqual(self.agent.read_bytes(),self.old)
        self.assertEqual(json.loads(self.record.read_bytes()),original)

    def test_process_loss_between_program_and_descriptor_recovers(self):
        write=migrate_agent.replace
        def interrupted(path,data,mode):
            if path==self.record:
                raise KeyboardInterrupt
            write(path,data,mode)
        with patch.object(migrate_agent,'replace',side_effect=interrupted),self.assertRaises(KeyboardInterrupt):
            self.call('apply')
        self.assertEqual(self.call('inspect'),
                         {'digest':self.request['digest'],'recorded_digest':migrate_agent.RC1})
        self.assertEqual(self.call('restore')['digest'],migrate_agent.RC1)

    def test_wrong_owner_and_digest_fail_before_writing(self):
        before=self.record.read_bytes()
        self.request['config']['client_port']+=1
        with self.assertRaisesRegex(ValueError,'identity mismatch'):self.call('apply')
        self.request['digest']='0'*64
        with self.assertRaisesRegex(ValueError,'digest mismatch'):self.call('apply')
        self.assertEqual(self.record.read_bytes(),before)
        self.assertEqual(self.agent.read_bytes(),self.old)

    def test_third_party_executor_refused(self):
        self.agent.write_bytes(b'other agent')
        with self.assertRaisesRegex(ValueError,'agent version'):self.call('apply')
        self.assertEqual(self.agent.read_bytes(),b'other agent')


if __name__=='__main__':unittest.main(verbosity=2)
