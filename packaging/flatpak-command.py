#!/usr/bin/python3
"""Sandbox actions, with explicit opt-in host commands and visible failures."""
import html
import os
from pathlib import Path
import shlex
import subprocess
import sys

BASE = Path('/app/share/juhradial')
UNAVAILABLE = {'kwrite', 'kcalc', 'gnome-calculator', 'qalculate-gtk', 'xcalc',
               'gnome-text-editor', 'gnome-characters', 'plasma-emojier',
               'cosmic-edit', 'ibus'}
CALCULATOR_PRESET = 'kcalc || gnome-calculator || qalculate-gtk || xcalc'
VOLUME_KEYS = {
    'pactl set-sink-volume @DEFAULT_SINK@ +5%': 115,
    'pactl set-sink-volume @DEFAULT_SINK@ -5%': 114,
    'pactl set-sink-mute @DEFAULT_SINK@ toggle': 113,
}


def plan(command, shell=False):
    args = shlex.split(command)
    if not args:
        raise ValueError('Empty command')
    if command.strip() == CALCULATOR_PRESET or args[0] in UNAVAILABLE:
        raise ValueError('This host application action is unavailable in the restricted Flatpak. Use a desktop shortcut instead.')
    if len(args) > 1 and args[1].endswith('/bridge/host_applications.py'):
        raise ValueError('This action was saved by the older host-access prototype. Reassign it to a supported action.')
    if command.strip() in VOLUME_KEYS:
        key = VOLUME_KEYS[command.strip()]
        return ['ydotool', 'key', f'{key}:1', f'{key}:0']
    if args == ['loginctl', 'lock-session']:
        return ['gdbus', 'call', '--session', '--dest', 'org.freedesktop.ScreenSaver',
                '--object-path', '/ScreenSaver', '--method', 'org.freedesktop.ScreenSaver.Lock']
    if args in (['spectacle'], ['flameshot', 'gui'], ['gnome-screenshot', '--interactive'], ['cosmic-screenshot']):
        return [sys.executable, str(BASE / 'portal_screenshot.py')]
    if args in (['dolphin'], ['nautilus'], ['cosmic-files']):
        return [sys.executable, str(BASE / 'portal_open_folder.py')]
    # Shell actions keep their syntax, but run entirely inside the sandbox.
    return ['sh', '-c', command] if shell else args



def require_host_access(command):
    """Saved picker actions must not disappear into a discarded stderr stream."""
    args = shlex.split(command)
    if not args or Path(args[0]).name != 'flatpak-spawn' or '--host' not in args[1:]:
        return
    try:
        result = subprocess.run(['flatpak-spawn', '--host', 'true'],
                                capture_output=True, timeout=3, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError('Host application access could not be checked. Open the application picker for help.') from error
    if result.returncode:
        raise ValueError(
            'This saved application action needs Flatpak host access, which is disabled or unavailable. '
            'Open Settings → Pick an application → Host commands and security for instructions, '
            'or choose another action. Enabling host access weakens sandbox security and is not recommended.')


def notify_error(message):
    """Use the shipped GI bindings, rather than depending on notify-send."""
    print('Desktop action failed: ' + message, file=sys.stderr)
    try:
        from gi.repository import Gio, GLib
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call_sync(
            'org.freedesktop.Notifications', '/org/freedesktop/Notifications',
            'org.freedesktop.Notifications', 'Notify',
            GLib.Variant('(susssasa{sv}i)', (
                'JuhRadial MX', 0, 'org.juhlabs.JuhRadialMX',
                'Application action could not run', html.escape(message), [],
                {'desktop-entry': GLib.Variant('s', 'org.juhlabs.JuhRadialMX')}, -1)),
            GLib.VariantType.new('(u)'), Gio.DBusCallFlags.NONE, 3000, None)
    except Exception as error:
        print('Could not display action notification: ' + str(error), file=sys.stderr)


def main():
    if sys.argv[1:] == ['--emoji']:
        raise ValueError('The desktop emoji application is unavailable in this Flatpak. Use your desktop emoji shortcut.')
    if len(sys.argv) != 3 or sys.argv[1] not in ('--exec', '--shell'):
        raise ValueError('Expected --exec COMMAND or --shell COMMAND')
    require_host_access(sys.argv[2])
    argv = plan(sys.argv[2], shell=sys.argv[1] == '--shell')
    os.execvp(argv[0], argv)


def run():
    try:
        main()
        return 0
    except (OSError, ValueError) as error:
        notify_error(str(error))
        return 1


if __name__ == '__main__':
    sys.exit(run())
