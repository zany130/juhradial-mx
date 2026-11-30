"""Read-only package/device diagnostics; never start a daemon or inject input."""
import glob
import json
import os
from pathlib import Path
import platform

HELPERS = ('ydotool', 'ydotoold', 'playerctl', 'wl-copy', 'wl-paste', 'xclip',
           'xdotool', 'dbus-send', 'notify-send', 'pactl')


def report(root):
    return {
        'libc': platform.libc_ver(),
        'minimum_glibc': '2.36',
        'helpers': {name: os.access(root / 'usr/bin' / name, os.X_OK) for name in HELPERS},
        'uinput_writable': os.access('/dev/uinput', os.W_OK),
        'accessible_hidraw': [p for p in glob.glob('/dev/hidraw*') if os.access(p, os.R_OK | os.W_OK)],
        'accessible_input': [p for p in glob.glob('/dev/input/event*') if os.access(p, os.R_OK)],
        'session_bus_configured': bool(os.environ.get('DBUS_SESSION_BUS_ADDRESS')),
        'display_configured': bool(os.environ.get('DISPLAY')),
        'note': 'Permissions are inspected only. Review device ACLs separately; this command changes nothing.',
    }


if __name__ == '__main__':
    print(json.dumps(report(Path(os.environ['APPDIR'])), indent=2))
