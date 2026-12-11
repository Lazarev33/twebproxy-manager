#!/usr/bin/python3 -I
"""Per-instance token credentials and one bounded relay upgrade/undo operation.

CLI paths are fixed. Paths/runner injection below is only a Python test API.
No backend, profile, frontend, routing, firewall or website is an update target.
"""
import argparse
import base64
from contextlib import contextmanager, ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import signal
import stat
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
SIGNED_PIN = 'c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8'
MARKER = '# TWebProxy relay token credential v1\n'


class Fault(Exception):
    pass


def digest(path):
    with Path(path).open('rb') as f:
        value = hashlib.sha256()
        for b in iter(lambda: f.read(1024 * 1024), b''):
            value.update(b)
    return value.hexdigest()


def safe(path, mode=None):
    path = Path(path)
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise Fault('symlink refused')
    s = path.stat()
    if not stat.S_ISREG(s.st_mode) or s.st_uid or s.st_gid or s.st_nlink != 1 or s.st_mode & 0o022:
        raise Fault('unsafe file ownership or mode')
    if mode is not None and stat.S_IMODE(s.st_mode) != mode:
        raise Fault('unexpected file mode')


def sync(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def directory(path, mode=0o700):
    path = Path(path)
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise Fault('symlink directory refused')
    path.mkdir(parents=True, exist_ok=True, mode=mode)
    s = path.stat()
    if s.st_uid or s.st_gid or s.st_mode & 0o022:
        raise Fault('unsafe directory')


def atomic(path, raw, mode=0o600):
    path = Path(path)
    if path.exists() or path.is_symlink():
        safe(path)
    fd, temp = tempfile.mkstemp(prefix='.relay-', dir=path.parent)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, 'wb') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
        sync(path.parent)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


class Runtime:
    def __init__(self, root=Path('/'), runner=None):
        self.root = Path(root)
        self.base = self.at('/etc/twebproxy')
        self.instances = self.base / 'instances'
        self.bin = self.at('/usr/local/bin/tproxy-server')
        self.state = self.at('/opt/twebproxy-manager/relay/runtime')
        self.pending = self.state / 'pending.json'
        self.last = self.state / 'last.json'
        self.metadata = self.base / 'global.env'
        self.runner = runner or self.run

    def at(self, path):
        return self.root / path.lstrip('/')

    @staticmethod
    def run(args):
        return subprocess.run(args, capture_output=True, timeout=70)

    def call(self, *args):
        r = self.runner(list(args))
        if r.returncode:
            raise Fault('command failed: ' + str(args[0]))
        return r.stdout

    @staticmethod
    def host(host):
        if not re.fullmatch(r'(?=.{1,253}$)[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?', host) or '..' in host:
            raise Fault('invalid hostname')
        return host

    def hosts(self):
        if not self.instances.exists():
            return []
        return [self.host(p.name) for p in sorted(self.instances.iterdir()) if (p / 'instance.env').is_file()]

    def unit(self, host):
        return 'twebproxy@' + self.host(host) + '.service'

    def config(self, host):
        return self.instances / self.host(host) / 'config.json'

    def key(self, host):
        return self.config(host).parent / 'token.key'

    def dropin(self, host):
        return self.at('/etc/systemd/system') / (self.unit(host) + '.d') / '50-twebproxy-token-key.conf'

    def dropin_bytes(self, host, drain):
        # systemd may present read-only credentials with mode 0444 inside its
        # service-only directory. Upstream strictly checks token.key's mode.
        # Materialize the input files under the relay user's private /run
        # directory; preserve absolute site paths and the default key resolution.
        host = self.host(host)
        stage = (
            'umask 077; '
            '/usr/bin/install -m 0600 -- "${CREDENTIALS_DIRECTORY}/config.json" '
            '"${RUNTIME_DIRECTORY}/config.json" || exit 1; '
            '/usr/bin/install -m 0600 -- "${CREDENTIALS_DIRECTORY}/token.key" '
            '"${RUNTIME_DIRECTORY}/token.key" || exit 1; '
            'exec /usr/local/bin/tproxy-server -config "${RUNTIME_DIRECTORY}/config.json" '
            '-profiles-file "${CREDENTIALS_DIRECTORY}/profiles.json"'
        )
        return (MARKER + '[Service]\nRuntimeDirectory=twebproxy-token-' + host
                + '\nRuntimeDirectoryMode=0700\n'
                + 'LoadCredential=token.key:/etc/twebproxy/instances/' + host
                + '/token.key\nExecStart=\nExecStart=/bin/sh -ec ' + shlex.quote(stage)
                + '\n' + ('Environment=TPROXY_LEGACY_TOKEN_DRAIN=1\n' if drain else '')).encode()

    def existing_drain(self, host):
        p = self.dropin(host)
        if not p.exists() and not p.is_symlink():
            return None
        safe(p, 0o644)
        raw = p.read_bytes()
        if raw not in (self.dropin_bytes(host, False), self.dropin_bytes(host, True)):
            raise Fault('token credential drop-in conflict; preserve operator configuration')
        return raw == self.dropin_bytes(host, True)

    def write_dropin(self, host, drain):
        self.existing_drain(host)
        p = self.dropin(host)
        directory(p.parent, 0o755)
        atomic(p, self.dropin_bytes(host, drain), 0o644)

    def ensure_key(self, host):
        p = self.key(host)
        directory(p.parent)
        if not p.exists() and not p.is_symlink():
            fd, temp = tempfile.mkstemp(prefix='.token-', dir=p.parent)
            try:
                os.fchmod(fd, 0o600)
                with os.fdopen(fd, 'wb') as f:
                    f.write(os.urandom(32))
                    f.flush()
                    os.fsync(f.fileno())
                try:
                    os.link(temp, p, follow_symlinks=False)
                except FileExistsError:
                    pass
            finally:
                os.unlink(temp)
            sync(p.parent)
        safe(p, 0o600)
        if p.stat().st_size != 32:
            raise Fault('token.key must contain exactly32 private random bytes; existing key was preserved')
        return p

    def signed_binary(self):
        p = self.state / 'installed.json'
        if p.exists():
            safe(p, 0o600)
            return json.loads(p.read_bytes()).get('binary_sha256') == digest(self.bin)
        if self.metadata.exists():
            # RC2 fresh core writes its authenticated source pin before Add.
            return re.search(rb'^TPROXY_UPSTREAM_COMMIT=' + SIGNED_PIN.encode() + rb'$', self.metadata.read_bytes(), re.M) is not None
        return False

    def prepare(self, host):
        existing_config = self.config(host).exists()
        old_key = self.key(host).exists()
        drain = self.existing_drain(host)
        self.ensure_key(host)
        if drain is None:
            self.write_dropin(host, (existing_config and not old_key) or not self.signed_binary())

    def remove(self, host):
        # Called by the Manager while holding instance -> relay locks, after
        # proving relay/backends stopped. Never remove an operator drop-in.
        self.existing_drain(host)
        p = self.dropin(host)
        if p.exists():
            p.unlink()
            sync(p.parent)
            try:
                p.parent.rmdir()
            except OSError:
                pass

    @contextmanager
    def locks(self, hosts):
        directory(self.base / '.locks')
        with ExitStack() as stack:
            for name in ['instance-' + self.host(h) for h in sorted(hosts)] + ['relay']:
                path = self.base / '.locks' / (name + '.lock')
                if path.exists() or path.is_symlink():
                    safe(path, 0o600)
                fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
                stack.callback(os.close, fd)
                end = time.monotonic() + 20
                while True:
                    try:
                        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        break
                    except BlockingIOError:
                        if time.monotonic() >= end:
                            raise Fault('relay or profile operation busy')
                        time.sleep(.1)
            yield

    def active(self, host):
        value = self.call('systemctl', 'show', self.unit(host), '-p', 'ActiveState', '--value').decode().strip()
        if value not in ('active', 'inactive', 'failed'):
            raise Fault('relay state is transitional; retry')
        return value == 'active'

    def ready(self, host):
        cfg = json.loads(self.config(host).read_bytes())
        address = cfg['admin_listen']
        if not re.fullmatch(r'127\.0\.0\.1:[1-9][0-9]{0,4}', address):
            raise Fault('unsafe admin endpoint')
        for _ in range(20):
            if self.runner(['curl', '-fsS', '--max-time', '2', 'http://' + address + '/readyz']).returncode == 0:
                return
            time.sleep(.2)
        raise Fault('relay did not become ready: ' + host)

    def snapshot(self, hosts, active):
        directory(self.state)
        ident = 'update-' + secrets.token_hex(12)
        directory(self.state / ident)
        previous = self.state / ident / 'previous'
        safe(self.bin)
        atomic(previous, self.bin.read_bytes(), 0o755)
        files = {}
        for h in hosts:
            self.existing_drain(h)
            p = self.dropin(h)
            files[h] = base64.b64encode(p.read_bytes()).decode() if p.exists() else None
        if self.metadata.exists():
            safe(self.metadata, 0o600)
        installed = self.state / 'installed.json'
        if installed.exists():
            safe(installed, 0o600)
        record = {'format': 1, 'id': ident, 'hosts': hosts, 'active': active, 'dropins': files,
                  'installed': base64.b64encode(installed.read_bytes()).decode() if installed.exists() else None,
                  'binary_sha256': digest(previous), 'metadata': base64.b64encode(self.metadata.read_bytes()).decode() if self.metadata.exists() else None}
        atomic(self.pending, encoded(record))
        return record

    def read_record(self, path):
        safe(path, 0o600)
        r = json.loads(path.read_bytes())
        if set(r) != {'format', 'id', 'hosts', 'active', 'dropins', 'binary_sha256', 'metadata', 'installed'} or r['format'] != 1 or not re.fullmatch(r'update-[0-9a-f]{24}', r['id']):
            raise Fault('invalid bounded relay undo record')
        if r['hosts'] != sorted(set(r['hosts'])) or set(r['active']) - set(r['hosts']) or set(r['dropins']) != set(r['hosts']):
            raise Fault('invalid relay undo scope')
        for h in r['hosts']:
            self.host(h)
        previous = self.state / r['id'] / 'previous'
        safe(previous, 0o755)
        if digest(previous) != r['binary_sha256']:
            raise Fault('previous relay checksum mismatch')
        for h, data in r['dropins'].items():
            if data is not None and base64.b64decode(data, validate=True) not in (self.dropin_bytes(h, False), self.dropin_bytes(h, True)):
                raise Fault('unexpected undo drop-in')
        return r

    def restore(self, record, manual=False):
        previous = self.state / record['id'] / 'previous'
        atomic(self.bin, previous.read_bytes(), 0o755)
        for h, data in record['dropins'].items():
            p = self.dropin(h)
            self.existing_drain(h)
            if data is None:
                if p.exists():
                    p.unlink()
                    sync(p.parent)
            else:
                atomic(p, base64.b64decode(data), 0o644)
        if record['metadata'] is not None:
            old = base64.b64decode(record['metadata'])
            if manual and self.metadata.exists():
                pin = re.search(rb'(?m)^TPROXY_UPSTREAM_COMMIT=([^\n]*)$', old)
                if pin:
                    old = re.sub(rb'(?m)^TPROXY_UPSTREAM_COMMIT=[^\n]*$', b'TPROXY_UPSTREAM_COMMIT=' + pin[1], self.metadata.read_bytes())
            atomic(self.metadata, old)
        installed = self.state / 'installed.json'
        if record['installed'] is None:
            if installed.exists():
                safe(installed, 0o600)
                installed.unlink()
        else:
            atomic(installed, base64.b64decode(record['installed']))
        self.call('systemctl', 'daemon-reload')
        for h in record['active']:
            self.call('systemctl', 'restart', self.unit(h))
            self.ready(h)
        # A newly provisioned MAC key is intentionally retained across rollback:
        # never lose provenance for signed tokens that may already have escaped.

    def recover(self, manual=False):
        path = self.last if manual else self.pending
        if not path.exists():
            return {'result': 'NO_PENDING_RELAY_UPDATE'}
        r = self.read_record(path)
        if manual and self.hosts() != r['hosts']:
            raise Fault('instance set changed since upgrade; explicit migration required')
        with self.locks(r['hosts']):
            # A concurrent worker may have committed while recovery waited.
            if not path.exists():
                return {'result': 'NO_PENDING_RELAY_UPDATE'}
            current = self.read_record(path)
            if current['id'] != r['id'] or self.hosts() != r['hosts']:
                raise Fault('relay undo scope changed while waiting; retry')
            r = current
            if manual:
                r['active'] = [h for h in r['hosts'] if self.active(h)]
            self.restore(r, manual)
            if self.pending.exists():
                self.pending.unlink()
                sync(self.state)
        return {'result': 'RELAY_ROLLBACK_SUCCESS', 'key_material_retained': True}

    def apply(self, candidate, commit):
        if not re.fullmatch(r'[0-9a-f]{40}', commit):
            raise Fault('invalid upstream commit')
        safe(candidate)
        if self.pending.exists():
            raise Fault('pending relay operation requires recovery')
        hosts = self.hosts()
        with self.locks(hosts):
            if self.pending.exists() or self.hosts() != hosts:
                raise Fault('relay or instance state changed while waiting; retry')
            signed = self.signed_binary()
            active = [h for h in hosts if self.active(h)]
            for h in hosts:
                safe(self.config(h), 0o600)
                cfg = json.loads(self.config(h).read_bytes())
                if cfg.get('public_dir') and not Path(cfg['public_dir']).is_absolute():
                    raise Fault('relative public_dir requires an explicit migration; configuration preserved')
                profiles = cfg.get('profiles_file', 'profiles.json')
                if profiles not in ('profiles.json', '/run/credentials/' + self.unit(h) + '/profiles.json'):
                    raise Fault('custom profiles_file requires an explicit migration; configuration preserved')
                if cfg.get('token_key_file', 'token.key') != 'token.key':
                    raise Fault('custom token_key_file requires an explicit migration; configuration preserved')
                self.ensure_key(h)
                self.call(str(candidate), '-config', str(self.config(h)), '-profiles-file', str(self.config(h).parent / 'profiles.json'), '-check')
            record = self.snapshot(hosts, active)
            try:
                for h in hosts:
                    old_drain = self.existing_drain(h)
                    self.write_dropin(h, not signed or old_drain is True)
                self.call('systemctl', 'daemon-reload')
                atomic(self.bin, Path(candidate).read_bytes(), 0o755)
                for h in active:
                    self.call('systemctl', 'restart', self.unit(h))
                    self.ready(h)
                for h in active:
                    if not self.active(h):
                        raise Fault('relay stopped after update')
                    self.ready(h)
                if self.metadata.exists():
                    raw = self.metadata.read_bytes()
                    new = re.sub(rb'(?m)^TPROXY_UPSTREAM_COMMIT=[^\n]*$', b'TPROXY_UPSTREAM_COMMIT=' + commit.encode(), raw)
                    if not re.search(rb'(?m)^TPROXY_UPSTREAM_COMMIT=', new):
                        new += b'\nTPROXY_UPSTREAM_COMMIT=' + commit.encode() + b'\n'
                    atomic(self.metadata, new)
                atomic(self.state / 'installed.json', encoded({'binary_sha256': digest(self.bin), 'commit': commit}))
                atomic(self.last, encoded(record))
                self.pending.unlink()
                sync(self.state)
            except BaseException as original:
                try:
                    self.restore(record)
                except BaseException as recovery:
                    raise Fault('rollback incomplete; pending undo retained') from recovery
                self.pending.unlink()
                sync(self.state)
                detail = str(original) if isinstance(original, Fault) else type(original).__name__
                raise Fault('update failed; previous relay restored and ready (' + detail + ')') from original
        return {'result': 'RELAY_UPDATE_SUCCESS', 'upstream_commit': commit, 'active_relays_verified': len(active), 'legacy_drain_retained': not signed}

    def finish(self, host):
        with self.locks([host]):
            if self.existing_drain(host) is not True:
                return {'result': 'NO_LEGACY_DRAIN', 'hostname': host}
            self.ensure_key(host)
            active = self.active(host)
            self.write_dropin(host, False)
            try:
                self.call('systemctl', 'daemon-reload')
                if active:
                    self.call('systemctl', 'restart', self.unit(host))
                    self.ready(host)
            except BaseException:
                self.write_dropin(host, True)
                self.call('systemctl', 'daemon-reload')
                if active:
                    self.call('systemctl', 'restart', self.unit(host))
                    self.ready(host)
                raise
        return {'result': 'LEGACY_DRAIN_FINISHED', 'hostname': host}

    def status(self, host):
        p = self.key(host)
        valid = False
        try:
            safe(p, 0o600)
            valid = p.stat().st_size == 32
        except (OSError, Fault):
            pass
        return {'schema': 'twebproxy.relay-token.v1', 'hostname': self.host(host), 'token_key_valid': valid,
                'token_key_present': p.exists(), 'legacy_token_drain': self.existing_drain(host),
                'pending_relay_update': self.pending.exists(), 'rollback_available': self.last.exists(),
                'client_application_result': 'NOT_EXECUTED', 'Android_WebView_features': 'REQUIRES_DEVICE_EVIDENCE'}


def main():
    if os.geteuid() != 0:
        raise Fault('root required')
    os.umask(0o077)
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['prepare', 'remove', 'status', 'finish', 'update', 'apply', 'recover', 'rollback'])
    p.add_argument('target', nargs='?')
    p.add_argument('commit', nargs='?')
    a = p.parse_args()
    if a.action in ('remove', 'status', 'finish', 'update', 'apply') and not a.target:
        p.error('target is required')
    runtime = Runtime()
    if a.action == 'prepare':
        for h in ([runtime.host(a.target)] if a.target else runtime.hosts()):
            runtime.prepare(h)
        return
    if a.action == 'remove':
        runtime.remove(runtime.host(a.target))
        return
    if a.action == 'update':
        helper = str(Path(__file__).resolve())
        # PID1 owns both the operation and crash compensation. Losing an SSH/TUI
        # client never kills the update; killing the worker runs ExecStopPost.
        args = ['systemd-run', '--quiet', '--wait', '--pipe', '--collect', '--unit=twebproxy-relay-transaction',
                '--property=Type=oneshot', '--property=TimeoutStartSec=240', '--property=TimeoutStopSec=90',
                '--property=ExecStopPost=/usr/bin/python3 -I ' + shlex.quote(helper) + ' recover',
                '/usr/bin/python3', '-I', helper, 'apply', str(Path(a.target).resolve()), a.commit or '']
        raise SystemExit(subprocess.run(args).returncode)
    def interrupted(_signum, _frame):
        raise Fault('relay operation interrupted')
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, interrupted)
    if a.action == 'apply':
        result = runtime.apply(Path(a.target), a.commit or '')
    elif a.action in ('recover', 'rollback'):
        result = runtime.recover(a.action == 'rollback')
    elif a.action == 'finish':
        result = runtime.finish(runtime.host(a.target))
    else:
        result = runtime.status(runtime.host(a.target))
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (Fault, OSError, ValueError, subprocess.SubprocessError) as e:
        # Error categories/paths only; never raw subprocess stderr or key bytes.
        ru = os.environ.get('TWEBPROXY_UI_LANGUAGE', 'ru') == 'ru'
        print(('Ошибка миграции relay: ' if ru else 'Relay migration failed: ') + str(e), file=sys.stderr)
        raise SystemExit(1)
