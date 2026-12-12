from lab_access import ssh,scp,P
from pathlib import Path
import base64, json, os, re, shlex, time
E=Path('/root/projects/twebproxy/rc2-completion-evidence')
R=Path('/root/projects/twebproxy/release-prep-v026')
env='TWEBPROXY_NO_LOG=1 TWEBPROXY_UI_LANGUAGE=en '
def run(name,role,command,expected=0,timeout=200):
    p=ssh(role,command,check=False,timeout=timeout)
    raw=p.stdout+p.stderr
    (P/(name+'.private')).write_text(raw)
    safe=re.sub(r'(?:tg://|https://t.me/)[^\s]+|(?i:secret=)[^\s&]+|(?i:bridge=)[^\s&]+','[redacted]',raw)
    (E/(name+'.log')).write_text(f'rc={p.returncode}\n'+safe)
    print(name,p.returncode,flush=True)
    assert p.returncode==expected
    return p
run('lab-rc2-switch-to-ssh','entry',env+'twebproxy foreign-node switch --transport ssh --ssh-data-port 22482 --approve')
run('lab-rc2-ssh-status','entry',env+'twebproxy foreign-node status')
ssh('entry',"install -m 600 /etc/twebproxy/bridge/credentials/data-key /root/lab-old-data-key")
run('lab-rc2-rotation','entry',env+'twebproxy foreign-node rotate-transport-key --approve')
r=ssh('entry',"""python3 - <<'GUEST'
import json
s=json.load(open('/etc/twebproxy/bridge/node.json'))
print('twf'+s['id'][:10])
GUEST""")
user=r.stdout.strip()
common="ssh -F /dev/null -p 22482 -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=/etc/twebproxy/bridge/credentials/data-known-hosts -o ConnectTimeout=5"
for key in ('/root/lab-old-data-key','/etc/twebproxy/bridge/credentials/data-key'):
    name='revoked' if key.startswith('/root') else 'current'
    p=ssh('entry',f"{common} -v -i {key} {user}@192.0.2.21 id",check=False,timeout=27)
    accepted='Authenticated to' in p.stderr
    denied='Permission denied (publickey)' in p.stderr
    (E/f'lab-key-{name}.json').write_text(json.dumps({'rc':p.returncode,'authenticated':accepted,'publickey_denied':denied})+'\n')
    assert p.returncode==255 and (denied and not accepted if name=='revoked' else accepted)
ssh('entry','unlink /root/lab-old-data-key')
run('lab-rc2-repair','entry',env+'twebproxy foreign-node repair')
run('lab-rc2-reconnect','entry',env+'twebproxy foreign-node reconnect')
# Save host boot identities and require fresh IDs after restart.
# QEMU's point-to-point link belongs to the host processes and stays open.
for role in ('exit','entry'):
    prev=ssh(role,'cat /proc/sys/kernel/random/boot_id').stdout.strip()
    ssh(role,'systemctl reboot',check=False)
    end=time.monotonic()+120
    while time.monotonic()<end:
        try:
            now=ssh(role,'cat /proc/sys/kernel/random/boot_id',timeout=6,check=False).stdout.strip()
            if now and now!=prev:break
        except Exception:pass
        time.sleep(3)
    else:raise RuntimeError('guest reboot not verified')
    print(role,'new boot confirmed',flush=True)
    (E/f'lab-reboot-{role}-boot-id.json').write_text(json.dumps({'changed':now!=prev})+'\n')
    time.sleep(22)
    run('lab-rc2-reboot-'+role,'entry',env+"twebproxy foreign-node status | jq -e 'select(.checks[\"bridge.exit.tcp\"]==\"OK\" and .checks[\"bridge.relay.ready\"]==\"OK\")'")
if os.environ.get('TWP_TEST_SKIP_REMOVE')=='1':raise SystemExit(0)
run('lab-rc2-back-to-wireguard','entry',env+'twebproxy foreign-node switch --transport wireguard --approve')
run('lab-rc2-remove','entry',env+'twebproxy foreign-node remove --approve')
run('lab-rc2-cleanup','entry',"""test ! -e /etc/twebproxy/bridge/node.json &&
systemctl is-active --quiet twebproxy@bridge-rc.invalid twebproxy-mtproxy@bridge-rc.invalid--default &&
twebproxy foreign-node status""")
