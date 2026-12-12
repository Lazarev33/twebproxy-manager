#!/usr/bin/env python3
"""Real PID1 test on the existing marked disposable Ubuntu KVM guest only.

Starts stock RC1 and RC2 relay binaries with normal Manager-compatible
configuration and systemd credentials. Backend is an explicitly synthetic
loopback echo process for readiness, not MTProxy nor Telegram.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

assert os.geteuid()==0 and socket.gethostname()=='twp-dec2026-relay-u24'
assert Path('/etc/twebproxy-disposable-lab').read_bytes()==Path('/etc/machine-id').read_bytes()
assert Path('/proc/1/comm').read_text().strip()=='systemd'
HOST='dec-credentials.invalid'
ROOT=Path('/etc/twebproxy')
INSTANCE=ROOT/'instances'/HOST
BINARY=Path('/usr/local/bin/tproxy-server')
UNIT='twebproxy@'+HOST+'.service'
PREVIOUS='2873a08806d6e4d84830b9b5c4b0ec0f46af91f8'
CANDIDATE='c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8'
HELPER=Path('/root/dec03-rc2/tools/relay-runtime.py')

def emit(key,v):print(key,json.dumps(v,sort_keys=True),flush=True)

def cmd(*args,check=True,timeout=80):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    if check and p.returncode:
        raise RuntimeError(f'{Path(str(args[0])).name} failed, exit={p.returncode}')
    return p

def helper(*args,check=True):
    return cmd('/usr/bin/python3','-I',str(HELPER),*map(str,args),check=check,timeout=370)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(path,data,mode=0o600):
    path.write_text(data);path.chmod(mode)

def ready():
    return cmd('curl','-fsS','--max-time','2','http://127.0.0.1:19833/readyz',check=False).returncode==0

def wait_ready():
    deadline=time.monotonic()+12
    while time.monotonic()<deadline and not ready():time.sleep(.4)
    assert ready()

os.umask(0o077)
assert not INSTANCE.exists() and not BINARY.exists()
assert not list((ROOT/'instances').glob('*/instance.env'))
assert not (ROOT/'global.env').exists()
INSTANCE.mkdir(parents=True,mode=0o700)
(ROOT/'instances').chmod(0o700);ROOT.chmod(0o700)
write(INSTANCE/'instance.env','HOSTNAME='+HOST+'\n')
relayuser='twp-dec03-relay'
cmd('useradd','--system','--no-create-home','--shell','/usr/sbin/nologin',relayuser)
profile={'profiles':[{'name':'default','secret':os.urandom(16).hex(),'backend':'127.0.0.1:19835','carrier_mode':'https'}]}
write(INSTANCE/'profiles.json',json.dumps(profile))
site=Path('/srv/twp-dec03-lab-site');site.mkdir(mode=0o755);site.chmod(0o755)
write(site/'index.html','credential fixture website\n',0o644)
config={'public_hostname':HOST,'listen':'127.0.0.1:19832','admin_listen':'127.0.0.1:19833',
        'public_dir':str(site),'profiles_file':'/run/credentials/'+UNIT+'/profiles.json'}
write(INSTANCE/'config.json',json.dumps(config))
write(ROOT/'global.env','MANAGER_VERSION=0.9.0\nTPROXY_UPSTREAM_COMMIT='+PREVIOUS+'\nOPERATOR_KEEP=yes\n')
baseline={f.name:digest(f) for f in INSTANCE.iterdir()}
shutil.copyfile('/root/tproxy-rc1',BINARY);BINARY.chmod(0o755)
before=digest(BINARY)
# Serve accept/close only. Scope IP filters to loopback in each service.
cmd('systemd-run','--unit=twp-dec03-loopback-backend','--quiet','/usr/bin/python3','-c',
    'import socket; s=socket.create_server(("127.0.0.1",19835)); exec("while True: s.accept()[0].close()")')
base=Path('/etc/systemd/system')/UNIT
write(base,'[Service]\nUser='+relayuser+'\nLoadCredential=config.json:'+str(INSTANCE/'config.json')
      +'\nLoadCredential=profiles.json:'+str(INSTANCE/'profiles.json')
      +'\nExecStart=/usr/local/bin/tproxy-server -config ${CREDENTIALS_DIRECTORY}/config.json\n'
      +'NoNewPrivileges=yes\nProtectSystem=strict\nProtectHome=yes\nRestrictAddressFamilies=AF_INET AF_INET6\n'
      +'IPAddressDeny=any\nIPAddressAllow=localhost\nIPAccounting=yes\n',0o644)
cmd('systemctl','daemon-reload');cmd('systemctl','start',UNIT);wait_ready()
red=cmd('/root/tproxy-rc2','-config',str(INSTANCE/'config.json'),'-profiles-file',str(INSTANCE/'profiles.json'),'-check',check=False)
emit('missing_key_red',{'rc':red.returncode,'mentions_token_key':'token.key' in red.stderr,'old_ready':ready()})
assert red.returncode and 'token.key' in red.stderr
green=helper('update','/root/tproxy-rc2',CANDIDATE,check=False)
emit('update',{'rc':green.returncode,'stdout':green.stdout.strip(),'stderr':green.stderr.strip()})
assert green.returncode==0
wait_ready()
key=INSTANCE/'token.key';key_hash=digest(key)
credential=Path('/run/twebproxy-token-'+HOST)/'token.key'
assert key.stat().st_uid==0 and key.stat().st_mode&0o777==0o600
assert credential.exists() and digest(credential)==key_hash
assert cmd('setpriv','--reuid=nobody','--regid=nogroup','--clear-groups','test','-r',str(key),check=False).returncode!=0
assert all(digest(INSTANCE/f)==sha for f,sha in baseline.items())
assert digest(BINARY)==digest(Path('/root/tproxy-rc2'))
assert 'OPERATOR_KEEP=yes' in (ROOT/'global.env').read_text()
emit('credential_green',{'size':key.stat().st_size,'persistent_mode':oct(key.stat().st_mode&0o777),
                        'service_mode':oct(credential.stat().st_mode&0o777),'nobody_cannot_read':True,
                        'config_and_profiles_unchanged':True,'ready':ready()})
cmd('systemctl','restart',UNIT);wait_ready();assert digest(key)==key_hash
finish=helper('finish',HOST);emit('finish',json.loads(finish.stdout))
assert digest(key)==key_hash
result=helper('rollback');emit('rollback',json.loads(result.stdout))
wait_ready();assert digest(BINARY)==before and digest(key)==key_hash
assert all(digest(INSTANCE/f)==sha for f,sha in baseline.items())
assert 'TPROXY_UPSTREAM_COMMIT='+PREVIOUS in (ROOT/'global.env').read_text()
emit('rollback_postconditions',{'rc1_exact':True,'key_retained':True,'ready':ready()})

hold=base.with_name(base.name+'.d')/'90-lab-hold.conf'
canary=Path('/run/twp-dec03-binary-swap')
marker=Path('/root/dec03-rc2/candidate.hash')
write(marker,digest(Path('/root/tproxy-rc2'))+'\n')
script=Path('/root/dec03-rc2/hold.py')
write(script,"import hashlib,time\nfrom pathlib import Path\n"
      "if hashlib.sha256(Path('/usr/local/bin/tproxy-server').read_bytes()).hexdigest()==Path('/root/dec03-rc2/candidate.hash').read_text().strip():\n"
      " Path('/run/twp-dec03-binary-swap').touch();time.sleep(20)\n")
write(hold,'[Service]\nExecStartPre=+/usr/bin/python3 '+str(script)+'\n',0o644)
cmd('systemctl','daemon-reload')
up=subprocess.Popen(['/usr/bin/python3','-I',str(HELPER),'update','/root/tproxy-rc2',CANDIDATE],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
    deadline=time.monotonic()+25
    while time.monotonic()<deadline and not canary.exists() and up.poll() is None:time.sleep(.15)
    assert canary.exists(), 'did not observe the actual binary swap'
    assert digest(BINARY)==digest(Path('/root/tproxy-rc2'))
    cmd('systemctl','kill','--kill-who=main','--signal=SIGKILL','twebproxy-relay-transaction.service')
    out,err=up.communicate(timeout=90)
    wait_ready()
    assert digest(BINARY)==before and digest(key)==key_hash
    pending=Path('/opt/twebproxy-manager/relay/runtime/pending.json')
    assert not pending.exists()
    emit('sigkill',{'worker_sigkill_observed':True,'caller_rc':up.returncode,
                    'rc1_exact':True,'ready':ready(),'pending_cleared':True,'key_retained':True})
finally:
    if up.poll() is None:up.terminate();up.wait(timeout=10)
    hold.unlink(missing_ok=True);canary.unlink(missing_ok=True)
    cmd('systemctl','daemon-reload')
