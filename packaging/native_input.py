"""Private ydotool helper lifecycle shared by native packaging formats."""
import errno
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
import time


def private_directory(path):
    path = Path(path)
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise RuntimeError(f'Expected a private user-owned runtime directory: {path}')
    return path


def socket_ready(path, *, recover_stale=False):
    """Probe without sending input; only recover the package's private socket."""
    path = Path(path)
    try:
        before = path.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISSOCK(before.st_mode) or before.st_uid != os.getuid():
        raise RuntimeError(f'Refusing non-socket or foreign input endpoint: {path}')
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as client:
            client.connect(str(path))
        return True
    except OSError as error:
        if error.errno != errno.ECONNREFUSED or not recover_stale:
            raise RuntimeError(f'Input socket is unavailable; not removing {path}') from error
        after = path.lstat()
        if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
            raise RuntimeError('Input socket changed during recovery')
        path.unlink()
        return False


class InputHelper:
    def __init__(self, binary, directory, override=None):
        self.directory = private_directory(directory)
        self.path = Path(override) if override else self.directory / 'input.sock'
        self.managed = self.path == self.directory / 'input.sock'
        self.binary = str(binary)
        self.process = None
        self.identity = None

    def start(self):
        os.environ['YDOTOOL_SOCKET'] = str(self.path)
        if socket_ready(self.path, recover_stale=self.managed):
            return True
        try:
            self.process = subprocess.Popen([self.binary, '--socket-path=' + str(self.path),
                                             '--socket-perm=0600'])
        except OSError as error:
            print(f'Input helper unavailable: {error}', file=sys.stderr)
            return False
        for _ in range(100):
            if self.process.poll() is not None:
                break
            if self.path.exists():
                info = self.path.lstat()
                if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
                    raise RuntimeError('Input helper created an invalid socket')
                self.identity = (info.st_dev, info.st_ino)
                if socket_ready(self.path):
                    return True
            time.sleep(.02)
        print('Input helper unavailable; check /dev/uinput access. '
              'Keyboard/mouse injection may fail.', file=sys.stderr)
        return False

    def close(self):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self.identity is not None:
            try:
                info = self.path.lstat()
                if (info.st_dev, info.st_ino) == self.identity:
                    self.path.unlink()
            except FileNotFoundError:
                pass
