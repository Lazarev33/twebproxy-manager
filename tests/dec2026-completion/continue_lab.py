from lab_access import ssh, P
import re, json, concurrent.futures
with concurrent.futures.ThreadPoolExecutor() as pool:
    install=pool.submit(ssh,'entry',"""cmp -s /etc/twebproxy-disposable-lab /etc/machine-id &&
systemd-run --quiet --unit=twp-rc2-entry-rc1-retry --property=RuntimeMaxSec=2000 /bin/bash -c '
umask 077; export HOME=/root GOMAXPROCS=2 GOFLAGS=-p=2 TWEBPROXY_UI_LANGUAGE=ru TWEBPROXY_NO_LOG=1 TWEBPROXY_ERROR_SNAPSHOT=1 NEEDRESTART_MODE=l
export PATH=/opt/go1.27.5/bin:$PATH
bash /root/finalrc-candidate/twebproxy-manager.sh tui-internal advanced-add </root/rc1-answers >/root/rc1-retry.private 2>&1'""")
    key=ssh('entry',"umask 077; ssh-keygen -q -t ed25519 -N '' -f /root/.ssh/rc2-lab-bootstrap; cat /root/.ssh/rc2-lab-bootstrap.pub")
    pub=key.stdout.strip()
    assert re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/=]+ root@twp-finalrc-clean-entry',pub)
    import shlex
    ssh('exit','printf "%s\\n" '+shlex.quote(pub)+' >> /root/.ssh/authorized_keys')
    install.result()
