"""Package-specific behavior must coexist in the integrated source tree."""
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ('JUHRADIAL_APPIMAGE', 'FLATPAK_ID', 'JUHRADIAL_HOMEBREW')


@pytest.mark.parametrize('package', [None, *FLAGS])
def test_startup_default_by_package(package):
    env = {key: value for key, value in os.environ.items() if key not in FLAGS}
    env['PYTHONPATH'] = str(ROOT / 'settings-qt')
    if package:
        env[package] = '1'
    subprocess.run([sys.executable, '-c',
                    'from bridge.backend import DEFAULT_CONFIG; '
                    f'assert DEFAULT_CONFIG["app"]["start_at_login"] is {package is None}'],
                   env=env, check=True)


@pytest.mark.parametrize('package', [None, *FLAGS])
def test_daemon_restart_uses_the_package_owner(package):
    sys.path.insert(0, str(ROOT / 'settings-qt'))
    from bridge.backend import Backend
    env = {key: value for key, value in os.environ.items() if key not in FLAGS}
    if package:
        env[package] = '1'
    with patch.dict(os.environ, env, clear=True), patch('bridge.backend.subprocess.Popen') as launch:
        Backend.restartDaemon(SimpleNamespace(notify=lambda *args: None))
    expected = (['juhradial-mx', '--restart-daemon']
                if package in FLAGS[:2]
                else ['systemctl', '--user', 'restart', 'juhradialmx-daemon.service'])
    assert launch.call_args.args[0] == expected
