"""Isolated lifecycle and desktop-registration checks; no actual device access."""
import importlib.util
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('desktop', HERE / 'desktop.py')
desktop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(desktop)


class DesktopTest(unittest.TestCase):
    def test_registration_preserves_other_files(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, XDG_DATA_HOME=tmp):
            share = Path(tmp) / 'brew share'
            desktop.register(share, 'install')
            desktop.register(share, 'install')
            target = Path(tmp) / 'applications/juhradial-mx-homebrew.desktop'
            self.assertEqual(target.readlink(), share / 'applications/juhradial-mx.desktop')
            desktop.register(share, 'remove')
            target.write_text('user content')
            with self.assertRaises(SystemExit):
                desktop.register(share, 'install')
            desktop.register(share, 'remove')
            self.assertEqual(target.read_text(), 'user content')


class LifecycleTest(unittest.TestCase):
    def test_stop_reaps_children_and_duplicate_is_rejected(self):
        if os.environ.get('JUH_TEST_PRIVATE_BUS') != '1':
            self.skipTest('Requires explicit private bus')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            helper = root / 'helper'
            helper.write_text('#!' + sys.executable + '\nimport os,socket,time\n'
                's=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM)\ns.bind(os.environ["YDOTOOL_SOCKET"])\n'
                'open(os.environ["PIDFILE"]+".helper","w").write(str(os.getpid()))\ntime.sleep(60)\n')
            helper.chmod(0o755)
            daemon = root / 'daemon'
            daemon.write_text('#!' + sys.executable + '\nimport os,time\n'
                'open(os.environ["PIDFILE"],"w").write(str(os.getpid()))\ntime.sleep(60)\n')
            daemon.chmod(0o755)
            env = dict(os.environ, XDG_RUNTIME_DIR=tmp, YDOTOOL_SOCKET=str(root / 'input.sock'), PIDFILE=str(root / 'pid'))
            args = [sys.executable, str(HERE / 'daemon-session.py'), str(daemon), str(helper)]
            proc = subprocess.Popen(args, env=env)
            try:
                for _ in range(200):
                    if (root / 'pid').exists():
                        break
                    time.sleep(.01)
                self.assertTrue((root / 'pid').exists())
                duplicate = subprocess.run(args, env=env, capture_output=True, text=True, timeout=3)
                self.assertNotEqual(duplicate.returncode, 0)
                self.assertIn('already running', duplicate.stderr)
                pids = [int((root / name).read_text()) for name in ('pid', 'pid.helper')]
                proc.terminate()
                self.assertEqual(proc.wait(timeout=6), 0)
                self.assertFalse((root / 'input.sock').exists())
                for pid in pids:
                    with self.assertRaises(ProcessLookupError):
                        os.kill(pid, 0)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=6)


if __name__ == '__main__':
    unittest.main()
