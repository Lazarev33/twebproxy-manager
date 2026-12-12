#!/usr/bin/env python3
"""RC2/RC3 management recovery on the previously enrolled disposable KVM pair."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tests/dec2026-completion'))
from lab_access import scp, ssh

parser = argparse.ArgumentParser()
parser.add_argument('runtime', type=Path)
parser.add_argument('evidence', type=Path)
a = parser.parse_args()
a.evidence.mkdir(exist_ok=True)
digest = hashlib.sha256(a.runtime.read_bytes()).hexdigest()
for role in ('entry', 'exit'):
    ssh(role, 'cmp -s /etc/twebproxy-disposable-lab /etc/machine-id')


def s(command, timeout=100):
    return ssh('entry', command, timeout=timeout).stdout.strip()


def record(label):
    raw = json.loads(s('TWEBPROXY_NO_LOG=1 twebproxy foreign-node status'))
    checks = raw['checks']
    details = {'checks': checks, 'transport': raw['transport'], 'relay_http': raw['relay_http'],
               'category': raw.get('remote', {}).get('category')}
    details['forwarder'] = s('''systemctl show $(systemctl list-units --plain --no-legend 'twb-*-forward.service' | awk 'NR==1 {print $1}') -p MainPID -p InvocationID -p NRestarts''')
    (a.evidence/(label+'.json')).write_text(json.dumps(details, indent=2)+'\n')
    print(label,checks['bridge.management.ssh'],details['relay_http'],details['category'],flush=True)
    assert raw['transport']=='ssh' and raw['relay_http']=={'healthz':200,'readyz':200}
    assert checks['bridge.exit.tcp']=='OK'
    return details


scp('entry',ROOT/'tests/rc3/management-gate.py','/root/rc3-management-gate.py')
scp('entry',a.runtime,'/root/rc3-runtime.tar.gz')
backup='/root/rc3-node-before-management-gate'
assert not s('test ! -e '+backup)
s('install -m 600 /etc/twebproxy/bridge/node.json '+backup)
s('systemd-run --quiet --collect --unit=twp-rc3-management-gate /usr/bin/python3 /root/rc3-management-gate.py')
try:
    s('''python3 - <<'GUEST'
import json,os
from pathlib import Path
p=Path('/etc/twebproxy/bridge/node.json'); q=p.with_suffix('.rc3-test'); s=json.loads(p.read_bytes())
assert s['ip']=='192.0.2.21' and s['port']==22 and s['entry']['transport']=='ssh'
s.update(ip='192.0.2.20',port=2222)
with q.open('x') as out:
 os.fchmod(out.fileno(),0o600); json.dump(s,out)
os.replace(q,p)
GUEST''')
    base=record('rc3-management-gate-baseline')
    assert base['checks']['bridge.management.ssh']=='OK'
    s("printf 'closed\\n' > /run/twp-rc3-management-gate")
    failed=record('rc3-management-gate-closed')
    assert failed['checks']['bridge.management.ssh']=='ERROR' and failed['category'] in ('BANNER_FAILED','HANDSHAKE_FAILED')
    assert failed['forwarder']==base['forwarder']
    s("printf 'once\\n' > /run/twp-rc3-management-gate")
    recovered=record('rc3-management-gate-recovered')
    assert recovered['checks']['bridge.management.ssh']=='OK' and recovered['forwarder']==base['forwarder']
    s('test ! -e /run/twp-rc3-management-gate')
finally:
    s('mv -f '+backup+' /etc/twebproxy/bridge/node.json; systemctl stop twp-rc3-management-gate; rm -f /run/twp-rc3-management-gate')

for role in ('exit', 'entry'):
    before=ssh(role,'cat /proc/sys/kernel/random/boot_id').stdout.strip()
    ssh(role,'cmp -s /etc/twebproxy-disposable-lab /etc/machine-id && systemctl reboot',check=False)
    deadline=time.monotonic()+120
    while time.monotonic()<deadline:
        try:
            now=ssh(role,'cat /proc/sys/kernel/random/boot_id',timeout=6,check=False).stdout.strip()
            if now and now!=before:
                break
        except Exception:
            pass
        time.sleep(2)
    else:
        raise RuntimeError('guest reboot not verified')
    print(role,'new boot ID',flush=True)
    time.sleep(22)
    result=record('rc3-post-reboot-'+role)
    assert result['checks']['bridge.management.ssh']=='OK'
