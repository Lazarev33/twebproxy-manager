import os,hashlib,json,subprocess,socket
from pathlib import Path
assert os.geteuid()==0 and socket.gethostname()=='VM-192306'
P=Path('/root/twp-rc2-complete-private');V=P/'clean-rc2';V.mkdir(mode=0o700);os.umask(0o077)
base=Path('/root/twp-gate3-private/clean-vm/noble-server-cloudimg-amd64.img');expected='04e8f2461a16a44e78a370284471f29616cdd9baf1893df25807b71f985b6c94';assert hashlib.file_digest(base.open('rb'),'sha256').hexdigest()==expected
assert not subprocess.check_output(['ss','-H','-ltn','sport = :22346']).strip()
subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-C','DEC2026 disposable relay VM','-f',str(V/'control_ed25519')],check=True)
public=(V/'control_ed25519.pub').read_text().strip();disk=V/'root.qcow2';seed=V/'seed.img'
subprocess.run(['qemu-img','create','-q','-f','qcow2','-F','qcow2','-b',str(base),str(disk),'12G'],check=True)
user={'disable_root':False,'ssh_pwauth':False,'users':[{'name':'root','lock_passwd':True,'ssh_authorized_keys':[public]}],'runcmd':[['cp','/etc/machine-id','/etc/twebproxy-disposable-lab'],['chmod','0600','/etc/twebproxy-disposable-lab'],['sh','-c','printf "TWP_LAB_HOSTKEY "; ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub']]}
(V/'user-data').write_text('#cloud-config\n'+json.dumps(user)+'\n');(V/'meta-data').write_text('instance-id: twp-rc2-clean-u24\nlocal-hostname: twp-rc2-clean-u24\n')
subprocess.run(['cloud-localds',str(seed),str(V/'user-data'),str(V/'meta-data')],check=True)
args=['systemd-run','--unit=twp-rc2-clean-u24','--property=MemoryMax=3000M','--property=OOMPolicy=stop','/usr/bin/qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','2','-m','1536','-display','none','-serial','file:'+str(V/'console.log'),'-monitor','none','-drive','file='+str(disk)+',format=qcow2,if=virtio,cache=none','-drive','file='+str(seed)+',format=raw,if=virtio,cache=none','-netdev','user,id=net,hostfwd=tcp:127.0.0.1:22346-:22,hostfwd=tcp:127.0.0.1:22446-:443','-device','virtio-net-pci,netdev=net,mac=52:54:00:90:00:25']
subprocess.run(args,check=True)
print('NEW_OFFICIAL_UBUNTU24_QUICK_VM_STARTED; hostfirewall/routes unchanged')
