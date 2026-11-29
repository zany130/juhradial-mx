"""Own the input helper only for this daemon session; never install a service."""
import os
from pathlib import Path
import signal
import subprocess
import sys


def main():
    binary, helper, *arguments = sys.argv[1:]
    # Read-only CLI operations must never start an input injector.
    if any(arg in arguments for arg in ('--version', '-V', '--help', '-h', '--list-devices', '--export', '--import')):
        os.execv(binary, [binary, *arguments])
    runtime = os.environ.get('XDG_RUNTIME_DIR')
    if not runtime or not Path(runtime).is_dir():
        raise SystemExit('A logged-in desktop session with XDG_RUNTIME_DIR is required')
    socket = Path(runtime) / 'juhradial-ydotool.sock'
    os.environ.setdefault('YDOTOOL_SOCKET', str(socket))
    children = []
    owned_socket = None

    def stop(*_):
        for child in children:
            if child.poll() is None:
                child.terminate()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        if not Path(os.environ['YDOTOOL_SOCKET']).exists():
            owned_socket = Path(os.environ['YDOTOOL_SOCKET'])
            children.append(subprocess.Popen([helper, '--socket-path=' + os.environ['YDOTOOL_SOCKET'], '--socket-perm=0600']))
        daemon = subprocess.Popen([binary, *arguments])
        children.append(daemon)
        return daemon.wait()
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


if __name__ == '__main__':
    sys.exit(main())
