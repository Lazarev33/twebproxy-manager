#!/usr/bin/env python3
"""Exercise real candidate-generated units on fresh isolated lab resources.

This scopes the agent's owned-resource roots to a canary owner on the designated
hosts and leaves the existing Manager/profile/Bridge registry untouched.
"""
import base64
import hashlib
import json
import secrets
import shlex
import subprocess
import sys
import time
from pathlib import Path

from real_poc import Lab, ENTRY, EXIT, HOSTS, EXISTING

OWNER = '739ad03ab5814f6ca74f9690af250d03'
PREFIX = 'twb-'+OWNER[:12]
SSH, MT, STATS, LOCAL = 22483, 24831, 24832, 24833
ROOT = '/etc/twebproxy/bridge'
REPO = Path(__file__).resolve().parents[2]
REMOTE = r'''
import base64, hashlib, json, os, platform, shutil, socket, subprocess, sys
from pathlib import Path
import tempfile, types
p=json.load(sys.stdin);assert platform.node()==p['host'] and os.geteuid()==0
os.umask(0o077)
ident=p['id'];role=p['role'];prefix=p['prefix']
owner=Path('/var/lib/twebproxy-bridge')/ident
code=Path('/usr/local/libexec/twebproxy-bridge')/ident/'agent.py'
source=base64.b64decode(p['agent'])
assert hashlib.sha256(source).hexdigest()==p['agent_digest']
agent=types.ModuleType('agent');agent.__file__=str(code)
sys.modules['agent']=agent
exec(compile(source,str(code),'exec'),agent.__dict__)

def control():
    value=types.ModuleType('controller')
    value.__file__=str(code.with_name('controller.py'))
    sys.modules['paramiko']=types.ModuleType('paramiko')
    exec(compile(base64.b64decode(p['controller']),value.__file__,'exec'),value.__dict__)
    value.ROOT=owner
    value.STATE=owner/'node.json'
    return value

def sc(*args,check=True):
    return subprocess.run(['systemctl',*args],capture_output=True,text=True,check=check,timeout=45)

def assert_owner():
    assert not owner.is_symlink() and (owner/'experiment-owner').read_text()==ident

c=p['config']
action=p['action']
if action=='setup':
    assert not owner.exists() and not code.parent.exists()
    assert not list(Path('/etc/systemd/system').glob(prefix+'-*'))
    for port in ([c['client_port'],c['stats_port'],c['ssh_data_port']] if role=='exit' else [c['local_port']]):
        r=agent.run(['ss','-H','-ltn','sport = :'+str(port)])
        assert not r.stdout
    owner.mkdir(mode=0o700);(owner/'experiment-owner').write_text(ident)
    code.parent.mkdir(mode=0o755);code.parent.chmod(0o755)
    agent.atomic(code,source.decode(),0o755)
    c.update(executor_sha256=p['agent_digest'])
    agent.save(c)
    if role=='entry':
        (owner/'credentials').mkdir(mode=0o700)
        key=control().new_ssh_key('data-key')
        print(json.dumps({'public':key}))
    else:
        normal=Path(p['existing'])
        for asset in ('mtproto-proxy','proxy-secret','proxy-multi.conf'):
            shutil.copyfile(normal/asset,owner/asset)
        agent.atomic(owner/'client-secret',p['secret']+'\n')
        # Reuse the stock binary to validate the generated transport, avoiding
        # any test mutation to current package/global-proc settings.
        assert agent.hidden()
        print(json.dumps(agent.deploy(c)))
elif action=='entry-forward':
    assert_owner()
    s=p['state'];assert agent.hidden()
    agent.atomic(owner/'client-secret',p['secret']+'\n')
    agent.deploy(c)
    control().ssh_forward(s)
    print(json.dumps({'backend_channel':agent.ssh_tcp(c),'owned_loopback':agent.loopback_listening(c)}))
elif action=='watch':
    assert_owner()
    print(json.dumps({'backend_before':agent.ssh_tcp(c),'watch':agent.ssh_watch(c,True),'listener_after':agent.loopback_listening(c)}))
elif action in ('stop','start'):
    assert_owner()
    suffix=p['suffix'];assert suffix in ('mt','ssh-data','forward')
    # Pause the Exit recovery timer for this deliberate persistent outage.
    # Otherwise normal recovery can legitimately win before the Entry probe.
    if role=='exit' and action=='stop':sc('stop',prefix+'-watch.timer')
    sc(action,prefix+'-'+suffix+'.service')
    if role=='exit' and action=='start':sc('start',prefix+'-watch.timer')
    print(json.dumps({'state':sc('is-active',prefix+'-'+suffix,check=False).stdout.strip()}))
elif action=='wg-key':
    assert_owner()
    key=agent.keypath(c)
    assert not key.exists()
    key.parent.mkdir(mode=0o700,exist_ok=True)
    agent.atomic(key,agent.run(['wg','genkey']).stdout)
    print(json.dumps({'public':agent.run(['wg','pubkey'],input=key.read_text()).stdout.strip()}))
elif action=='apply':
    assert_owner()
    if role=='entry':control().stop_forward({'entry':c})
    print(json.dumps(agent.deploy(c)))
elif action=='reenable':
    assert_owner()
    control().ssh_forward(p['state'])
    print(json.dumps({'channel':agent.ssh_tcp(c),'listener':agent.loopback_listening(c)}))
elif action=='scope':
    assert_owner()
    units=['guard','watch','forward'] if role=='entry' else ['guard','mt','ssh-data']
    print(json.dumps({u:sc('show',prefix+'-'+u,'-p','ActiveState,MainPID,NRestarts,MemoryCurrent,CPUUsageNSec,IPIngressBytes,IPAddressAllow,IPAddressDeny').stdout for u in units}))
elif action=='cleanup':
    if owner.exists():
        assert_owner()
        if role=='entry':
            control().stop_forward({'entry':c})
        agent.remove(c)
    print(json.dumps({'owner_absent':not owner.exists(),'agent_absent':not code.parent.exists(),'remaining_units':[x.name for x in Path('/etc/systemd/system').glob(prefix+'-*')]}))
'''

class Experiment(Lab):
    def config(self, address, hostkey):
        role='entry' if address==ENTRY else 'exit'
        local, peer=('10.204.243.1','10.204.243.2') if role=='entry' else ('10.204.243.2','10.204.243.1')
        return dict(schema=1,id=OWNER,role=role,transport='ssh',generation=1,endpoint=address,
                    peer_endpoint=EXIT if role=='entry' else ENTRY,own_ip=local,peer_ip=peer,
                    wg_port=52981,client_port=MT,stats_port=STATS,local_port=LOCAL,
                    backend_id='dec03.invalid--default',public_key='',peer_key='',
                    ssh_data_port=SSH,ssh_host_key=hostkey)

    def invoke(self, address, action, config, **extra):
        p=dict(action=action,config=config,id=OWNER,prefix=PREFIX,host=HOSTS[address],
               role=config['role'],existing=EXISTING,agent=base64.b64encode(self.agent).decode(),
               agent_digest=hashlib.sha256(self.agent).hexdigest(),
               controller=base64.b64encode(self.controller).decode(),**extra)
        # Keep the command below sshd/execve size limits. Code is public, and the
        # only lab secret is in encrypted stdin, never argv.
        r=self.ssh(address,'python3 -c '+shlex.quote(REMOTE),input=json.dumps(p),timeout=120)
        if r.returncode:
            raise RuntimeError(f'{config["role"]} {action} rc={r.returncode}: {r.stderr[-1200:]}')
        return json.loads(r.stdout)

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['run','cleanup'])
    parser.add_argument('--identity',type=Path,required=True)
    parser.add_argument('--known-hosts',type=Path,required=True)
    parser.add_argument('--probe',type=Path)
    args=parser.parse_args()
    helper=Experiment(args.identity,args.known_hosts)
    helper.agent=(REPO/'bridge/agent.py').read_bytes()
    helper.controller=(REPO/'bridge/controller.py').read_bytes()
    hostkey=helper.hostkey.split()[2]
    en,ex=helper.config(ENTRY,hostkey),helper.config(EXIT,hostkey)
    def report(key,value):print(key,json.dumps(value),flush=True)
    if args.action=='cleanup':
        for addr,c in [(ENTRY,en),(EXIT,ex)]: report('cleanup_'+c['role'],helper.invoke(addr,'cleanup',c))
        return
    secret=secrets.token_hex(16)
    try:
        ex['ssh_data_keys']=[helper.invoke(ENTRY,'setup',en)['public']]
        state={'entry':en,'exit':ex,'ip':EXIT,'host_key':hostkey}
        report('exit_setup',helper.invoke(EXIT,'setup',ex,secret=secret))
        report('entry_forward',helper.invoke(ENTRY,'entry-forward',en,state=state,secret=secret))
        path='/var/lib/twebproxy-bridge/'+OWNER
        r=subprocess.run(['scp',*helper.opts,str(args.probe),'root@'+ENTRY+':'+path+'/mtprobe'],capture_output=True,timeout=40)
        assert r.returncode==0
        def probe():
            r=helper.ssh(ENTRY,f'{path}/mtprobe 127.0.0.1:{LOCAL} {path}/client-secret',timeout=23)
            assert r.returncode==0
            return json.loads(r.stdout)
        value=probe();report('initial_protocol',value);assert value['status']=='PASS'
        report('backend_stopped',helper.invoke(EXIT,'stop',ex,suffix='mt'))
        try:
            v=helper.invoke(ENTRY,'watch',en);report('watch_with_no_mt',v)
            assert not v['backend_before'] and not v['listener_after']
            value=probe();report('closed_listener_protocol',value);assert value['status']!='PASS'
        finally:helper.invoke(EXIT,'start',ex,suffix='mt')
        t=time.monotonic()
        for _ in range(12):
            v=helper.invoke(ENTRY,'watch',en)
            if v['watch'] and v['listener_after']:break
            time.sleep(.5)
        value=probe();report('backend_recovered',{'seconds':time.monotonic()-t,'probe':value});assert value['status']=='PASS'
        for addr,c in [(ENTRY,en),(EXIT,ex)]:report('scope_'+c['role'],helper.invoke(addr,'scope',c))
        # Repeat the same owned backend under an explicit WG transition and
        # then rollback to SSH. Public data path is known impaired; never
        # require or mistake mere route installation for WG connectivity.
        wp,fp=helper.invoke(ENTRY,'wg-key',en)['public'],helper.invoke(EXIT,'wg-key',ex)['public']
        en.update(public_key=wp,peer_key=fp)
        ex.update(public_key=fp,peer_key=wp)
        wg_en={k:v for k,v in en.items() if not k.startswith('ssh_') and k!='transport'}
        wg_ex={k:v for k,v in ex.items() if not k.startswith('ssh_') and k!='transport'}
        report('switch_exit_wireguard',helper.invoke(EXIT,'apply',wg_ex))
        report('switch_entry_wireguard',helper.invoke(ENTRY,'apply',wg_en))
        r=helper.ssh(ENTRY,f'{path}/mtprobe {wg_en["peer_ip"]}:{MT} {path}/client-secret',timeout=23)
        assert r.returncode==0
        wg_result=json.loads(r.stdout)
        report('wireguard_protocol',wg_result)
        report('rollback_exit_ssh',helper.invoke(EXIT,'apply',ex))
        report('rollback_entry_ssh',helper.invoke(ENTRY,'apply',en))
        report('rollback_entry_forward',helper.invoke(ENTRY,'reenable',en,state=state))
        value=probe();report('rollback_protocol',value);assert value['status']=='PASS'
        assert wg_result['status']=='PASS'
    finally:
        for addr,c in [(ENTRY,en),(EXIT,ex)]:
            try:report('cleanup_'+c['role'],helper.invoke(addr,'cleanup',c))
            except Exception as e:report('cleanup_error',str(e));raise

if __name__=='__main__':main()
