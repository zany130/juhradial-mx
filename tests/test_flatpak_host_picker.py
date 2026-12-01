"""Opt-in host discovery and saved commands; never contact the live host bus."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'settings-qt'))
from bridge import host_applications as host
from bridge import host_applications_probe as probe


@pytest.mark.parametrize('code', [0, 1])
def test_permission_probe_uses_actual_interface(code):
    with patch.object(host.subprocess, 'run', return_value=subprocess.CompletedProcess([], code)) as run:
        assert host.host_access_allowed() is (code == 0)
    assert run.call_args.args[0] == ['flatpak-spawn', '--host', 'true']


@pytest.mark.parametrize('error', [FileNotFoundError(), subprocess.TimeoutExpired('flatpak-spawn', 3)])
def test_permission_probe_fails_closed(error):
    with patch.object(host.subprocess, 'run', side_effect=error):
        assert not host.host_access_allowed()


def test_discovery_transports_script_as_argument():
    rows = [{'name': 'Example', 'command': 'flatpak-spawn --host gio launch /example.desktop'}]
    with patch.object(host.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, json.dumps(rows), '')) as run:
        assert host.list_host_applications() == rows
    assert run.call_args.args[0][:4] == ['flatpak-spawn', '--host', 'python3', '-c']
    assert not run.call_args.kwargs.get('shell')


def test_discovery_failure_is_reported():
    with patch.object(host.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, '', 'denied')):
        with pytest.raises(RuntimeError):
            host.list_host_applications()


def test_host_desktop_filters_precedence_and_quoting(tmp_path):
    user, system = tmp_path / 'user data', tmp_path / 'system'
    def entry(root, name, extra=''):
        path = root / 'applications' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('[Desktop Entry]\nType=Application\nName=Example\nExec=example %U\n' + extra)
        return path
    entry(system, 'hidden.desktop')
    entry(user, 'hidden.desktop', 'Hidden=true\n')
    entry(user, 'terminal.desktop', 'Terminal=true\n')
    entry(user, 'no-display.desktop', 'NoDisplay=true\n')
    entry(user, 'gnome.desktop', 'OnlyShowIn=GNOME;\n')
    entry(user, 'not-kde.desktop', 'NotShowIn=KDE;\n')
    entry(user, 'missing.desktop', 'TryExec=nonexistent-test-program\n')
    selected = entry(user, "with 'quote' $value.desktop", 'Icon=/host/private/icon.png\n')
    exported = entry(system, 'org.example.Flatpak.desktop', 'Icon=org.example.Flatpak\n')
    with patch.dict(os.environ, XDG_CURRENT_DESKTOP='KDE'), patch.object(probe.shutil, 'which', side_effect=lambda cmd: '/usr/bin/gio' if cmd == 'gio' else None):
        rows = probe.applications([user, system])
    assert {r['id'] for r in rows} == {selected.name, exported.name}
    for row in rows:
        path = selected if row['id'] == selected.name else exported
        assert shlex.split(row['command']) == ['flatpak-spawn', '--host', 'gio', 'launch', str(path)]
    assert next(r for r in rows if r['id'] == selected.name)['icon'] == ''


def test_backend_rechecks_permission_and_drops_revoked_list():
    from bridge.backend import Backend
    instance = SimpleNamespace(configChanged=Mock(), toast=Mock())
    with patch.dict(os.environ, FLATPAK_ID='org.juhlabs.JuhRadialMX'), \
            patch.object(host, 'host_access_allowed', side_effect=[False, True, False]), \
            patch.object(host, 'list_host_applications', return_value=[{'id': 'example.desktop'}]) as listing:
        assert Backend.listApplications(instance) == []
        assert instance._host_application_access is False
        assert Backend.listApplications(instance) == [{'id': 'example.desktop'}]
        assert instance._host_application_access is True
        assert Backend.listApplications(instance) == []
        assert instance._host_application_access is False
    listing.assert_called_once()


def test_saved_picker_command_remains_explicit_host_launch():
    import importlib.util
    spec = importlib.util.spec_from_file_location('flatpak_commands', ROOT / 'packaging/flatpak-command.py')
    commands = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(commands)
    argv = ['flatpak-spawn', '--host', 'gio', 'launch', "/home/test/app's name.desktop"]
    assert commands.plan(shlex.join(argv)) == argv


def load_commands():
    import importlib.util
    spec = importlib.util.spec_from_file_location('flatpak_commands', ROOT / 'packaging/flatpak-command.py')
    commands = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(commands)
    return commands


@pytest.mark.parametrize('mode', ['--exec', '--shell'])
def test_revoked_saved_action_notifies_without_launching(mode):
    commands = load_commands()
    with patch.object(commands.sys, 'argv', ['juhradial-run-command', mode, "flatpak-spawn --host gio launch '/host/app name.desktop'"]), \
            patch.object(commands.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1)), \
            patch.object(commands, 'notify_error') as notify, patch.object(commands.os, 'execvp') as execute:
        assert commands.run() == 1
    execute.assert_not_called()
    message = notify.call_args.args[0]
    assert 'disabled or unavailable' in message
    assert 'weakens sandbox security' in message
    assert 'Pick an application' in message


def test_permitted_saved_action_still_launches():
    commands = load_commands()
    argv = ['flatpak-spawn', '--host', 'gio', 'launch', '/host/app name.desktop']
    with patch.object(commands.sys, 'argv', ['juhradial-run-command', '--exec', shlex.join(argv)]), \
            patch.object(commands.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)), \
            patch.object(commands, 'notify_error') as notify, patch.object(commands.os, 'execvp') as execute:
        assert commands.run() == 0
    execute.assert_called_once_with(argv[0], argv)
    notify.assert_not_called()


def test_sandbox_action_does_not_probe_host_access():
    commands = load_commands()
    with patch.object(commands.subprocess, 'run') as run:
        commands.require_host_access('playerctl play-pause')
    run.assert_not_called()


def test_error_notification_uses_desktop_bus():
    commands = load_commands()
    from gi.repository import Gio
    bus = Mock()
    with patch.object(Gio, 'bus_get_sync', return_value=bus):
        commands.notify_error('Host access disabled <test>')
    args = bus.call_sync.call_args.args
    assert args[:4] == ('org.freedesktop.Notifications', '/org/freedesktop/Notifications',
                        'org.freedesktop.Notifications', 'Notify')
    assert args[4].unpack()[4] == 'Host access disabled &lt;test&gt;'
