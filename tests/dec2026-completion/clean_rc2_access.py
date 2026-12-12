import base64, hashlib, re, subprocess, time, sys
from pathlib import Path
P=Path('/root/twp-rc2-complete-private/clean-rc2')
PORT={'entry':22346}
def opts(role,scp=False):
    return ['-F','/dev/null','-P' if scp else '-p',str(PORT[role]),'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','HostKeyAlgorithms=ssh-ed25519','-o','UserKnownHostsFile='+str(P/(role+'-known_hosts')),'-i',str(P/'control_ed25519')]
def ssh(role,cmd,data=None,timeout=60,check=True):
    return subprocess.run(['ssh',*opts(role),'root@127.0.0.1',cmd],input=data,text=True,capture_output=True,timeout=timeout,check=check)
def scp(role,src,dst):
    subprocess.run(['scp',*opts(role,True),str(src),'root@127.0.0.1:'+dst],timeout=60,check=True)
if __name__=='__main__':
    for role,port in PORT.items():
        deadline=time.monotonic()+120
        while True:
            m=re.search(r'TWP_LAB_HOSTKEY 256 (SHA256:[A-Za-z0-9+/]+)',(P/'console.log').read_text(errors='replace'))
            if m:break
            assert time.monotonic()<deadline
            time.sleep(2)
        r=subprocess.run(['ssh-keyscan','-T','6','-p',str(port),'-t','ed25519','127.0.0.1'],capture_output=True,text=True,check=True)
        line=next(x for x in r.stdout.splitlines() if x.startswith(f'[127.0.0.1]:{port} ssh-ed25519 '))
        fp='SHA256:'+base64.b64encode(hashlib.sha256(base64.b64decode(line.split()[2])).digest()).decode().rstrip('=')
        assert fp==m[1]
        (P/(role+'-known_hosts')).write_text(line+'\n')
        (P/(role+'-known_hosts')).chmod(0o600)
        print(role,fp,ssh(role,'cmp -s /etc/twebproxy-disposable-lab /etc/machine-id && hostname && systemd-detect-virt').stdout.strip())

    runtime=P.parent/'runtime.tar.gz'
    digest=hashlib.sha256(runtime.read_bytes()).hexdigest()
    scp('entry',runtime,'/root/rc2-runtime.tar.gz')
    source=Path('/root/projects/twebproxy/release-prep-v026/tests/final-rc/install_clean_entry.py').read_text()
    source=source.replace('twp-finalrc-clean-entry','twp-rc2-clean-u24').replace('192.0.2.20','10.0.2.15')
    ssh('entry','umask 077; cat > /root/install_clean_rc2.py',data=source)
    ssh('entry',"systemd-run --quiet --unit=twp-rc2-install-fresh --property=RuntimeMaxSec=2000 /bin/bash -c 'umask 077; export NEEDRESTART_MODE=l; unset HOME; exec python3 /root/install_clean_rc2.py /root/rc2-runtime.tar.gz "+digest+" >/root/clean-rc2.private 2>&1'")
    print('RC2 normal Advanced Setup started',digest)
