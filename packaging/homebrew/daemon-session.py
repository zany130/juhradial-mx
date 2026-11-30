"""Own an input helper for a native daemon session, without a host service."""
import fcntl
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def main():
    binary, helper, *arguments = sys.argv[1:]
    # CLI operations must never start an input injector.
    if any(arg in arguments for arg in ('--version', '-V', '--help', '-h', '--list-devices', '--export', '--import')):
        os.execv(binary, [binary, *arguments])
    runtime = os.environ.get('XDG_RUNTIME_DIR')
    if not runtime or not Path(runtime).is_dir():
        raise SystemExit('A logged-in desktop session with XDG_RUNTIME_DIR is required')
    lock = os.open(Path(runtime) / 'juhradial-homebrew.lock', os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit('The Homebrew daemon session is already running')
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    owned = bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus',
        'org.freedesktop.DBus', 'NameHasOwner', GLib.Variant('(s)', ('org.kde.juhradialmx',)),
        None, 0, 2000, None).unpack()[0]
    if owned:
        raise SystemExit('Another JuhRadial daemon is running; stop that installation first')
    socket = Path(os.environ.setdefault('YDOTOOL_SOCKET', str(Path(runtime) / 'juhradial-ydotool.sock')))
    children = []
    owned_socket = None
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True
        for child in children:
            if child.poll() is None:
                child.terminate()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        if not socket.exists():
            injector = subprocess.Popen([helper, '--socket-path=' + str(socket), '--socket-perm=0600'])
            children.append(injector)
            for _ in range(100):
                if socket.exists() or injector.poll() is not None or stopping:
                    break
                time.sleep(.02)
            if socket.exists() and injector.poll() is None:
                owned_socket = socket
            else:
                print('Input helper unavailable; check /dev/uinput access. Keyboard/mouse injection may fail.', file=sys.stderr)
        if stopping:
            return 0
        daemon = subprocess.Popen([binary, *arguments])
        children.append(daemon)
        result = daemon.wait()
        return 0 if stopping else result
    finally:
        stop()
        for child in children:
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        if owned_socket is not None:
            owned_socket.unlink(missing_ok=True)
        os.close(lock)


if __name__ == '__main__':
    result = main()
    # main() has already reaped the input helper and removed our socket.
    # Preserve a daemon crash as a signal, so the user unit's
    # Restart=on-abnormal still works with this supervisor as its main process.
    # sys.exit(-signal) would instead turn it into an ordinary exit status.
    if result < 0:
        signum = -result
        if signum not in (signal.SIGKILL, signal.SIGSTOP):
            signal.signal(signum, signal.SIG_DFL)
        os.kill(os.getpid(), signum)
    sys.exit(result)
