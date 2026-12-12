#!/usr/bin/env python3
"""Exercise the installed Manager on a marked KVM with an actual terminal."""
import argparse
import errno
import fcntl
import os
from pathlib import Path
import pty
import re
import select
import struct
import subprocess
import sys
import termios
import time

parser = argparse.ArgumentParser()
parser.add_argument('evidence', type=Path)
parser.add_argument('--host', required=True)
parser.add_argument('--identity', type=Path, required=True)
parser.add_argument('--known-hosts', type=Path, required=True)
parser.add_argument('--expected-hostname', required=True)
parser.add_argument('--locale', choices=('en','ru','both'), default='both')
args = parser.parse_args()
args.evidence.mkdir(exist_ok=True, parents=True)
options=['-F','/dev/null','-i',str(args.identity),'-o','IdentitiesOnly=yes','-o','IdentityAgent=none',
         '-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(args.known_hosts),'-o','BatchMode=yes']
check=subprocess.run(['ssh',*options,'root@'+args.host,'hostname'],capture_output=True,text=True,check=True,timeout=12)
assert check.stdout.strip()==args.expected_hostname


def session(label, journey, width=78, locale='en'):
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 32, width, 0, 0))
    ssh_command = ['ssh', *options, '-tt', 'root@'+args.host]
    manager = (f'COLUMNS={width} TERM=dumb NO_COLOR=1 TWEBPROXY_NO_LOG=1 '
               f'TWEBPROXY_UI_LANGUAGE={locale} /usr/local/sbin/twebproxy')
    process = subprocess.Popen([*ssh_command, manager], stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    screen = bytearray()

    def drain():
        if select.select([master], [], [], .2)[0]:
            try:
                screen.extend(os.read(master, 8192))
            except OSError as error:
                if error.errno != errno.EIO:
                    raise

    cursor = 0
    try:
        for prompt, answer in journey:
            needle = prompt.encode()
            deadline = time.monotonic() + 60
            while (position := screen.find(needle, cursor)) == -1:
                if process.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError(label + ' missing ' + prompt)
                drain()
            cursor = position + len(needle)
            if answer is not None:
                os.write(master, (answer + '\n').encode())
        deadline = time.monotonic() + 30
        while process.poll() is None and time.monotonic() < deadline:
            drain()
        assert process.returncode == 0
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        os.close(master)
        raw = screen.decode(errors='replace').replace('\r', '')
        assert not re.search(r'(?:tg://webproxy|secret=[0-9a-f]{24,}|BEGIN .*PRIVATE KEY)', raw, re.I)
        raw = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', raw)
        raw = raw.replace('Connection to 127.0.0.1 closed.\n', '')
        (args.evidence / (label + '.txt')).write_text(raw)


if args.locale in ('en', 'both'):
    session('rc4-en', [
        ('Main menu', 'x'), ('Enter a number.', '1'), ('Reveal the private connection link', 'n'), ('Main menu', '3'),
        ('Publish files from a folder', '5'), ('Press Enter', ''),
        ('Restore previous website', '6'), ('Detailed certificate status', '0'),
        ('Restore previous website', '0'), ('Main menu', '4'),
        ('Advanced actions', '1'), ('Profiles', '0'), ('Advanced actions', '0'), ('Main menu', '6'),
        ('Update & Rollback', '0'), ('Main menu', '8'), ('Change language', '0'),
        ('Main menu', '5'), ('Diagnostics & Logs', '0'), ('Main menu', '7'),
        ('Check connection without restarting it', '2'), ('Rotate', '0'),
        ('Check connection without restarting it', '0'), ('Main menu', '0')])
if args.locale in ('ru', 'both'):
    session('rc4-ru', [
        ('Главное меню', '2'), ('Трафик в реальном', '2'),
        ('Интервал измерения', ''),
        ('Измерить трафик', '0'), ('Главное меню', '0')], width=46, locale='ru')
print('INSTALLED_PTY_PASS', flush=True)
