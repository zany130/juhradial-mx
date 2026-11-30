"""Opt-in desktop registration. Never replace another application's files."""
import argparse
import os
from pathlib import Path


def register(share, action):
    value = os.environ.get('XDG_DATA_HOME', '')
    data = Path(value) if value and Path(value).is_absolute() else Path.home() / '.local/share'
    directory = data / 'applications'
    for source_name in ('juhradial-mx.desktop', 'org.kde.juhradialmx.settings.desktop'):
        source = share / 'applications' / source_name
        # Qt's desktop-file ID must resolve in the host portal's application registry.
        name = source_name if source_name.startswith('org.kde.') else source.stem + '-homebrew.desktop'
        target = directory / name
        ours = target.is_symlink() and target.readlink() == source
        if action == 'remove' or source_name == 'juhradial-mx.desktop':
            if ours:
                target.unlink()
            continue
        if ours:
            continue
        if target.exists() or target.is_symlink():
            raise SystemExit(f'Refusing to replace {target}')
        directory.mkdir(parents=True, exist_ok=True)
        target.symlink_to(source)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('share', type=Path)
    parser.add_argument('action', choices=('install', 'remove'))
    args = parser.parse_args()
    register(args.share, args.action)
