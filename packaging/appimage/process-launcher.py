#!/usr/bin/python3
"""Supervise bundled AppImage processes with private IPC."""
import fcntl
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

from config_paths import CONFIG_DIR
from native_input import InputHelper, private_directory

APP_ROOT = Path(os.environ['APPDIR']) / 'usr'
BASE = APP_ROOT / 'share/juhradial'
if '--doctor' in sys.argv:
    from diagnostics import report
    print(json.dumps(report(APP_ROOT.parent), indent=2))
    sys.exit(0)
runtime = Path(os.environ['XDG_RUNTIME_DIR']) / 'juhradial-appimage'
# Keep explicit daemon --config and every child on the same validated base.
os.environ['XDG_CONFIG_HOME'] = str(CONFIG_DIR.parent)
private_directory(runtime)
# KWin needs a host-visible script path; the app runtime is already shared.
os.environ['TMPDIR'] = str(runtime)
settings = [sys.executable, str(BASE / 'settings-qt/main.py')]
if len(sys.argv) > 1 and sys.argv[1] == '--python':
    os.execv(sys.executable, [sys.executable] + sys.argv[2:])
if '--install-desktop' in sys.argv:
    from appimage_desktop import install
    print(install(os.environ['APPIMAGE']))
    sys.exit(0)
control_path = runtime / 'supervisor.sock'
identity_path = runtime / 'running.json'
image = Path(os.environ.get('APPIMAGE', os.environ['APPDIR'])).resolve()
info = image.stat()
identity = {'image': str(image), 'device': info.st_dev, 'inode': info.st_ino}
lock = (runtime / 'supervisor.lock').open('w')


def send(command):
    deadline = time.monotonic() + 3
    while True:
        try:
            with socket.socket(socket.AF_UNIX) as client:
                client.settimeout(1)
                client.connect(str(control_path))
                client.sendall(command.encode())
            return
        except (FileNotFoundError, ConnectionRefusedError):
            if time.monotonic() >= deadline:
                raise SystemExit('Supervisor is not ready; retry shortly')
            time.sleep(.05)


try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    if '--upgrade' in sys.argv:
        send('quit')
        deadline = time.monotonic() + 15
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    sys.exit('Previous instance did not stop; upgrade cancelled')
                time.sleep(.05)
    else:
        for command in ('quit', 'restart-daemon', 'restart-overlay'):
            if '--' + command in sys.argv:
                send(command)
                sys.exit(0)
        try:
            running = json.loads(identity_path.read_text())
        except (OSError, ValueError):
            running = None
        if running != identity:
            sys.exit('A different AppImage is running. Use this image with --upgrade to switch safely.')
        if '--background' not in sys.argv:
            send('settings')
        sys.exit(0)

if '--quit' in sys.argv:
    sys.exit(0)
if '--upgrade' in sys.argv:
    from appimage_desktop import install
    install(os.environ['APPIMAGE'])
identity_path.write_text(json.dumps(identity))

# Do not mix a native installation's daemon with this app's private config.
for name in ('org.kde.juhradialmx', 'org.kde.juhradialmx.overlay'):
    check = subprocess.run(['dbus-send', '--session', '--print-reply',
                            '--dest=org.freedesktop.DBus', '/org/freedesktop/DBus',
                            'org.freedesktop.DBus.NameHasOwner', 'string:' + name],
                           capture_output=True, text=True, timeout=3)
    if check.returncode or 'boolean true' in check.stdout:
        sys.exit('Session bus unavailable or another JuhRadial instance is running: ' + name)

control_path.unlink(missing_ok=True)
control = socket.socket(socket.AF_UNIX)
control.bind(str(control_path))
os.chmod(control_path, 0o600)
control.listen(4)
control.settimeout(.2)
children = []
stopping = False

def stop(*_):
    global stopping
    stopping = True

signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)

def launch(command):
    child = subprocess.Popen(command)
    children.append(child)
    return child

def terminate(child):
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()

config = Path(os.environ['XDG_CONFIG_HOME']) / 'juhradial/config.json'
daemon_command = [str(APP_ROOT / 'bin/juhradiald'), '--config', str(config)]
overlay_command = [sys.executable, str(BASE / 'juhradial-overlay.py')]
injector = InputHelper(APP_ROOT / 'bin/ydotoold', runtime, os.environ.get('YDOTOOL_SOCKET'))
try:
    injector.start()
    daemon = launch(daemon_command)
    overlay = launch(overlay_command)
    if not any(arg in sys.argv for arg in ('--background', '--restart-daemon', '--restart-overlay')):
        launch(settings + [arg for arg in sys.argv[1:] if arg != '--upgrade'])
    failures = 0
    while not stopping and overlay.poll() is None:
        try:
            client, _ = control.accept()
        except socket.timeout:
            client = None
        if client is not None:
            with client:
                client.settimeout(1)
                try:
                    command = client.recv(64).decode('ascii')
                except (TimeoutError, UnicodeError):
                    command = ''
            if command == 'settings':
                launch(settings)
            elif command == 'quit':
                stopping = True
            elif command == 'restart-overlay':
                terminate(overlay)
                overlay = launch(overlay_command)
            elif command == 'restart-daemon':
                terminate(daemon)
                daemon = launch(daemon_command)
                failures = 0
        if daemon.poll() is not None:
            if daemon.returncode == 0 or failures >= 3:
                print('Daemon stopped or repeatedly failed; stopping bundled processes', flush=True)
                break
            failures += 1
            print(f'Daemon exited ({daemon.returncode}); restarting', flush=True)
            time.sleep(1)
            if not stopping:
                daemon = launch(daemon_command)
finally:
    for child in children:
        terminate(child)
    injector.close()
    identity_path.unlink(missing_ok=True)
    control.close()
    control_path.unlink(missing_ok=True)
    # These transient scripts were loaded by our daemon, not installed on disk.
    for plugin in ('juhradialmx-active-window', 'juhradialmx-cursor-screen'):
        subprocess.run(['dbus-send', '--session', '--print-reply', '--dest=org.kde.KWin',
                        '/Scripting', 'org.kde.kwin.Scripting.unloadScript', 'string:' + plugin],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
