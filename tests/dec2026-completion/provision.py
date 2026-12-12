from lab_access import ssh, P
import base64, hashlib, subprocess, re, time
record=P/'provision.private'
until=time.monotonic()+540
while time.monotonic()<until:
    p=ssh('entry','test -x /usr/local/sbin/twebproxy; systemctl is-active twp-rc2-entry-rc1-retry',check=False)
    if p.stdout.strip()=='active':
        time.sleep(5);continue
    status=ssh('entry','test -x /usr/local/sbin/twebproxy && systemctl is-active --quiet twebproxy@bridge-rc.invalid',check=False)
    if status.returncode==0:break
    print('RC1 installer did not start relay',flush=True)
    raise SystemExit(1)
else:raise SystemExit('install wait timeout')
pub=(P/'exit-known_hosts').read_text().split()[2]
fingerprint='SHA256:'+base64.b64encode(hashlib.sha256(base64.b64decode(pub)).digest()).decode().rstrip('=')
cmd='''cmp -s /etc/twebproxy-disposable-lab /etc/machine-id &&
systemd-run --quiet --unit=twp-rc1-provision --property=RuntimeMaxSec=1600 /bin/bash -c '
umask 077; export HOME=/root TWEBPROXY_NO_LOG=1 TWEBPROXY_UI_LANGUAGE=en
exec /usr/local/sbin/twebproxy foreign-node add --host 192.0.2.21 --port 22 --user root --auth key --identity /root/.ssh/rc2-lab-bootstrap --fingerprint '''+fingerprint+''' --entry-endpoint 192.0.2.20 --instance bridge-rc.invalid --approve >/root/rc1-provision.private 2>&1' '''
print(ssh('entry',cmd).returncode)
