from lab_access import ssh,scp,P
from pathlib import Path
import hashlib,shlex,json,time,sys,re
E=Path('/root/projects/twebproxy/rc2-completion-evidence')
R=Path('/root/twp-rc2-complete-private/runtime.tar.gz')
hash_=hashlib.sha256(R.read_bytes()).hexdigest()
scp('entry',R,'/root/rc2-runtime.tar.gz')
ssh('entry',"install -d -m700 /root/verified-rc2 && tar -xzf /root/rc2-runtime.tar.gz -C /root/verified-rc2")
args=f'/usr/bin/python3 -I /root/verified-rc2/tools/bridge-migrate.py ACTION --archive /root/rc2-runtime.tar.gz --sha256 {hash_} --identity /root/.ssh/rc2-lab-bootstrap --approve'
def record(label,command,expected=0):
    r=ssh('entry',command,timeout=140,check=False)
    raw=r.stdout+r.stderr
    (P/(label+'.private')).write_text(raw)
    (E/(label+'.log')).write_text(f'rc={r.returncode}\n'+re.sub(r'(?:tg://|https://t.me/)[^\s]+|(?i:secret=)[^\s]+','[redacted]',raw))
    print(label,r.returncode,flush=True)
    assert r.returncode in (expected if isinstance(expected,tuple) else (expected,))
verify="""python3 - <<'GUEST'
import hashlib,json,subprocess
from pathlib import Path
node=json.loads(Path('/etc/twebproxy/bridge/node.json').read_bytes())
host=node['hostname'];root=Path('/etc/twebproxy/instances')/host
paths=[root/'profiles.json',root/'bridge.json',root/'instance.env',root/'config.json',
       Path('/srv/twebproxy')/host/'index.html',Path('/etc/ssl/twebproxy-finalrc/leaf.crt'),
       Path('/etc/twebproxy/bridge/credentials/management-key')]
value={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
sig=Path('/root/rc1-preservation.json')
if sig.exists():assert value==json.loads(sig.read_bytes())
else:sig.write_text(json.dumps(value));sig.chmod(0o600)
o=json.loads(subprocess.check_output(['/usr/local/sbin/twebproxy','foreign-node','status']))
assert o['checks']['bridge.exit.tcp']=='OK' and o['checks']['bridge.exit.service']=='OK'
print(json.dumps({'profile_site_tls_credentials_byte_exact':True,'checks':o['checks'],'phase':o['phase'],'transport':o.get('transport','wireguard'),'agent_digest':node['executor_digest']}))
GUEST"""
record('before-migration',verify)
record('wrong-artifact',args.replace('ACTION','apply').replace(hash_,'0'*64),1)
record('before-migration-recheck',verify)
# Fault trigger on the actual distribution replacement boundary.
crash='''import importlib.util,os,signal,sys
from pathlib import Path
p=Path("/root/verified-rc2/tools/bridge-migrate.py")
spec=importlib.util.spec_from_file_location("fixture",p)
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
load=driver.load_module
def hook(name,path):
 m=load(name,path)
 if name=="twp_migration_engine":
  init=m.Engine.__init__
  def with_event(self,*a,**kw):
   init(self,*a,**kw)
   def kill(phase):
    if phase=="primary-replaced":
     Path("/run/twp-rc2-kill-observed").touch()
     os.kill(os.getpid(),signal.SIGKILL)
   self.event=kill
  m.Engine.__init__=with_event
 return m
driver.load_module=hook
sys.argv=[str(p),*sys.argv[1:]]
raise SystemExit(driver.main())
'''
ssh('entry',"umask 077; cat > /root/rc2-test-kill.py",data=crash)
record('migration-interrupted',args.replace('/root/verified-rc2/tools/bridge-migrate.py','/root/rc2-test-kill.py').replace('ACTION','apply'),(137,255))
record('migration-pending-writes',"test -f /run/twp-rc2-kill-observed && test -f /etc/twebproxy/bridge/rc1-agent-migration.json && test -f /var/lib/twebproxy/distribution-update/pending.json")
record('migration-abort-recovery',args.replace('ACTION','abort'))
record('after-migration-abort',verify)
record('real-migration',args.replace('ACTION','apply'))
record('after-migration',verify)
record('real-migration-rollback',args.replace('ACTION','rollback'))
record('after-migration-rollback',verify)
record('real-migration-second',args.replace('ACTION','apply'))
record('after-migration-second',verify)
