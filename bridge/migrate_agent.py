"""Privileged, fixed-path RC1 agent migration. Never called by managed RPC."""
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

RC1 = '9fb73414a807727fcbf82b7c732c6bddfcedf3e5841ea389dd0ac937cd4417b0'
IDENTITY = ('schema', 'id', 'role', 'generation', 'endpoint', 'peer_endpoint',
            'own_ip', 'peer_ip', 'wg_port', 'client_port', 'stats_port',
            'local_port', 'backend_id', 'public_key', 'peer_key')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def trusted(path, mode):
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('symlink in owned path')
    for parent in path.parents:
        st = parent.stat()
        if st.st_uid or st.st_gid or st.st_mode & 0o022:
            raise ValueError('unsafe owned path')
    st = path.stat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid or st.st_gid or
            st.st_nlink != 1 or stat.S_IMODE(st.st_mode) != mode or st.st_size > 262144):
        raise ValueError('invalid owned file')
    return path.read_bytes()


def sync(path):
    fd = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(path, raw, mode):
    fd, name = tempfile.mkstemp(prefix='.agent-migration-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        sync(path.parent)
    finally:
        Path(name).unlink(missing_ok=True)


def migrate(req, root=Path('/')):
    if os.geteuid() != 0:
        raise ValueError('root required')
    if set(req) != {'config', 'action', 'candidate', 'digest', 'management_user'}:
        raise ValueError('invalid migration request')
    c = req['config']
    owner = c['id']
    role = c['role']
    action = req['action']
    new = req['digest']
    if (not re.fullmatch('[a-f0-9]{32}', owner) or role not in ('entry', 'exit')
            or action not in ('inspect', 'apply', 'restore') or not re.fullmatch('[a-f0-9]{64}', new)
            or new == RC1):
        raise ValueError('invalid migration identity')
    candidate = base64.b64decode(req['candidate'], validate=True)
    if len(candidate) > 131072 or digest(candidate) != new:
        raise ValueError('candidate digest mismatch')
    compile(candidate, 'agent.py', 'exec')
    record = root/'var/lib/twebproxy-bridge'/owner/'config.json'
    target = root/'usr/local/libexec/twebproxy-bridge'/owner/'agent.py'
    # Same lock order as removal and the long running apply/refresh workers.
    locks = root/'run/twebproxy-bridge'
    locks.mkdir(mode=0o700, exist_ok=True)
    directory = locks.lstat()
    if not stat.S_ISDIR(directory.st_mode) or directory.st_uid or directory.st_gid or directory.st_mode & 0o077:
        raise ValueError('unsafe lock directory')
    with __import__('contextlib').ExitStack() as stack:
        for name in ('agent.lock', 'apply.lock'):
            fd = os.open(locks/name, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
            stack.callback(os.close, fd)
            trusted(locks/name, 0o600)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        current_config = json.loads(trusted(record, 0o600))
        current = trusted(target, 0o755)
        current_sha = digest(current)
        if any(c[k] != current_config[k] for k in IDENTITY):
            raise ValueError('enrolled node identity mismatch')
        if role == 'exit' and current_config.get('management_user') != req['management_user']:
            raise ValueError('management account mismatch')
        if (current_config.get('transport', 'wireguard') != 'wireguard' or
                current_config.get('executor_sha256') not in (RC1, new) or
                current_sha not in (RC1, new) or (record.parent/'transport-pending').exists()):
            raise ValueError('agent version or transport cannot be migrated')
        if root == Path('/') and current_config.get('operation'):
            unit = 'twb-'+owner[:12]+'-apply-'+current_config['operation'][:8]+'.service'
            r = subprocess.run(['systemctl', 'is-active', unit],capture_output=True,timeout=5)
            if r.returncode not in (3, 4):
                raise ValueError('Bridge operation state is active or unknown')
        backup = record.parent/'rc1-agent.previous'
        if backup.exists() or backup.is_symlink():
            old = trusted(backup, 0o600)
            if digest(old) != RC1:
                raise ValueError('RC1 agent backup differs')
        elif current_sha == RC1:
            old = current
        else:
            raise ValueError('missing RC1 agent backup')
        if action == 'apply' and not backup.exists():
            replace(backup, old, 0o600)
        if action != 'inspect':
            want = new if action == 'apply' else RC1
            if current_sha != want:
                replace(target, candidate if action == 'apply' else old, 0o755)
            if current_config['executor_sha256'] != want:
                current_config['executor_sha256'] = want
                replace(record, json.dumps(current_config).encode(), 0o600)
            current_sha = digest(trusted(target, 0o755))
            current_config = json.loads(trusted(record, 0o600))
            if current_sha != want or current_config['executor_sha256'] != want:
                raise ValueError('migration postcondition failed')
        return {'digest': current_sha, 'recorded_digest': current_config['executor_sha256']}


if __name__ == '__main__':
    os.umask(0o077)
    try:
        raw = sys.stdin.buffer.read(240001)
        if len(raw) > 240000:
            raise ValueError('request limit exceeded')
        print(json.dumps(migrate(json.loads(raw))))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(str(error) if type(error) is ValueError else type(error).__name__, file=sys.stderr)
        sys.exit(1)
