from lab_access import ssh,scp,P,opts
from pathlib import Path
import subprocess, re, json, concurrent.futures
R=Path('/root/projects/twebproxy/release-prep-v026')
E=Path('/root/projects/twebproxy/rc2-completion-evidence')
upstream='c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8'
# RC2 source compiled independently at the validated upstream revision.
scp('entry',Path('/root/twp-dec2026-private/tproxy-rc2'),'/root/tproxy-rc2')
r=ssh('entry',"python3 -I /root/verified-rc2/tools/relay-runtime.py update /root/tproxy-rc2 "+upstream,timeout=420,check=False)
(E/'lab-relay-rc2-update.log').write_text(f'rc={r.returncode}\n'+r.stdout+r.stderr)
assert r.returncode==0
env='/root/twp-finalrc-live-private/probe-venv/bin/python'
secret=P/'synthetic-client-secret'
p=ssh('entry','twebproxy bridge-internal credential bridge-rc.invalid default')
key=json.loads(p.stdout)['secret']
if len(key)==34 and key.startswith('dd'):key=key[2:]
assert re.fullmatch('[a-f0-9]{32}',key)
secret.touch(mode=0o600,exist_ok=False);secret.write_text(key)
ca=P/'ssh-bridge-ca.crt'
subprocess.run(['scp',*opts('entry',True),'root@127.0.0.1:/etc/ssl/twebproxy-finalrc/ca.crt',str(ca)],check=True)
try:
    for mode in ('https','https-lanes','websocket','websocket-lanes'):
        # CLI carrier changes are deliberately blocked on active Bridge.
        # On the disposable guest change the profile carrier through the
        # canonical writer and rederive the unchanged backend mapping.
        p=ssh('entry',f"""TWEBPROXY_NO_LOG=1 bash -c 'source /usr/local/sbin/twebproxy
load_profile bridge-rc.invalid default
CARRIER_MODE={mode}
save_profile bridge-rc.invalid default
rebuild_profiles_json bridge-rc.invalid
restart_relay_wait_ready bridge-rc.invalid'""",timeout=80,check=False)
        if p.returncode:
            print(mode,'fixture profile configuration failed',p.returncode,flush=True)
            (E/f'lab-carrier-{mode}.json').write_text(json.dumps({
                'carrier':mode,'status':'NOT_EXECUTED','reason':'fixture profile configuration failed',
                'fixture_rc':p.returncode})+'\n')
            continue
        try:
            r=subprocess.run([env,str(R/'tests/final-rc/live_transport_probe.py'),'--hostname','bridge-rc.invalid',
               '--mode',mode,'--secret-file',str(secret),'--connect-host','127.0.0.1','--port','22444','--ca-file',str(ca)],
               capture_output=True,text=True,timeout=55)
        except subprocess.TimeoutExpired:
            (E/f'lab-carrier-{mode}.json').write_text(json.dumps({
                'carrier':mode,'status':'FAIL','reason':'whole probe exceeded 55 seconds'})+'\n')
            print(mode,'timeout',flush=True)
            continue
        (E/f'lab-carrier-{mode}.json').write_text(r.stdout)
        print(mode,r.returncode,flush=True)
finally:secret.unlink(missing_ok=True)
