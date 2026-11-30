"""AppDir publication must never mix payloads or damage an existing output."""
import argparse
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    'appimage_builder', ROOT / 'packaging/appimage/build-appdir.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class FreshAppDirTest(unittest.TestCase):
    def test_assembler_generates_valid_files_and_preserves_package_precedence(self):
        # A tiny non-ELF sysroot exercises the actual copy/template/publication
        # path without needing Qt, patchelf or the prepared desktop runtime.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, runtime, packages = (root / name for name in ('repo', 'runtime', 'packages'))
            for name in ('overlay', 'assets', 'settings-qt/assets/wheels', 'packaging/appimage'):
                (repo / name).mkdir(parents=True)
            for name in ('bin', 'lib/python3.13/site-packages',
                         'lib/x86_64-linux-gnu/girepository-1.0', 'share/licenses'):
                (runtime / name).mkdir(parents=True)
            for name in ('QtQml', 'QtQuick', 'QtCore', 'Qt', 'QML'):
                (runtime / 'lib/qml' / name).mkdir(parents=True)
            for name in ('platforms', 'imageformats', 'iconengines', 'platforminputcontexts',
                         'platformthemes', 'egldeviceintegrations', 'xcbglintegrations',
                         'styles', 'tls', 'networkinformation', 'wayland-decoration-client',
                         'wayland-graphics-integration-client', 'wayland-shell-integration'):
                (runtime / 'lib/plugins' / name).mkdir(parents=True)
            (packages / 'PyQt6').mkdir(parents=True)
            (runtime / 'lib/python3.13/site-packages/example.py').write_text('old runtime')
            (packages / 'example.py').write_text('package override')
            for name in ('LICENSE', 'assets/juhradial-mx.svg', 'packaging/appimage/AppRun',
                         'packaging/appimage/process-launcher.py', 'packaging/native_input.py',
                         'packaging/appimage/desktop.py', 'packaging/appimage/diagnostics.py'):
                (repo / name).write_text('fixture')
            (runtime / 'bin/python3.13').write_text('fixture interpreter')
            daemon = root / 'daemon'
            daemon.write_text('fixture daemon')
            output = root / 'AppDir'
            args = argparse.Namespace(runtime=runtime, python_packages=packages,
                                      daemon=daemon, appdir=output, patchelf='unused')
            with patch.object(builder.subprocess, 'check_output', return_value='fixture-commit\n'):
                self.assertEqual(builder.build_appdir(args, repo), 0)
            python = output / 'usr/lib/python3.13'
            compile((python / 'sitecustomize.py').read_text(), 'sitecustomize.py', 'exec')
            self.assertEqual((python / 'site-packages/example.py').read_text(), 'package override')
            desktop = (output / 'juhradial-mx.desktop').read_text().splitlines()
            self.assertEqual(desktop[0], '[Desktop Entry]')
            self.assertIn('Exec=AppRun', desktop)
            self.assertTrue((output / 'usr/bin/python3').is_file())

    def test_success_publishes_complete_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'with spaces.AppDir'

            def assemble(args, repo, stage):
                self.assertFalse(output.exists())
                self.assertEqual(list(stage.iterdir()), [stage / '.juhradial-appdir'])
                (stage / 'payload').write_text('new version')
                return 3

            with patch.object(builder, 'assemble', side_effect=assemble):
                self.assertEqual(builder.build_appdir(argparse.Namespace(appdir=output), ROOT), 3)
            self.assertEqual((output / 'payload').read_text(), 'new version')
            self.assertEqual(list(Path(tmp).iterdir()), [output])

    def test_existing_outputs_including_marked_appdirs_are_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'AppDir'
            output.mkdir()
            (output / 'obsolete-library.so').write_bytes(b'old library')
            for marked in (False, True):
                if marked:
                    (output / '.juhradial-appdir').touch()
                with patch.object(builder, 'assemble') as assemble:
                    with self.assertRaisesRegex(SystemExit, 'existing AppDir'):
                        builder.build_appdir(argparse.Namespace(appdir=output), ROOT)
                    assemble.assert_not_called()
                self.assertEqual((output / 'obsolete-library.so').read_bytes(), b'old library')

    def test_symlink_destination_is_never_followed(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'missing'
            output = Path(tmp) / 'AppDir'
            output.symlink_to(target)
            with self.assertRaisesRegex(SystemExit, 'existing AppDir'):
                builder.build_appdir(argparse.Namespace(appdir=output), ROOT)
            self.assertEqual(output.readlink(), target)
            self.assertFalse(target.exists())

    def test_failure_removes_only_our_staging_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'AppDir'
            previous = Path(tmp) / 'previous.AppDir'
            previous.mkdir()
            (previous / 'payload').write_text('keep')

            def fail(args, repo, stage):
                (stage / 'partial').write_text('incomplete')
                raise RuntimeError('unresolved dependency')

            with patch.object(builder, 'assemble', side_effect=fail):
                with self.assertRaisesRegex(RuntimeError, 'unresolved dependency'):
                    builder.build_appdir(argparse.Namespace(appdir=output), ROOT)
            self.assertEqual(list(Path(tmp).iterdir()), [previous])
            self.assertEqual((previous / 'payload').read_text(), 'keep')

    def test_destination_created_during_assembly_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'AppDir'

            def assemble(args, repo, stage):
                output.mkdir()
                (output / 'foreign').write_text('keep')
                return 0

            with patch.object(builder, 'assemble', side_effect=assemble):
                with self.assertRaisesRegex(SystemExit, 'appeared during assembly'):
                    builder.build_appdir(argparse.Namespace(appdir=output), ROOT)
            self.assertEqual(list(Path(tmp).iterdir()), [output])
            self.assertEqual((output / 'foreign').read_text(), 'keep')


if __name__ == '__main__':
    unittest.main()
