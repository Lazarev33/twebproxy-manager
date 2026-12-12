#!/usr/bin/env python3
"""Operate only the named, isolated December SSH experiment.

The operator supplies verified known_hosts and an existing administrative key.
Only public forwarding material and an ephemeral lab proxy secret pass over
authenticated SSH; the forwarding private key is generated in place on Entry.
"""
import argparse
import concurrent.futures
import json
import os
import secrets
import socket
import subprocess
import time
from pathlib import Path

ENTRY = os.environ.get('TWP_POC_ENTRY')
EXIT = os.environ.get('TWP_POC_EXIT')
HOSTS = {ENTRY: os.environ.get('TWP_POC_ENTRY_HOSTNAME'),
         EXIT: os.environ.get('TWP_POC_EXIT_HOSTNAME')}
BASELINE = os.environ.get('TWP_POC_BASELINE_NODE')
ROOT = '/run/twp-dec03-poc'
ACCOUNT = 'twpdec03poc'
PREFIX = 'twp-dec03-poc'
SSH_PORT, BACKEND, STATS, LOCAL = 22482, 24821, 24822, 24823
EXISTING = '/var/lib/twebproxy-bridge/'+str(BASELINE)
EXISTING_BIN = '/usr/local/libexec/twebproxy-bridge/'+str(BASELINE)+'/mtproto-proxy'
DCS = ('91.108.56.0/22 91.108.4.0/22 91.108.8.0/22 91.108.16.0/22 '
       '91.108.12.0/22 149.154.160.0/20 91.105.192.0/23 91.108.20.0/22 '
       '185.76.151.0/24 2001:b28:f23d::/48 2001:b28:f23f::/48 '
       '2001:67c:4e8::/48 2001:b28:f23c::/48 2a0a:f280::/32')

REMOTE = r'''
import json, os, platform, pwd, re, shutil, socket, subprocess, sys, time
from pathlib import Path
p=json.load(sys.stdin)
assert os.geteuid()==0 and platform.node()==p['host']
root=Path(p['root']); prefix=p['prefix']; account=p['account']
exit_ip,entry_ip=p['exit'],p['entry']
ssh_port,backend,stats,local=p['ports']
os.umask(0o077)

def action(*args, check=True, timeout=30):
    r=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    if check and r.returncode:
        # Keep process output private except bounded categories.
        detail = r.stderr.strip()[:400] if args[0]=='systemd-run' else ''
        raise RuntimeError(f'{Path(args[0]).name} rc={r.returncode} {detail}')
    return r
def file(name, contents, mode=0o600):
    f=root/name
    fd=os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,'w') as stream:
        os.fchmod(stream.fileno(),mode)
        stream.write(contents)
def start(name, properties, args):
    # Persist only within /run so systemctl stop/start exercises the same unit.
    import shlex
    unit=Path('/run/systemd/system')/(prefix+'-'+name+'.service')
    if not unit.exists():
        unit.write_text('[Unit]\nStartLimitIntervalSec=0\n[Service]\nType=exec\nLimitCORE=0\n'
            +'\n'.join(properties)+'\nExecStart='+shlex.join(args)+'\n')
        action('systemctl','daemon-reload')
    action('systemctl','start',prefix+'-'+name)

def show(name):
    fields='ActiveState,SubState,MainPID,NRestarts,Result,IPIngressBytes,CPUUsageNSec,MemoryCurrent'
    r=action('systemctl','show',prefix+'-'+name,'-p',fields,check=False)
    return dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)
def owned():
    assert not root.is_symlink() and (root/'owner').read_text()==prefix
def absent_port(port):
    assert not action('ss','-H','-ltn','sport = :'+str(port)).stdout, f'occupied {port}'
def cleanup():
    if not root.exists(): return {'result':'absent'}
    owned()
    for u in ('relay','forward','bench','sshd','mt'):
        action('systemctl','stop',prefix+'-'+u,check=False)
        assert show(u).get('ActiveState') in ('inactive','failed',None)
    if p['role']=='exit':
        if action('nft','list','table','inet','twpdec03poc',check=False).returncode==0:
            action('nft','delete','table','inet','twpdec03poc')
        if action('id','-u',account,check=False).returncode==0:
            action('userdel',account)
    for u in ('relay','forward','bench','sshd','mt'):
        (Path('/run/systemd/system')/(prefix+'-'+u+'.service')).unlink(missing_ok=True)
    action('systemctl','daemon-reload')
    shutil.rmtree(root)
    return {'result':'clean'}

op=p['op']
if op=='cleanup':
    print(json.dumps(cleanup()));sys.exit()
if op in ('exit-init','entry-key'):
    assert not root.exists()
    if op=='exit-init':
        assert action('id','-u',account,check=False).returncode!=0
        assert action('nft','list','table','inet','twpdec03poc',check=False).returncode!=0
        for port in (ssh_port,backend,stats):absent_port(port)
        assert 'hidepid=' in action('findmnt','-n','-o','OPTIONS','/proc').stdout
        assert action('setpriv','--reuid=nobody','--regid=nogroup','--clear-groups','test','-r','/proc/1/cmdline',check=False).returncode!=0
    else:absent_port(local)
    root.mkdir(mode=0o700);file('owner',prefix)
else:owned()
if op=='entry-key':
    for name in ('key','unknown-key'):
        action('ssh-keygen','-q','-t','ed25519','-N','','-C',prefix,'-f',str(root/name))
    print(json.dumps({'public':(root/'key.pub').read_text().split()[:2]}))
elif op=='exit-init':
    source=Path(p['existing'])
    # Use the approved RC1 stock binary and current official material in place.
    for name in ('proxy-secret','proxy-multi.conf'):
        shutil.copyfile(source/name,root/name);(root/name).chmod(0o600)
    file('client-secret',p['secret']+'\n')
    assert re.fullmatch(r'[0-9a-f]{32}',p['secret'])
    # Keep the new backend ports private even if stock binding varies by build.
    policy=f'add table inet twpdec03poc {{ }}\nadd chain inet twpdec03poc input {{ type filter hook input priority -9; policy accept; }}\nadd rule inet twpdec03poc input iifname != "lo" tcp dport {{ {backend}, {stats} }} drop\n'
    r=subprocess.run(['nft','-f','-'],input=policy,text=True,capture_output=True,check=True)
    file('run-mt.py',f"""
import os
from pathlib import Path
c=Path(os.environ['CREDENTIALS_DIRECTORY'])
binary={p['binary']!r}
os.execv(binary,[binary,'-H',{str(backend)!r},'-p',{str(stats)!r},'-S',(c/'client-secret').read_text().strip(),'--http-stats','--aes-pwd',str(c/'proxy-secret'),str(c/'proxy-multi.conf'),'-M','1','-C','192'])
""")
    start('mt',['DynamicUser=yes','NoNewPrivileges=yes','ProtectSystem=strict',
                'ProtectProc=invisible','ProcSubset=pid','ProtectHome=yes',
                'Restart=on-failure','RestartSec=3','IPAccounting=yes','IPAddressDeny=0.0.0.0/0 ::/0',
                'IPAddressAllow=127.0.0.0/8 '+p['dcs'],
                *('LoadCredential='+x+':'+str(root/x) for x in ('client-secret','proxy-secret','proxy-multi.conf','run-mt.py'))],
          ['/usr/bin/python3','-I','${CREDENTIALS_DIRECTORY}/run-mt.py'])
    action('useradd','--system','--no-create-home','--home-dir','/nonexistent','--shell','/usr/sbin/nologin','--password','*',account)
    key=p['pub']
    assert key[0]=='ssh-ed25519' and re.fullmatch(r'[A-Za-z0-9+/=]+',key[1])
    # sshd's privileged monitor accesses the key through the account context.
    root.chmod(0o711)
    file('authorized_keys',f'restrict,port-forwarding,from="{entry_ip}",permitopen="127.0.0.1:{backend}" '+ ' '.join(key)+'\n',0o644)
    conf=f"""Port {ssh_port}
ListenAddress {exit_ip}
HostKey /etc/ssh/ssh_host_ed25519_key
PidFile {root}/sshd.pid
UsePAM no
StrictModes yes
AllowUsers {account}@{entry_ip}
AuthorizedKeysFile {root}/authorized_keys
PubkeyAuthentication yes
AuthenticationMethods publickey
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
MaxSessions 0
AllowTcpForwarding local
PermitOpen 127.0.0.1:{backend}
PermitListen none
AllowStreamLocalForwarding no
AllowAgentForwarding no
X11Forwarding no
PermitTunnel no
PermitTTY no
PermitUserRC no
ClientAliveInterval 10
ClientAliveCountMax 3
MaxStartups 4:30:8
LoginGraceTime 12
"""
    file('sshd.conf',conf)
    action('/usr/sbin/sshd','-t','-f',str(root/'sshd.conf'))
    effective=action('/usr/sbin/sshd','-T','-f',str(root/'sshd.conf'),'-C',f'user={account},host={entry_ip},addr={entry_ip}').stdout.splitlines()
    start('sshd',['Restart=on-failure','RestartSec=3','TasksMax=48','MemoryMax=128M',
                  'IPAccounting=yes','IPAddressDeny=0.0.0.0/0 ::/0','IPAddressAllow=127.0.0.0/8 '+entry_ip+'/32'],
          ['/usr/sbin/sshd','-D','-e','-f',str(root/'sshd.conf')])
    time.sleep(2)
    print(json.dumps({'mt':show('mt'),'sshd':show('sshd'),
        'effective':[l for l in effective if l.split()[0] in ('permitopen','permitlisten','allowtcpforwarding','maxsessions','permittty','permitrootlogin','allowstreamlocalforwarding','authenticationmethods','allowusers')],
        'backend_listener':action('ss','-H','-ltn','sport = :'+str(backend)).stdout.splitlines()}))
elif op=='entry-start':
    file('known_hosts',p['hostkey'])
    file('client-secret',p['secret']+'\n')
    ssh=['/usr/bin/ssh','-F','/dev/null','-NT','-p',str(ssh_port),
         '-o','UserKnownHostsFile=${CREDENTIALS_DIRECTORY}/known_hosts','-o','GlobalKnownHostsFile=/dev/null',
         '-o','IdentityFile=${CREDENTIALS_DIRECTORY}/key','-o','IdentitiesOnly=yes',
         '-o','HostKeyAlgorithms=ssh-ed25519','-o','StrictHostKeyChecking=yes','-o','BatchMode=yes',
         '-o','ExitOnForwardFailure=yes','-o','ConnectTimeout=6','-o','IPQoS=none','-o','ServerAliveInterval=5',
         '-o','ServerAliveCountMax=3','-o','ControlMaster=no','-o','Compression=no',
         '-L',f'127.0.0.1:{local}:127.0.0.1:{backend}',account+'@'+exit_ip]
    start('forward',['DynamicUser=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=yes',
                      'PrivateTmp=yes','PrivateDevices=yes','Restart=always','RestartSec=3',
                      'IPAccounting=yes','IPAddressDeny=0.0.0.0/0 ::/0','IPAddressAllow=127.0.0.0/8 '+exit_ip+'/32',
                      'MemoryMax=128M','TasksMax=16',
                      *('LoadCredential='+x+':'+str(root/x) for x in ('key','known_hosts'))],ssh)
    time.sleep(2)
    print(json.dumps({'forward':show('forward'),'local_listener':action('ss','-H','-ltn','sport = :'+str(local)).stdout.splitlines()}))
elif op=='bench':
    assert p['role']=='exit'
    # Replace only the isolated PoC backend with a bounded loopback bulk sender.
    action('systemctl','stop',prefix+'-mt')
    seconds=p.get('sustained',0)
    assert type(seconds) is int and 0<=seconds<=30
    file('bench.py',f"""
import socket,threading,time
def send(conn):
    with conn:
        conn.settimeout(12)
        if {seconds}:
            chunk=b'x'*65536
            start=time.monotonic()
            for step in range({seconds}*8):
                time.sleep(max(0,start+step/8-time.monotonic()))
                conn.sendall(chunk)
        else:
            conn.sendall(b'x'*(8*1024*1024))
with socket.create_server(('127.0.0.1',{backend})) as server:
    while True:
        sock,_=server.accept()
        threading.Thread(target=send,args=(sock,),daemon=True).start()
""")
    start('bench',['DynamicUser=yes','MemoryMax=70M','TasksMax=8',
                   'LoadCredential=bench.py:'+str(root/'bench.py')],
          ['/usr/bin/python3','-I','${CREDENTIALS_DIRECTORY}/bench.py'])
    print(json.dumps(show('bench')))
elif op=='bench-entry':
    import concurrent.futures
    before=show('forward')
    seconds=p.get('sustained',0)
    assert type(seconds) is int and 0<=seconds<=30
    length=seconds*8*65536 if seconds else 8*1024*1024
    def trial(_):
        at=time.monotonic();n=0;tfirst=None
        with socket.create_connection(('127.0.0.1',local),timeout=10) as conn:
            while n<length:
                b=conn.recv(65536)
                if not b:break
                if tfirst is None:tfirst=time.monotonic()-at
                assert b==b'x'*len(b),'payload differs'
                n+=len(b)
        assert n==length,'incomplete stream'
        return {'bytes':n,'seconds':round(time.monotonic()-at,3),'first_byte_ms':round(tfirst*1000,1)}
    idle=trial(0) if not seconds else None
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        started=time.monotonic()
        result=list(pool.map(trial,range(4)))
        wall=time.monotonic()-started
    after=show('forward')
    print(json.dumps({'single':idle,'four_shared_ssh_connection':result,'wall_s':round(wall,3),
       'aggregate_mbit_s':round(sum(x['bytes'] for x in result)*8/wall/1e6,2),
       'ssh_cpu_ms':(int(after['CPUUsageNSec'])-int(before['CPUUsageNSec']))/1e6,
       'ssh_memory_bytes':int(after['MemoryCurrent']),'sustained_seconds':seconds}))
elif op=='snapshot':
    print(json.dumps({x:show(x) for x in ('forward','sshd','mt')}))
elif op in ('stop','start'):
    name=p['name']; assert name in ('sshd','mt','forward')
    action('systemctl',op,prefix+'-'+name)
    print(json.dumps(show(name)))
elif op=='negatives':
    pinned=str(root/'known_hosts')
    base=['ssh','-F','/dev/null','-p',str(ssh_port),'-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlgorithms=ssh-ed25519','-o','GlobalKnownHostsFile=/dev/null','-o','ConnectTimeout=5','-o','IPQoS=none']
    target=account+'@'+exit_ip
    def trial(tail,key='key',kh=pinned):
        try:
            r=action(*base,'-i',str(root/key),'-o','UserKnownHostsFile='+kh,*tail,check=False,timeout=10)
        except subprocess.TimeoutExpired:
            return {'rc':None,'category':'timeout; inconclusive'}
        err=r.stderr.lower()
        category=next((x for x in ('host key verification failed','permission denied','administratively prohibited','session request failed','session open refused','session open failed','remote port forwarding failed','request failed') if x in err),'other')
        return {'rc':r.returncode,'category':category}
    out={
        'shell_command':trial(['-T',target,'id']),
        'subsystem':trial(['-s',target,'sftp']),
        'unrelated_target':trial(['-W','127.0.0.1:22',target]),
        'stats_target':trial(['-W',f'127.0.0.1:{stats}',target]),
        'remote_forward':trial(['-N','-o','ExitOnForwardFailure=yes','-R','127.0.0.1:24829:127.0.0.1:22',target]),
        'wrong_key':trial(['-T',target,'id'],'unknown-key'),
        'unknown_host_key':trial(['-T',target,'id'],kh='/dev/null'),
    }
    print(json.dumps(out))
'''


class Lab:
    def __init__(self, identity, known_hosts):
        import ipaddress, re
        if not (ENTRY and EXIT and ENTRY != EXIT and all(HOSTS.values()) and BASELINE and re.fullmatch('[a-f0-9]{32}', BASELINE)):
            raise ValueError('configure explicitly authorized TWP_POC_* hosts and baseline before running this fixture')
        ipaddress.IPv4Address(ENTRY)
        ipaddress.IPv4Address(EXIT)
        self.opts = ['-F', '/dev/null', '-i', str(identity), '-o', 'IdentitiesOnly=yes',
                     '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                     '-o', 'HostKeyAlgorithms=ssh-ed25519', '-o', 'ConnectTimeout=6',
                     '-o', 'UserKnownHostsFile='+str(known_hosts)]
        match = [line.split()[1:3] for line in known_hosts.read_text().splitlines()
                 if line.startswith(EXIT + ' ssh-ed25519 ')]
        assert len(match) == 1
        self.hostkey = f'[{EXIT}]:{SSH_PORT} '+ ' '.join(match[0])+'\n'

    def ssh(self, host, command, **kwargs):
        return subprocess.run(['ssh', *self.opts, 'root@'+host, command],
                              capture_output=True, text=True, **kwargs)

    def call(self, host, op, **extra):
        import shlex
        p = dict(host=HOSTS[host], role='entry' if host==ENTRY else 'exit',
                 prefix=PREFIX, root=ROOT, account=ACCOUNT, entry=ENTRY, exit=EXIT,
                 ports=[SSH_PORT,BACKEND,STATS,LOCAL], op=op, existing=EXISTING,
                 binary=EXISTING_BIN, dcs=DCS, **extra)
        r=self.ssh(host,'python3 -c '+shlex.quote(REMOTE),input=json.dumps(p),timeout=100)
        if r.returncode:
            raise RuntimeError(f'{p["role"]} {op}, rc {r.returncode}: {r.stderr[-800:]}')
        return json.loads(r.stdout)

    def probe(self, wrong=False):
        result=self.ssh(ENTRY,f'{ROOT}/mtprobe 127.0.0.1:{LOCAL} {ROOT}/client-secret'+(' wrong' if wrong else ''),timeout=24)
        if result.returncode:raise RuntimeError('probe process failed')
        return json.loads(result.stdout)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['start','measure','benchmark','cleanup'])
    parser.add_argument('--identity',type=Path,required=True)
    parser.add_argument('--known-hosts',type=Path,required=True)
    parser.add_argument('--probe',type=Path)
    parser.add_argument('--sustained',type=int,choices=range(31),default=0)
    a=parser.parse_args(); lab=Lab(a.identity,a.known_hosts)
    if a.action=='cleanup':
        for host in (ENTRY,EXIT): print(host,json.dumps(lab.call(host,'cleanup')))
        return
    if a.action=='benchmark':
        print('benchmark_exit',json.dumps(lab.call(EXIT,'bench',sustained=a.sustained)),flush=True)
        try:
            print('benchmark',json.dumps(lab.call(ENTRY,'bench-entry',sustained=a.sustained)),flush=True)
        finally:
            lab.ssh(EXIT,'systemctl stop twp-dec03-poc-bench; systemctl start twp-dec03-poc-mt',timeout=30)
        return
    if a.action=='start':
        assert a.probe and a.probe.is_file()
        pub=lab.call(ENTRY,'entry-key')['public'];secret=secrets.token_hex(16)
        p=subprocess.run(['scp',*lab.opts,str(a.probe),'root@'+ENTRY+':'+ROOT+'/mtprobe'],capture_output=True,timeout=40)
        assert p.returncode==0
        print('exit',json.dumps(lab.call(EXIT,'exit-init',pub=pub,secret=secret)),flush=True)
        print('entry',json.dumps(lab.call(ENTRY,'entry-start',hostkey=lab.hostkey,secret=secret)),flush=True)
        return
    print('positive',json.dumps(lab.probe()),flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        print('parallel',json.dumps(list(pool.map(lambda _:lab.probe(),range(8)))),flush=True)
    print('wrong_secret',json.dumps(lab.probe(wrong=True)),flush=True)
    print('negatives',json.dumps(lab.call(ENTRY,'negatives')),flush=True)
    for name,host in [('mt',EXIT),('sshd',EXIT)]:
        print('stop',name,lab.call(host,'stop',name=name),flush=True)
        try:
            for _ in range(5):
                result=lab.probe()
                if result['status']!='PASS': break
                time.sleep(1)
            print('outage',name,json.dumps(result),flush=True)
        finally:
            print('start',name,lab.call(host,'start',name=name),flush=True)
        t=time.monotonic()
        while time.monotonic()-t<40:
            result=lab.probe()
            if result['status']=='PASS': break
            time.sleep(1)
        print('recover',name,round(time.monotonic()-t,3),json.dumps(result),flush=True)
    for host in (ENTRY,EXIT):
        print('resources',host,json.dumps(lab.call(host,'snapshot')),flush=True)
    for host,port in [(EXIT,BACKEND),(EXIT,STATS),(EXIT,SSH_PORT),(ENTRY,LOCAL),(ENTRY,443)]:
        t=time.monotonic()
        try:
            with socket.create_connection((host,port),2): result='CONNECTED'
        except OSError as e:result=type(e).__name__
        print('external',host,port,result,round(time.monotonic()-t,3),flush=True)

if __name__=='__main__': main()
