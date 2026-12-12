#!/usr/bin/env python3
"""RC2 relay/Caddy and managed SSH units on the isolated two-VPS canary.

The TLS listener is on Entry loopback and accessed through a temporary admin
SSH connection. It is not a public RC2 deployment or an application test.
"""
import argparse
import json
from pathlib import Path
import secrets
import shlex
import subprocess
import sys
import tempfile
import time

from managed_components import ENTRY, EXIT, HOSTS, LOCAL, Experiment, REPO

ROOT = '/usr/local/libexec/twp-dec03-carriers'
HOST = 'dec03-carriers.invalid'
TLS, RELAY, ADMIN, LOCAL_TLS = 24461, 24462, 24463, 24464
UNITS = ('twp-dec03-carrier-caddy', 'twp-dec03-carrier-relay')
REMOTE = r'''
import json, os, platform, shutil, subprocess, sys
from pathlib import Path
p=json.load(sys.stdin)
assert os.geteuid()==0 and platform.node()==p['host']
os.umask(0o077)
r=Path(p['root']); domain=p['domain']; tls,relay,admin=p['ports']; caddy,server=p['units']

def run(*args,check=True):
    result=subprocess.run(args,capture_output=True,text=True,timeout=35)
    if check and result.returncode:
        raise RuntimeError(f'{Path(args[0]).name} rc={result.returncode}: {result.stderr[-500:]}')
    return result

def file(name,value):
    (r/name).write_text(value)

def owner():
    assert not r.is_symlink() and (r/'owner').read_text()==domain

if p['action']=='prepare':
    assert not r.exists() and not r.is_symlink()
    for port in (tls,relay,admin):
        assert not run('ss','-H','-ltn','sport = :'+str(port)).stdout
    r.mkdir(mode=0o755); r.chmod(0o755); file('owner',domain)
    (r/'site').mkdir(mode=0o755); (r/'site').chmod(0o755); file('site/index.html','RC2 isolated carrier validation')
    (r/'site/index.html').chmod(0o644)
    (r/'token.key').write_bytes(os.urandom(32))
    run('openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:P-256','-nodes','-days','1',
        '-subj','/CN='+domain,'-addext','subjectAltName=DNS:'+domain,
        '-keyout',str(r/'tls.key'),'-out',str(r/'tls.crt'))
    conf={'public_hostname':domain,'listen':f'127.0.0.1:{relay}','admin_listen':f'127.0.0.1:{admin}',
          'public_dir':str(r/'site'),'profiles_file':f'/run/credentials/{server}.service/profiles.json'}
    file('config.json',json.dumps(conf))
    script = r/'start-relay'
    script.write_text('#!/bin/bash\nset -e\numask 077\n'+
        f'install -m 600 "$CREDENTIALS_DIRECTORY/token.key" /run/{server}/token.key\n'+
        f'install -m 600 "$CREDENTIALS_DIRECTORY/config.json" /run/{server}/config.json\n'+
        f'exec {r}/relay -config /run/{server}/config.json\n')
    script.chmod(0o755)
    file('Caddyfile',f"""{{
    admin off
    auto_https disable_redirects
}}
https://{domain}:{tls} {{
    bind 127.0.0.1
    tls {r}/tls.crt {r}/tls.key
    reverse_proxy 127.0.0.1:{relay} {{
        flush_interval -1
    }}
}}
""")
    run('systemd-run','--quiet','--collect','--unit='+caddy,'--property=RuntimeMaxSec=900',
        '--setenv=XDG_CONFIG_HOME='+str(r), '--setenv=XDG_DATA_HOME='+str(r),
        '/usr/bin/caddy','run','--config',str(r/'Caddyfile'),'--adapter','caddyfile')
    print((r/'tls.crt').read_text())
elif p['action']=='mode':
    owner()
    file('profiles.json',json.dumps({'profiles':[{'name':'default','secret':p['secret'],
        'backend':f'127.0.0.1:{p["backend"]}','carrier_mode':p['mode']}]}))
    run('systemctl','stop',server,check=False)
    run('systemd-run','--quiet','--collect',
        '--unit='+server,'--property=RuntimeMaxSec=900',
        '--property=DynamicUser=yes','--property=IPAddressDeny=any','--property=IPAddressAllow=localhost',
        *('--property=LoadCredential='+name+':'+str(r/name) for name in ('config.json','profiles.json','token.key')),
        '--property=RuntimeDirectory='+server, str(r/'start-relay'))
    run('systemctl','is-active','--quiet',server)
elif p['action']=='cleanup' and r.exists():
    owner()
    for unit in (caddy,server):
        run('systemctl','stop',unit,check=False)
        assert run('systemctl','is-active','--quiet',unit,check=False).returncode
        run('systemctl','reset-failed',unit,check=False)
    shutil.rmtree(r)
'''


def main():
    parser = argparse.ArgumentParser()
    for name in ('identity', 'known-hosts', 'relay'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    lab = Experiment(args.identity, args.known_hosts)
    lab.agent = (REPO/'bridge/agent.py').read_bytes()
    lab.controller = (REPO/'bridge/controller.py').read_bytes()
    en, ex = (lab.config(address,lab.hostkey.split()[2]) for address in (ENTRY, EXIT))
    secret = secrets.token_hex(16)

    def remote(action, **extra):
        payload = dict(action=action, host=HOSTS[ENTRY], root=ROOT, domain=HOST,
                       ports=[TLS,RELAY,ADMIN], units=UNITS, backend=LOCAL, **extra)
        result = lab.ssh(ENTRY,'python3 -c '+shlex.quote(REMOTE),input=json.dumps(payload),timeout=70)
        if result.returncode:
            raise RuntimeError(f'{action} failed rc={result.returncode}: {result.stderr[-900:]}')
        return result.stdout

    tunnel = None
    failed = False
    try:
        ex['ssh_data_keys'] = [lab.invoke(ENTRY,'setup',en)['public']]
        state = {'entry':en,'exit':ex,'ip':EXIT,'host_key':ex['ssh_host_key']}
        lab.invoke(EXIT,'setup',ex,secret=secret)
        result = lab.invoke(ENTRY,'entry-forward',en,state=state,secret=secret)
        assert result['backend_channel'] and result['owned_loopback']
        crt = remote('prepare')
        subprocess.run(['scp',*lab.opts,str(args.relay),'root@'+ENTRY+':'+ROOT+'/relay'],check=True,timeout=70)
        verify = lab.ssh(ENTRY,'chmod 755 '+ROOT+'/relay && sha256sum '+ROOT+'/relay',timeout=12)
        print('relay',verify.stdout.strip(),flush=True)
        tunnel = subprocess.Popen(['ssh',*lab.opts,'-N','-o','ExitOnForwardFailure=yes',
                                   '-L',f'127.0.0.1:{LOCAL_TLS}:127.0.0.1:{TLS}','root@'+ENTRY],
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        time.sleep(2)
        assert tunnel.poll() is None
        with tempfile.TemporaryDirectory(prefix='twp-dec03-carrier-') as name:
            ca = Path(name)/'ca.crt'; ca.write_text(crt)
            key = Path(name)/'secret'; key.touch(mode=0o600); key.write_text(secret)
            for mode in ('https','https-lanes','websocket','websocket-lanes'):
                remote('mode',secret=secret,mode=mode)
                result = subprocess.run([sys.executable,str(REPO/'tests/final-rc/live_transport_probe.py'),
                    '--hostname',HOST,'--mode',mode,'--secret-file',str(key),'--connect-host','127.0.0.1',
                    '--port',str(LOCAL_TLS),'--ca-file',str(ca)],capture_output=True,text=True,timeout=68)
                evidence = json.loads(result.stdout)
                print(json.dumps(evidence),flush=True)
                failed |= result.returncode != 0
    finally:
        if tunnel is not None:
            tunnel.terminate(); tunnel.wait(timeout=12)
        for cleanup in (lambda:remote('cleanup'), lambda:lab.invoke(ENTRY,'cleanup',en),
                        lambda:lab.invoke(EXIT,'cleanup',ex)):
            try: print('cleanup',cleanup(),flush=True)
            except Exception as exc:
                print('cleanup error',str(exc),flush=True)
                failed = True
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
