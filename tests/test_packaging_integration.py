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


@pytest.mark.parametrize('state', ['enabled', 'enabled-runtime', 'disabled', 'not-found'])
def test_homebrew_login_health_checks_persistent_daemon(state, tmp_path):
    sys.path.insert(0, str(ROOT / 'settings-qt'))
    from bridge import backend
    entry = tmp_path / 'autostart.desktop'
    entry.write_text(f'[Desktop Entry]\nExec={sys.executable}\n')
    instance = SimpleNamespace(get=lambda *args: True)
    env = {key: value for key, value in os.environ.items() if key not in FLAGS}
    env['JUHRADIAL_HOMEBREW'] = '1'
    result = subprocess.CompletedProcess([], 0 if state.startswith('enabled') else 1, state + '\n', '')
    with patch.dict(os.environ, env, clear=True), patch.object(backend, 'AUTOSTART', entry), \
            patch.object(backend.subprocess, 'run', return_value=result) as run:
        status = backend.Backend.autostartStatus(instance)
    assert status['ok'] is (state == 'enabled')
    if state != 'enabled':
        assert 'brew services start' in status['text']
    assert run.call_args.args[0] == ['systemctl', '--user', 'is-enabled', 'juhradialmx-daemon.service']


def test_homebrew_repair_restores_missing_overlay_entry(tmp_path):
    sys.path.insert(0, str(ROOT / 'settings-qt'))
    from bridge import backend
    entry = tmp_path / 'autostart' / 'juhradial-mx.desktop'
    instance = SimpleNamespace(get=lambda *args: True,
                               _installed_launcher=lambda: sys.executable,
                               _write_autostart=backend.Backend._write_autostart)
    env = {key: value for key, value in os.environ.items() if key not in FLAGS}
    env['JUHRADIAL_HOMEBREW'] = '1'
    with patch.dict(os.environ, env, clear=True), patch.object(backend, 'AUTOSTART', entry):
        backend.Backend._repair_autostart_if_stale(instance)
    assert f'Exec={sys.executable}\n' in entry.read_text()


@pytest.mark.parametrize('flatpak', [False, True])
def test_settings_atomic_save_uses_package_xdg_config(tmp_path, flatpak):
    config = tmp_path / ('.var/app/org.juhlabs.JuhRadialMX/config' if flatpak else '.config')
    env = {key: value for key, value in os.environ.items() if key not in FLAGS}
    env.update(HOME=str(tmp_path), XDG_CONFIG_HOME=str(config), PYTHONPATH=str(ROOT / 'settings-qt'))
    if flatpak:
        env['FLATPAK_ID'] = 'org.juhlabs.JuhRadialMX'
    subprocess.run([sys.executable, '-c', '''
import json, os
from pathlib import Path
from types import SimpleNamespace
from bridge.backend import Backend, CONFIG, CONFIG_DIR
expected = Path(os.environ['XDG_CONFIG_HOME']) / 'juhradial' / 'config.json'
assert CONFIG == expected
errors = []
instance = SimpleNamespace(_cfg={'app': {'start_at_login': False}},
    _normalize_numbers=Backend._normalize_numbers, toast=SimpleNamespace(emit=errors.append))
Backend._save(instance)
assert not errors, errors
assert json.loads(expected.read_text()) == instance._cfg
instance._cfg['app']['start_at_login'] = True
Backend._save(instance)
assert not errors, errors
assert json.loads(expected.read_text())['app']['start_at_login'] is True
assert not list(CONFIG_DIR.glob('config.*.tmp'))
'''], env=env, check=True)
    if flatpak:
        assert not (tmp_path / '.config/juhradial/config.json').exists()


@pytest.mark.parametrize('value', ['', 'relative', '/tmp/juhradial-test-custom'])
def test_theme_paths_reject_invalid_xdg_values(value, tmp_path):
    env = dict(os.environ, HOME=str(tmp_path), XDG_CONFIG_HOME=value, XDG_CACHE_HOME=value,
               PYTHONPATH=str(ROOT / 'settings-qt'))
    subprocess.run([sys.executable, '-c', '''
import os
from pathlib import Path
from bridge.theme import UI_STATE, SPOT_CACHE
value = os.environ['XDG_CONFIG_HOME']
config = Path(value) if value and Path(value).is_absolute() else Path.home() / '.config'
cache = Path(value) if value and Path(value).is_absolute() else Path.home() / '.cache'
assert UI_STATE == config / 'juhradial/ui_state.json'
assert SPOT_CACHE == cache / 'juhradial/spots'
'''], env=env, check=True)


def test_gtk_flow_approval_uses_shared_xdg_directory(tmp_path):
    # Extract only this callback: importing the GTK page constructs global settings.
    import ast
    import json
    import time
    tree = ast.parse((ROOT / 'overlay/settings_page_flow.py').read_text())
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'FlowPage')
    callback = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == '_approve_pending_peer')
    config = tmp_path / 'custom config' / 'juhradial'
    namespace = dict(CONFIG_DIR=config, os=os, json=json, time=time)
    exec(compile(ast.Module(body=[callback], type_ignores=[]), '<flow callback>', 'exec'), namespace)
    namespace['_approve_pending_peer'](None, dict(fingerprint='test-key', hostname='peer'))
    path = config / 'flow_trusted.json'
    assert json.loads(path.read_text())['trusted']['test-key']['hostname'] == 'peer'
    assert path.stat().st_mode & 0o777 == 0o600
    assert not (tmp_path / '.config').exists()
