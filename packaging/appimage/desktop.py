"""Opt-in AppImage registration with an owned stable launcher and atomic switch."""
import os
from pathlib import Path
import shlex
import tempfile


def data_home():
    value = os.environ.get('XDG_DATA_HOME', '')
    return Path(value) if Path(value).is_absolute() else Path.home() / '.local/share'


def exec_argument(value):
    """Quote one Desktop Entry Exec argument (including its string escaping)."""
    value = str(value)
    if any(c in value for c in '\n\r\x00'):
        raise ValueError('Desktop launcher paths cannot contain newlines or NUL')
    escaped = ''.join('\\' + c if c in '\\"`$' else c for c in value)
    return '"' + escaped.replace('\\', '\\\\').replace('%', '%%') + '"'


def stable_launcher():
    return data_home() / 'juhradial/appimage/launch'


def atomic_text(path, content, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(content)
            stream.flush()
            os.fchmod(stream.fileno(), mode)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def install(image):
    image = Path(image).resolve(strict=True)
    if not image.is_file() or not os.access(image, os.X_OK):
        raise ValueError('Select an executable AppImage')
    exec_argument(image)  # Validate before changing registration.
    launcher = stable_launcher()
    directory = launcher.parent
    marker = directory / '.juhradial-owned'
    if directory.exists() and (directory.is_symlink() or not marker.is_file()):
        raise RuntimeError('Refusing an unrecognized AppImage registration directory')
    desktop = data_home() / 'applications/org.kde.juhradialmx.settings.desktop'
    desktop_marker = 'X-JuhRadial-AppImage=true\n'
    if desktop.is_symlink() or (desktop.exists() and desktop_marker not in desktop.read_text()):
        raise RuntimeError('Refusing to replace another installation’s desktop entry')
    directory.mkdir(parents=True, exist_ok=True)
    marker.touch()
    # A link keeps releases outside the registration directory. No old image is deleted.
    with tempfile.TemporaryDirectory(dir=directory) as temporary:
        link = Path(temporary) / 'image'
        link.symlink_to(image)
        os.replace(link, directory / 'current.AppImage')
    atomic_text(launcher, '#!/bin/sh\nexec ' + shlex.quote(str(directory / 'current.AppImage')) + ' "$@"\n', 0o755)
    atomic_text(desktop, '[Desktop Entry]\nType=Application\nName=JuhRadial MX (AppImage)\n'
                + 'Exec=' + exec_argument(launcher) + '\nTerminal=false\nCategories=Utility;\n'
                + desktop_marker)
    return launcher
