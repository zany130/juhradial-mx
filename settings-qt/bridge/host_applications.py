"""Flatpak application picker and desktop-entry launcher.

Only the Flatpak uses this bridge. Host GLib's gio launches desktop files so
Exec quoting, field codes and D-Bus activation remain the desktop's job.
"""
import configparser
import json
import locale
import os
import shlex
import subprocess
import sys

# Run by the host shell, with its environment (not sandbox XDG_DATA_DIRS).
# NUL-delimited records preserve whitespace and shell metacharacters in paths.
INVENTORY = r'''
printf '%s\0' "${XDG_CURRENT_DESKTOP:-}"
{ printf '%s\n' "${XDG_DATA_HOME:-$HOME/.local/share}"
  printf '%s' "${XDG_DATA_DIRS:-/usr/local/share:/usr/share}" | tr ':' '\n'
  printf '\n%s\n%s\n' "$HOME/.local/share/flatpak/exports/share" /var/lib/flatpak/exports/share
} | while IFS= read -r root; do
  [ -d "$root/applications" ] || continue
  find -L "$root/applications" -type f -name '*.desktop' -exec sh -c '
    root=$1; shift
    for path do
      [ -r "$path" ] || continue
      printf "%s\0%s\0" "$root" "$path"
      cat -- "$path"
      printf "\0"
    done
  ' sh "$root/applications" {} +
done
'''
HELPER = '/app/share/juhradial/settings-qt/bridge/host_applications.py'


def host(*args, capture=True, **kwargs):
    return subprocess.run(['flatpak-spawn', '--host', *args], check=True,
                          stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                          stderr=subprocess.PIPE if capture else subprocess.DEVNULL,
                          timeout=15, **kwargs)


def parse_inventory(data):
    records = data.decode('utf-8', errors='replace').split('\0')
    desktops = set(records[0].split(':'))
    seen, apps = set(), []
    language = (locale.getlocale()[0] or '').split('.')[0]
    for i in range(1, len(records) - 2, 3):
        root, path, content = records[i:i + 3]
        if not path.startswith(root + '/'):
            continue
        app_id = path[len(root) + 1:].replace('/', '-')
        if app_id in seen:
            continue
        seen.add(app_id)  # A user's Hidden entry masks system entries too.
        parser = configparser.ConfigParser(interpolation=None, strict=False)
        parser.optionxform = str
        try:
            parser.read_string(content)
            entry = parser['Desktop Entry']
            if entry.get('Type') != 'Application':
                continue
            if any(entry.get(key, '').lower() == 'true'
                   for key in ('Hidden', 'NoDisplay', 'Terminal')):
                continue
            only = set(filter(None, entry.get('OnlyShowIn', '').split(';')))
            exclude = set(filter(None, entry.get('NotShowIn', '').split(';')))
            if (only and not desktops.intersection(only)) or desktops.intersection(exclude):
                continue
            if not entry.get('Exec') and entry.get('DBusActivatable', '').lower() != 'true':
                continue
            name = (entry.get('Name[' + language + ']') or
                    entry.get('Name[' + language.split('_')[0] + ']') or entry.get('Name'))
            if not name:
                continue
            apps.append(dict(id=app_id, name=name, path=path,
                             icon=entry.get('Icon', ''), description=entry.get('Comment', ''),
                             command=shlex.join(['python3', HELPER, 'launch', app_id])))
        except (configparser.Error, KeyError):
            continue
    return sorted(apps, key=lambda app: app['name'].casefold())


def applications():
    return parse_inventory(host('sh', '-c', INVENTORY).stdout)


def launch(app_id):
    # Resolve afresh: never execute a stale cached Exec string or accept a path
    # from action configuration as a desktop entry to execute.
    app = next((a for a in applications() if a['id'] == app_id), None)
    if app is None:
        raise ValueError('Application is no longer available: ' + app_id)
    host('gio', 'launch', app['path'], capture=False)


if __name__ == '__main__':
    try:
        if len(sys.argv) == 3 and sys.argv[1] == 'launch':
            launch(sys.argv[2])
        elif sys.argv[1:] == ['list']:
            print(json.dumps(applications(), ensure_ascii=False))
        else:
            raise ValueError('Expected list or launch DESKTOP_ID')
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print('Host application access failed: ' + str(error), file=sys.stderr)
        sys.exit(1)
