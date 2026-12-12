#!/usr/bin/env python3
"""Run on the marked retained Entry KVM through lab_access. Never on a VPS."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'tests/dec2026-completion'))
from lab_access import ssh, scp
parser = argparse.ArgumentParser()
parser.add_argument('package', type=Path)
parser.add_argument('evidence', type=Path)
a = parser.parse_args()
a.evidence.mkdir(exist_ok=True, parents=True)
assert ssh('entry','cmp /etc/twebproxy-disposable-lab /etc/machine-id && hostname').stdout.strip()=='twp-finalrc-clean-entry'
host='bridge-rc.invalid'
archive='twebproxy-manager-v0.9.0-rc4-distribution.tar.gz'
digest=hashlib.sha256((a.package/archive).read_bytes()).hexdigest()
remote='/root/rc4-accepted-installer'


def run(cmd, timeout=100, check=True):
    return ssh('entry', 'export TWEBPROXY_NO_LOG=1 TWEBPROXY_UI_LANGUAGE=en NO_COLOR=1; '+cmd,
               timeout=timeout, check=check)


def files():
    # Hashes remain in the harness, not in public evidence.
    return run(f'sha256sum /etc/twebproxy/bridge/node.json /etc/twebproxy/instances/{host}/profiles.json /etc/ssl/twebproxy-finalrc/leaf.crt').stdout


run(f'install -d -m700 {remote}')
for name in ('install.sh', archive+'.sha256'):
    scp('entry', a.package/name, remote+'/'+name)
cmd=f'cd /; bash {remote}/install.sh {digest}'
assert run(cmd, check=False).returncode!=0
run(f'printf invalid > {remote}/{archive}')
assert run(cmd, check=False).returncode!=0
scp('entry',a.package/archive,remote+'/'+archive)
before=files()
version=run("sed -n '/^MANAGER_RELEASE_VERSION=/p' /usr/local/sbin/twebproxy").stdout
if '0.9.0-rc4' in version:
    # Revert an earlier private build with the ordinary tested rollback.
    choices=run("twebproxy manager-backup-list | sed -n '/^backup_id=dist-/p'").stdout.splitlines()
    for line in choices:
        backup=line.split()[0].removeprefix('backup_id=')
        if '0.9.0-rc3' in run(f"grep '^MANAGER_RELEASE_VERSION=' /var/lib/twebproxy/distribution-backups/{backup}/manager.sh").stdout:
            run(f"printf 'yes\\n' | twebproxy manager-rollback {backup}")
            break
assert '0.9.0-rc3' in run("sed -n '/^MANAGER_RELEASE_VERSION=/p' /usr/local/sbin/twebproxy").stdout
upgrade=run(cmd,timeout=140).stdout
assert 'UPDATE_SUCCESS' in upgrade and files()==before
print('INSTALLER_MISSING_CORRUPT_EXACT_PASS',flush=True)
(a.evidence/'installer.txt').write_text('Missing and corrupted archives refused. From cwd /, the packaged installer invoked the authenticated Manager updater and preserved the site, profile and SSH Bridge state.\n'+upgrade)

def get(path='/'):
    return run(f'curl --noproxy "*" -fsS --max-time 8 https://{host}{path}').stdout

def change(mode,arg=''):
    return run(f'twebproxy tui-internal site-change {host} {mode} {arg}')

def ready():
    raw=run(f'twebproxy --json status {host}').stdout
    data=json.loads(raw); checks={x['id']:x['status'] for x in data['checks']}
    assert checks['relay.readyz']=='OK' and checks['bridge.web.client']=='UNKNOWN', checks
    bridge = json.loads(run('twebproxy --json foreign-node status').stdout)
    assert bridge['transport']=='ssh' and bridge['checks']['bridge.management.ssh']=='OK', bridge['checks']
    assert files()==before

original=get()
run("install -d -m700 /root/rc4-public-files; printf '<html>RC4 custom site</html>\\n' > /root/rc4-public-files/index.html")
run('ln -sf /etc/shadow /root/rc4-public-files/disallowed.txt')
assert run(f'twebproxy tui-internal site-change {host} directory /root/rc4-public-files',check=False).returncode!=0
assert get()==original
run('unlink /root/rc4-public-files/disallowed.txt')
change('directory','/root/rc4-public-files')
assert 'RC4 custom site' in get();ready()
change('default');assert 'RC4 custom site' not in get();ready()
change('restore');assert 'RC4 custom site' in get();ready()
assert run(f'twebproxy tui-internal site-change {host} upstream 39999',check=False).returncode!=0
assert 'RC4 custom site' in get();ready()
run("install -d -m755 /root/rc4-app; printf '<html>RC4 local app</html>\\n' > /root/rc4-app/index.html; systemd-run --quiet --collect --unit=twp-rc4-demo-app /usr/bin/python3 -m http.server 39080 --bind 127.0.0.1 --directory /root/rc4-app")
try:
    change('upstream','39080'); assert 'RC4 local app' in get();ready()
    change('restore');assert 'RC4 custom site' in get();ready()
finally:
    run('systemctl stop twp-rc4-demo-app',check=False)
(a.evidence/'website.txt').write_text('Actual HTTPS through Nginx and the managed relay. Custom HTML, built-in recovery, previous-site restoration, app source and recovery passed. Symlink and unavailable app rejected. Relay readiness, SSH Bridge state, profile and certificate preserved.\n')
print('WEBSITE_END_TO_END_PASS',flush=True)
