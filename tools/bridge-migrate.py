#!/usr/bin/python3 -I
"""Coordinate a verified RC1 WireGuard agent/distribution upgrade on Entry.

Run from the independently authenticated RC2 distribution. The installed
restricted management account is used only for the existing status RPC.
A separate administrative identity authorizes the scoped Exit file replacement.
"""
import argparse
import base64
import importlib.util
import ipaddress
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def ssh_args(node, key, user, known):
    address = str(ipaddress.IPv4Address(node['ip']))
    port = node['port']
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError('invalid stored SSH port')
    raw = base64.b64decode(node['host_key'], validate=True)
    import hashlib
    observed = 'SHA256:'+base64.b64encode(hashlib.sha256(raw).digest()).decode().rstrip('=')
    if len(raw) != 51 or observed != node['fingerprint']:
        raise ValueError('stored SSH host identity differs')
    host = address if port == 22 else f'[{address}]:{port}'
    known.write_text(f'{host} ssh-ed25519 {node["host_key"]}\n')
    return ['/usr/bin/ssh', '-F', '/dev/null', '-T', '-p', str(port), '-i', str(key),
            '-o', 'IdentitiesOnly=yes', '-o', 'IdentityAgent=none', '-o', 'BatchMode=yes',
            '-o', 'StrictHostKeyChecking=yes', '-o', 'UpdateHostKeys=no',
            '-o', 'HostKeyAlgorithms=ssh-ed25519', '-o', 'GlobalKnownHostsFile=/dev/null',
            '-o', 'UserKnownHostsFile='+str(known), '-o', 'ConnectTimeout=8',
            '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=2',
            '-o', 'IPQoS=none', user+'@'+address]


def run_json(args, request):
    for attempt in range(2):
        try:
            p = subprocess.run(args, input=json.dumps(request), capture_output=True, text=True, timeout=32)
        except subprocess.TimeoutExpired:
            if attempt == 0:
                continue
            raise
        if p.returncode == 0:
            try:
                return json.loads(p.stdout)
            except ValueError as error:
                raise ValueError('Exit response was not valid JSON') from error
        # Only known categories. Remote stderr may be supplied by an operator.
        categories = ('Permission denied', 'Host key verification failed',
                      'Connection timed out', 'Connection refused', 'agent version or transport cannot be migrated',
                      'enrolled node identity mismatch', 'management account mismatch')
        reason = next((msg for msg in categories if msg in p.stderr), 'operation failed')
        if reason == 'Connection timed out' and attempt == 0:
            continue
        raise ValueError(f'Exit {reason} (rc={p.returncode})')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['apply', 'abort', 'rollback'])
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--identity', type=Path, required=True, help='Exit administrator key')
    parser.add_argument('--user', default='root', help='Exit root or non-interactive sudo user')
    parser.add_argument('--approve', action='store_true')
    a = parser.parse_args()
    if os.geteuid() != 0:
        raise ValueError('root required')
    if not re.fullmatch(r'[a-z_][a-z0-9_-]*', a.user):
        raise ValueError('invalid Exit administrator user')
    if len(Path('/proc/swaps').read_text().splitlines()) > 1:
        raise ValueError('active swap on Entry conflicts with Bridge credential policy')

    engine = load_module('twp_migration_engine', ROOT/'updater/engine.py')
    try:
        return coordinate(a, engine)
    except engine.Fault as error:
        raise ValueError(f'{error.code}: {engine.message(error.code)}') from error


def coordinate(a, engine):
    migration = load_module('twp_migration_agent', ROOT/'bridge/migrate_agent.py')
    engine.safe_file(a.identity.absolute(), 0o600)
    installer = engine.Engine()
    p = installer.p
    marker = p.node.parent/'rc1-agent-migration.json'
    receipt = p.node.parent/'rc1-agent-migration-receipt.json'

    with installer.locked(), tempfile.TemporaryDirectory(dir=p.state, prefix='.migration-') as tmp:
        tmp = Path(tmp)
        engine.safe_file(a.archive.absolute())
        with a.archive.open('rb') as source:
            raw = source.read(engine.MAX_ARCHIVE+1)
        if len(raw) > engine.MAX_ARCHIVE or engine.sha(raw) != a.sha256:
            raise ValueError('archive digest mismatch')
        # The exact authenticated bytes are held for both verification passes.
        archive = tmp/'artifact.tar.gz'
        archive.write_bytes(raw)
        payload = tmp/'payload'
        payload.mkdir(mode=0o700)
        info, records = engine.extract_distribution(archive, a.sha256, payload)
        if info['label'] != '0.9.0-rc2':
            raise ValueError('only the RC2 distribution is supported')
        for path in ('bridge/migrate_agent.py', 'tools/bridge-migrate.py', 'updater/engine.py'):
            if engine.sha((ROOT/path).read_bytes()) != records[path]['sha256']:
                raise ValueError('migration tool/archive mismatch')
        candidate = (payload/'bridge/agent.py').read_bytes()
        new = records['bridge/agent.py']['sha256']
        engine.safe_file(p.node, 0o600)
        node = engine.strict_json(p.node.read_bytes())
        if (node.get('schema') != 1 or node.get('phase') != 'active' or node.get('cleanup_debt')
                or node.get('transport_undo') or node['entry'].get('transport','wireguard') != 'wireguard'
                or node['exit'].get('transport','wireguard') != 'wireguard'):
            raise ValueError('active WireGuard enrollment without pending changes required')
        owner = node['id']
        if (not re.fullmatch('[a-f0-9]{32}', owner)
                or any(node[role]['id'] != owner or node[role]['role'] != role for role in ('entry', 'exit'))
                or node['management_user'] != 'twb'+owner[:10]
                or node['ip'] != node['exit']['endpoint']):
            raise ValueError('invalid enrolled identities')
        expected = {'owner':owner,'from':migration.RC1,'to':new,'archive':a.sha256}
        pending = p.state/'pending.json'
        if marker.exists() or marker.is_symlink():
            engine.safe_file(marker, 0o600)
            transition = engine.strict_json(marker.read_bytes())
            if (set(transition) != set(expected)|{'old_manager','operation'}
                    or any(transition.get(k) != v for k,v in expected.items())
                    or transition['operation'] not in ('apply','rollback')
                    or not engine.HEX.fullmatch(transition['old_manager'])):
                raise ValueError('pending migration belongs to a different archive')
            if a.action == 'rollback' and transition['operation'] != 'rollback':
                raise ValueError('resume or abort the pending upgrade first')
            if transition['operation'] == 'rollback' and a.action != 'rollback':
                raise ValueError('complete the pending rollback with rollback')
        else:
            _, local_info = installer.current()
            installer.bridge_guard(local_info['text'])
            if pending.exists() or a.action == 'abort':
                raise ValueError('no matching pending migration')
            if a.action == 'rollback':
                engine.safe_file(receipt, 0o600)
                saved = engine.strict_json(receipt.read_bytes())
                if (set(saved) != set(expected)|{'old_manager'}
                        or any(saved.get(k) != v for k,v in expected.items())
                        or not engine.HEX.fullmatch(saved['old_manager'])
                        or local_info['sha256'] != info['sha256'] or node['executor_digest'] != new):
                    raise ValueError('rollback requires the matching migrated Manager and agents')
                old_manager = saved['old_manager']
            elif local_info['label'] == '0.9.0-rc1' and node['executor_digest'] == migration.RC1:
                old_manager = local_info['sha256']
            else:
                raise ValueError('RC1 active enrollment and coherent Manager required')
            transition = dict(expected,old_manager=old_manager,operation=a.action)
        remote = shlex.join(['/usr/bin/python3', '-I', '-c', (payload/'bridge/migrate_agent.py').read_text()])
        if a.user != 'root':
            remote = '/usr/bin/sudo -n '+remote
        admin = ssh_args(node, a.identity, a.user, tmp/'admin-hosts')
        management_key = p.node.parent/'credentials/management-key'
        engine.safe_file(management_key, 0o600)
        managed = ssh_args(node, management_key, node['management_user'], tmp/'managed-hosts')

        def execute(role, action):
            request = {'config':node[role],'action':action,'candidate':base64.b64encode(candidate).decode(),
                       'digest':new,'management_user':node['management_user']}
            return migration.migrate(request) if role == 'entry' else run_json(admin+[remote], request)

        def rpc(digest):
            result = run_json(managed+['bridge'], {'op':'status','config':node['exit'],
                              'generation':node['exit']['generation'],'digest':digest})
            if result.get('ok') is not True or result.get('result',{}).get('id') != owner:
                raise ValueError('restricted Exit status confirmation failed')

        def set_digest(value):
            node['executor_digest'] = value
            engine.atomic(p.node, engine.json_bytes(node))

        def restore_agents():
            execute('exit','restore')
            execute('entry','restore')
            rpc(migration.RC1)
            set_digest(migration.RC1)

        def restore():
            restore_agents()
            installer.recover_locked()

        entry, exit_ = (execute(role,'inspect') for role in ('entry','exit'))
        starting = new if a.action == 'rollback' else migration.RC1
        if not marker.exists() and any(x != {'digest':starting,'recorded_digest':starting} for x in (entry,exit_)):
            raise ValueError('executor baseline mismatch')
        if not a.approve:
            print('Apply coordinated Bridge operation? [yes/NO] / Выполнить операцию Bridge? [да/НЕТ]', flush=True)
            answer=sys.stdin.readline()
            if not answer.endswith('\n') or answer.strip().lower() not in ('y','yes','д','да'):return 1

        def clear_marker():
            marker.unlink()
            engine.sync_dir(marker.parent)

        if a.action == 'rollback':
            # Verify the exact pre-migration image before changing either agent.
            backup = next((x['id'] for x in installer.backups()
                           if x['manager_sha256'] == transition['old_manager']),None)
            if backup is None:
                raise ValueError('verified RC1 Manager backup unavailable')
            _, _, old_data = installer.verify_backup(backup)
            if engine.manager_info(old_data)['label'] != '0.9.0-rc1':
                raise ValueError('unexpected rollback Manager version')
            if not marker.exists():
                rpc(new)
                engine.atomic(marker,engine.json_bytes(transition))
            restore_agents()
            # Resume the same direction after a crash between executable
            # replacements. Keep operator metadata written since migration.
            installer.restore_locked(backup,metadata=None)
            clear_marker()
            print('BRIDGE_MIGRATION_ROLLBACK_SUCCESS')
            return 0

        def committed():
            engine.atomic(receipt,engine.json_bytes(dict(expected,old_manager=transition['old_manager'])))
            clear_marker()
            print('BRIDGE_MIGRATION_SUCCESS')

        if marker.exists() and not pending.exists():
            _, installed = installer.current()
            if installed['sha256'] == info['sha256']:
                if a.action == 'abort':
                    raise ValueError('distribution commit complete; use rollback')
                rpc(new)
                if (node['executor_digest'] != new or
                        any(x != {'digest':new,'recorded_digest':new} for x in (entry,exit_))):
                    raise ValueError('committed Manager does not match enrolled agents')
                committed()
                return 0
        if a.action == 'abort' or marker.exists():
            restore()
            if a.action == 'abort':
                clear_marker()
                print('BRIDGE_MIGRATION_ABORTED prior_agents_verified=true')
                return 0
        else:
            rpc(migration.RC1)
            engine.atomic(marker,engine.json_bytes(transition))
        try:
            execute('exit','apply')
            execute('entry','apply')
            rpc(new)
            set_digest(new)
            installer.install_locked(archive,a.sha256,before_undo=restore_agents)
        except BaseException:
            # Leave the journal when compensation cannot be proved. The
            # authenticated administrator can safely retry either operation.
            restore()
            clear_marker()
            raise
        committed()
        return 0


if __name__ == '__main__':
    os.umask(0o077)
    def interrupted(signum, frame):
        raise KeyboardInterrupt
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):
        signal.signal(sig,interrupted)
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError, subprocess.SubprocessError, KeyboardInterrupt) as error:
        print('BRIDGE_MIGRATION_INCOMPLETE / Миграция не завершена: '+(str(error) if type(error) is ValueError else type(error).__name__),file=sys.stderr)
        raise SystemExit(1)
