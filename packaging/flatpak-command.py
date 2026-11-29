#!/usr/bin/python3
"""Run user desktop actions on the host, keeping packaged helpers local.

The existing org.freedesktop.Flatpak permission is required. Flow, the daemon,
and other internal application processes do not use this dispatcher.
"""
import os
from pathlib import Path
import shlex
import subprocess
import sys

BASE = Path('/app/share/juhradial')
sys.path.insert(0, str(BASE / 'settings-qt'))
INTERNAL_APP_HELPER = str(BASE / 'settings-qt/bridge/host_applications.py')
CALCULATOR_PRESET = 'kcalc || gnome-calculator || qalculate-gtk || xcalc'
DESKTOP_IDS = {
    'kwrite': ('org.kde.kwrite.desktop', 'org.kde.kate.desktop', 'org.gnome.TextEditor.desktop'),
    'gnome-text-editor': ('org.gnome.TextEditor.desktop', 'org.gnome.gedit.desktop'),
    'cosmic-edit': ('com.system76.CosmicEdit.desktop',),
    'kcalc': ('org.kde.kcalc.desktop', 'org.gnome.Calculator.desktop', 'qalculate-gtk.desktop'),
}


def plan(command, shell=False, inventory=None):
    """Return an argv; never execute while resolving an action."""
    args = shlex.split(command)
    if not args:
        raise ValueError('Empty desktop command')
    # Picker-generated bridge commands refer to /app, which the host cannot see.
    if len(args) == 4 and args[:3] == ['python3', INTERNAL_APP_HELPER, 'launch']:
        return [sys.executable, *args[1:]]
    if args == ['python3', str(BASE / 'portal_screenshot.py')]:
        return [sys.executable, args[1]]
    # Media control uses bundled playerctl and our filtered MPRIS bus access.
    # Do not treat an arbitrary compound shell command as a playerctl invocation.
    compound = shell and any(token in command for token in (';', '|', '&', '\n', '`', '$', '>', '<'))
    if args[0] == 'playerctl' and not compound:
        return ['/app/bin/playerctl', *args[1:]]
    if args == ['loginctl', 'lock-session']:
        return ['gdbus', 'call', '--session', '--dest', 'org.freedesktop.ScreenSaver',
                '--object-path', '/ScreenSaver', '--method', 'org.freedesktop.ScreenSaver.Lock']
    if shell and command.strip() == CALCULATOR_PRESET:
        args, compound = ['kcalc'], False
    if args[0] in DESKTOP_IDS and not compound:
        if inventory is None:
            from bridge.host_applications import applications
            inventory = applications()
        by_id = {app['id']: app for app in inventory}
        for desktop_id in DESKTOP_IDS[args[0]]:
            if desktop_id in by_id:
                return ['flatpak-spawn', '--host', 'gio', 'launch', by_id[desktop_id]['path'], *args[1:]]
        raise ValueError('No installed application for ' + args[0] + '; choose an application in Settings')
    # Shell syntax remains available only for the daemon's explicit shell actions;
    # the radial menu retains its existing argv-based command semantics.
    return ['flatpak-spawn', '--host', 'sh', '-c', command] if shell else ['flatpak-spawn', '--host', *args]


def main():
    if sys.argv[1:] == ['--emoji']:
        argv = ['flatpak-spawn', '--host', 'sh', '-c',
                'if command -v plasma-emojier >/dev/null; then exec plasma-emojier; '
                'elif command -v gnome-characters >/dev/null; then exec gnome-characters; '
                'elif command -v ibus >/dev/null; then exec ibus emoji; '
                'else exec xdg-open https://emojipedia.org; fi']
    elif len(sys.argv) == 3 and sys.argv[1] in ('--exec', '--shell'):
        argv = plan(sys.argv[2], shell=sys.argv[1] == '--shell')
    else:
        raise ValueError('Expected --exec COMMAND, --shell COMMAND or --emoji')
    os.execvp(argv[0], argv)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print('Desktop action failed: ' + str(error), file=sys.stderr)
        sys.exit(1)
