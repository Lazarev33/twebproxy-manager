#!/usr/bin/env python3
"""Switch, remove and re-enroll via installed RC2 CLI on the marked guest pair."""
import base64
import hashlib
import json
from pathlib import Path
import re

from lab_access import P, ssh

E = Path('/root/projects/twebproxy/rc2-completion-evidence')
ENV = 'HOME=/root TWEBPROXY_NO_LOG=1 TWEBPROXY_UI_LANGUAGE=en '
for role in ('entry', 'exit'):
    ssh(role, 'cmp -s /etc/twebproxy-disposable-lab /etc/machine-id')


def run(label, command, timeout=160):
    p = ssh('entry', ENV + command, timeout=timeout, check=False)
    raw = p.stdout + p.stderr
    (P / f'{label}.private').write_text(raw)
    sanitized = re.sub(r'(?:tg://|https://t.me/)[^\s]+|(?i:secret=)[^\s&]+|(?i:bridge=)[^\s&]+', '[redacted]', raw)
    (E / f'{label}.log').write_text(f'rc={p.returncode}\n' + sanitized)
    print(label, p.returncode, flush=True)
    assert p.returncode == 0
    return p.stdout


node = json.loads(run('lab-rc2-before-removal', 'twebproxy foreign-node status'))
run('lab-rc2-switch-to-wireguard', 'twebproxy foreign-node switch --transport wireguard --approve')
run('lab-rc2-wireguard-status', "twebproxy foreign-node status | jq -e 'select(.transport==\"wireguard\" and .checks[\"bridge.exit.tcp\"]==\"OK\")'")
run('lab-rc2-remove-migrated', 'twebproxy foreign-node remove --approve')
assert re.fullmatch('[a-f0-9]{32}', node['id'])
ssh('exit', f"test ! -e /var/lib/twebproxy-bridge/{node['id']} && systemctl is-active --quiet ssh")
run('lab-rc2-restored-local', "bash -ec 'test ! -e /etc/twebproxy/bridge/node.json; systemctl is-active --quiet twebproxy@bridge-rc.invalid twebproxy-mtproxy@bridge-rc.invalid--default'")
pinned = (P/'exit-known_hosts').read_text().split()[2]
fingerprint = 'SHA256:' + base64.b64encode(hashlib.sha256(base64.b64decode(pinned)).digest()).decode().rstrip('=')
run('lab-rc2-fresh-ssh-enrollment', 'twebproxy foreign-node add --host 192.0.2.21 --port 22 '
    '--user root --auth key --identity /root/.ssh/rc2-lab-bootstrap --fingerprint '+fingerprint+
    ' --entry-endpoint 192.0.2.20 --instance bridge-rc.invalid --transport ssh --ssh-data-port 22482 --approve', timeout=430)
node = json.loads(run('lab-rc2-fresh-ssh-status', 'twebproxy foreign-node status'))
assert node['transport'] == 'ssh' and node['checks']['bridge.exit.tcp'] == 'OK'
assert re.fullmatch('[a-f0-9]{32}', node['id'])
run('lab-rc2-remove-fresh-ssh', 'twebproxy foreign-node remove --approve')
ssh('exit', f"test ! -e /var/lib/twebproxy-bridge/{node['id']} && ! ss -H -ltn 'sport = :22482' | grep -q . && systemctl is-active --quiet ssh")
run('lab-rc2-cleanup-complete', "bash -ec 'test ! -e /etc/twebproxy/bridge/node.json; systemctl is-active --quiet twebproxy@bridge-rc.invalid twebproxy-mtproxy@bridge-rc.invalid--default; twebproxy foreign-node status'")
