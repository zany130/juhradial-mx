"""Socket probes never inject input or remove an unrelated endpoint."""
import importlib.util
import os
from pathlib import Path
import socket
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('native_input', Path(__file__).resolve().parents[1] / 'packaging/native_input.py')
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)


class SocketTest(unittest.TestCase):
    def test_live_socket_is_preserved_without_data(self):
        with tempfile.TemporaryDirectory() as tmp, socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as server:
            path = Path(tmp) / 'input.sock'
            server.bind(str(path))
            self.assertTrue(native.socket_ready(path, recover_stale=True))
            server.setblocking(False)
            with self.assertRaises(BlockingIOError):
                server.recv(1)
            self.assertTrue(path.exists())

    def test_only_managed_stale_socket_is_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'input.sock'
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as server:
                server.bind(str(path))
            with self.assertRaises(RuntimeError):
                native.socket_ready(path)
            self.assertTrue(path.exists())
            self.assertFalse(native.socket_ready(path, recover_stale=True))
            self.assertFalse(path.exists())

    def test_regular_file_and_symlink_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'user-file'
            file.write_text('keep')
            link = Path(tmp) / 'input.sock'
            link.symlink_to(file)
            for path in (file, link):
                with self.assertRaises(RuntimeError):
                    native.socket_ready(path, recover_stale=True)
            self.assertEqual(file.read_text(), 'keep')
            self.assertTrue(link.is_symlink())

    def test_insecure_runtime_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'private'
            native.private_directory(path)
            path.chmod(0o755)
            with self.assertRaises(RuntimeError):
                native.private_directory(path)


if __name__ == '__main__':
    unittest.main()
