"""Isolated packaging contracts: no real device, desktop service or app launch."""
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'packaging/appimage' / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


desktop = load('desktop', 'desktop.py')
abi = load('abi', 'check-abi.py')
fetcher = load('fetcher', 'fetch-inputs.py')


class BuildTest(unittest.TestCase):
    def test_abi_gate_rejects_new_symbols_and_empty_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(RuntimeError, 'No ELF'):
                abi.check(root, '2.36')
            (root / 'binary').write_bytes(b'\x7fELFfixture')
            with patch.object(abi.subprocess, 'check_output', return_value='GLIBC_2.9 GLIBC_2.36'):
                self.assertEqual(abi.check(root, '2.36'), 1)
            with patch.object(abi.subprocess, 'check_output', return_value='GLIBC_2.42'):
                with self.assertRaisesRegex(RuntimeError, 'baseline exceeded'):
                    abi.check(root, '2.36')

    def test_changed_download_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / 'lock.json'
            manifest.write_text(json.dumps({'tool': {'url': 'https://example.invalid/tool', 'sha256': '0' * 64}}))
            with patch.object(fetcher.urllib.request, 'urlopen', return_value=io.BytesIO(b'changed')):
                with self.assertRaisesRegex(ValueError, 'Checksum mismatch'):
                    fetcher.fetch(manifest, Path(tmp) / 'downloads')
            self.assertFalse((Path(tmp) / 'downloads/tool').exists())


class DesktopTest(unittest.TestCase):
    def test_stable_launcher_switches_without_deleting_old_images(self):
        with tempfile.TemporaryDirectory(prefix='juh spaces ') as tmp, patch.dict(os.environ, XDG_DATA_HOME=tmp):
            images = []
            for name in ('old $%`".AppImage', 'new.AppImage'):
                image = Path(tmp) / name
                image.write_text('#!/bin/sh\nprintf "%s\\n" "$0" "$@"\n')
                image.chmod(0o755)
                images.append(image)
            launcher = desktop.install(images[0])
            first = subprocess.check_output([str(launcher), 'argument with spaces'], text=True)
            self.assertIn('argument with spaces', first)
            self.assertEqual(desktop.install(images[1]), launcher)
            self.assertEqual((launcher.parent / 'current.AppImage').resolve(), images[1])
            self.assertTrue(images[0].exists())

    def test_foreign_registration_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, XDG_DATA_HOME=tmp):
            image = Path(tmp) / 'image'
            image.write_text('#!/bin/sh\n'); image.chmod(0o755)
            entry = Path(tmp) / 'applications/org.kde.juhradialmx.settings.desktop'
            entry.parent.mkdir(); entry.write_text('foreign')
            with self.assertRaises(RuntimeError):
                desktop.install(image)
            self.assertEqual(entry.read_text(), 'foreign')

    def test_exec_escaping_and_background_autostart(self):
        self.assertEqual(desktop.exec_argument('/tmp/a b%'), '"/tmp/a b%%"')
        with self.assertRaises(ValueError):
            desktop.exec_argument('/tmp/a\nb')
        # Exercise the real backend writer without importing/starting Qt.
        import ast
        source = ast.parse((ROOT / 'settings-qt/bridge/backend.py').read_text())
        method = next(n for n in ast.walk(source) if isinstance(n, ast.FunctionDef) and n.name == '_write_autostart')
        method.decorator_list = []
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, JUHRADIAL_APPIMAGE='1'), patch.dict(sys.modules, appimage_desktop=desktop):
            namespace = {'os': os, 'AUTOSTART': Path(tmp) / 'autostart/app.desktop'}
            exec(compile(ast.Module(body=[method], type_ignores=[]), '<autostart>', 'exec'), namespace)
            namespace['_write_autostart']('/tmp/a b%')
            self.assertIn('Exec="/tmp/a b%%" --background\n', namespace['AUTOSTART'].read_text())


class SupervisorTest(unittest.TestCase):
    def test_upgrade_stops_old_processes_and_switches_image(self):
        with tempfile.TemporaryDirectory(prefix='juh-upgrade-') as tmp:
            root = Path(tmp)
            tools = root / 'tools'; tools.mkdir()
            dbus = tools / 'dbus-send'
            dbus.write_text('#!/bin/sh\nprintf "boolean false\\n"\n'); dbus.chmod(0o755)
            env = dict(os.environ, HOME=tmp, XDG_RUNTIME_DIR=tmp, XDG_DATA_HOME=str(root / 'data'),
                       XDG_CONFIG_HOME=str(root / 'config'), PATH=str(tools) + ':' + os.environ['PATH'])
            env.pop('YDOTOOL_SOCKET', None)
            processes = []
            def bundle(name):
                app = root / name
                base = app / 'usr/share/juhradial'
                (base / 'settings-qt').mkdir(parents=True)
                (app / 'usr/bin').mkdir(parents=True)
                for source, target in [('packaging/appimage/process-launcher.py', 'process-launcher.py'),
                                       ('packaging/appimage/desktop.py', 'appimage_desktop.py'),
                                       ('packaging/native_input.py', 'native_input.py'), ('overlay/config_paths.py', 'config_paths.py')]:
                    shutil.copy2(ROOT / source, base / target)
                sleeper = '#!' + sys.executable + '\nimport time\ntime.sleep(60)\n'
                (base / 'juhradial-overlay.py').write_text(sleeper)
                (base / 'settings-qt/main.py').write_text('pass\n')
                daemon = app / 'usr/bin/juhradiald'; daemon.write_text(sleeper); daemon.chmod(0o755)
                helper = app / 'usr/bin/ydotoold'
                helper.write_text('#!' + sys.executable + '\nimport socket,sys,time,os\n'
                    'p=next(a.split("=",1)[1] for a in sys.argv if a.startswith("--socket-path="))\n'
                    's=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM);s.bind(p);os.chmod(p,0o600);time.sleep(60)\n')
                helper.chmod(0o755)
                image = root / (name + '.AppImage'); image.write_text('#!/bin/sh\n'); image.chmod(0o755)
                return [sys.executable, str(base / 'process-launcher.py')], dict(env, APPDIR=str(app), APPIMAGE=str(image))
            old_args, old_env = bundle('old')
            new_args, new_env = bundle('new')
            try:
                old = subprocess.Popen(old_args + ['--background'], env=old_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                processes.append(old)
                socket_path = root / 'juhradial-appimage/supervisor.sock'
                for _ in range(100):
                    if socket_path.exists(): break
                    time.sleep(.03)
                self.assertTrue(socket_path.exists(), old.stderr.read().decode() if old.poll() is not None else "supervisor startup timed out")
                rejected = subprocess.run(new_args + ['--background'], env=new_env, capture_output=True, text=True, timeout=5)
                self.assertNotEqual(rejected.returncode, 0)
                self.assertIn('--upgrade', rejected.stderr)
                new = subprocess.Popen(new_args + ['--upgrade', '--background'], env=new_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                processes.append(new)
                self.assertEqual(old.wait(timeout=10), 0)
                link = root / 'data/juhradial/appimage/current.AppImage'
                for _ in range(100):
                    if link.exists() and socket_path.exists(): break
                    time.sleep(.03)
                self.assertEqual(link.resolve(), Path(new_env['APPIMAGE']))
                subprocess.run(new_args + ['--quit'], env=new_env, check=True, timeout=5)
                self.assertEqual(new.wait(timeout=10), 0)
                self.assertFalse((root / 'juhradial-appimage/input.sock').exists())
            finally:
                for process in processes:
                    if process.poll() is None:
                        process.terminate()
                    process.communicate(timeout=10)


if __name__ == '__main__':
    unittest.main()
