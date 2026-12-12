#!/usr/bin/env python3
"""Render product status and navigate production menu code through a real PTY."""
import argparse
import errno
import fcntl
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import termios
import time

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('output', type=Path)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
fixture = r'''
source "$MANAGER_PATH"
disable_colors
ui_language_load
need_systemd(){ :; }
need_root(){ :; }
core_installed(){ return 0; }
clear(){ :; }
load_instance(){ ADMIN_PORT=9911; }
curl(){ return 0; }
cert_status_summary(){ printf 'TLS certificate: mode=caddy | remaining=49d | renewal=Caddy auto\n'; }
bridge_managed(){ [[ "$TRANSPORT" != local ]]; }
tui_configured_transport(){ tui_transport_name "$TRANSPORT"; }
collect_overview(){
  tcore_reset overview global
  tcore_add_check relay.service.active OK critical hostname:proxy.example systemd active active 'Fixture relay' none
}
bridge_launcher(){
  jq -cn --arg k "$TRANSPORT" --arg admin "$ADMIN" '{transport:$k,
   transport_detail:{watchdog_timer:"active"},
   checks:{"bridge.exit.tcp":"OK", "bridge.management.ssh":$admin,
     "bridge.exit.service":(if $admin=="OK" then "OK" else "UNKNOWN" end),
     "bridge.security.boundary":(if $admin=="OK" then "OK" else "UNKNOWN" end),
     "bridge.ssh.tunnel":(if $k=="ssh" then "OK" else null end),
     "bridge.wireguard.handshake":(if $k=="wireguard" then "OK" else null end)}}'
}
bridge_menu_state(){ printf active; }
tui_run(){ collect_overview; tui_render_dashboard; }
collect_overview
tcore_add_check bridge.mtproto.probe UNKNOWN warning profile:proxy.example/default fixture unknown unknown 'Not executed' none
tcore_add_check bridge.web.client UNKNOWN warning profile:proxy.example/default fixture unknown unknown 'Not executed' none
tui_render_status proxy.example
menu
'''


def preview(lang, width, transport, admin):
    env = {**os.environ, 'MANAGER_PATH': str(ROOT/'twebproxy-manager.sh'), 'TWEBPROXY_UI_LANGUAGE': lang,
           'NO_COLOR': '1', 'TERM': 'dumb', 'COLUMNS': str(width), 'TRANSPORT': transport, 'ADMIN': admin}
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 32, width, 0, 0))
    with subprocess.Popen(['bash', '-c', fixture], stdin=slave, stdout=slave, stderr=slave, env=env) as process:
        os.close(slave)
        transcript = bytearray()
        end = time.monotonic()+15
        sequence = ['x', '7', '1', '', '6', 'n', '', '0', '0'] if transport != 'local' else ['x', '0']
        os.write(master, ('\n'.join(sequence)+'\n').encode())
        while time.monotonic()<end:
            if not select.select([master], [], [], .25)[0]:
                continue
            try:
                transcript.extend(os.read(master, 8192))
            except OSError as error:
                if error.errno == errno.EIO:
                    break
                raise
        process.wait(timeout=5)
        assert process.returncode == 0
        os.close(master)
    screen = transcript.decode().replace('\r\n', '\n')
    assert '\x1b' not in screen and 'proxy.example' in screen
    assert 'bridge.mtproto.probe' not in screen
    assert ('[OK]' if lang == 'en' else '[НОРМА]') in screen
    assert ('Инфраструктура' if lang == 'en' else 'Infrastructure') not in screen
    (args.output/f"{lang}-{transport}-{width}.txt").write_text(screen)
    # Redirected PTYs may visually join an input prompt and subsequent output.
    lines = [line for line in screen.splitlines() if not line.startswith('> ')]
    assert max(map(len, lines)) <= width + 4
    if admin=='ERROR':
        assert 'Удалённое управление' in screen and '[ОШИБКА]' in screen
    if transport != 'local':
        assert 'Not checked' in screen if lang=='en' else 'Не проверено' in screen


preview('en', 80, 'ssh', 'OK')
preview('ru', 44, 'ssh', 'ERROR')
preview('en', 60, 'wireguard', 'OK')
preview('ru', 58, 'local', 'OK')
print('Four PTY previews validated')
