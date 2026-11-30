#!/usr/bin/env python3
"""Assemble an unsandboxed diagnostic AppDir from an explicit dependency sysroot and native daemon.

The Flatpak runtime is a build input only. Neither Flatpak nor its runtime is
needed to run the AppImage. Host glibc and graphics drivers are intentionally
not bundled. Use appimagetool to turn the resulting directory into an AppImage.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import textwrap


def assemble(a, repo, out):
    version = getattr(a, 'python_version', '3.13')
    debian = getattr(a, 'layout', 'kde') == 'debian'
    qml_root = a.runtime / ('lib/x86_64-linux-gnu/qt6/qml' if debian else 'lib/qml')
    plugin_root = a.runtime / ('lib/x86_64-linux-gnu/qt6/plugins' if debian else 'lib/plugins')
    usr = out / 'usr'
    usr.mkdir(exist_ok=True)

    def copy(source, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, dest, dirs_exist_ok=True, symlinks=False,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'debug', '*.o', '*.a', 'objects-*'))
        else:
            shutil.copy2(source, dest, follow_symlinks=True)

    copy(repo / 'overlay', usr / 'share/juhradial')
    copy(repo / 'assets', usr / 'share/juhradial/assets')
    copy(repo / 'settings-qt', usr / 'share/juhradial/settings-qt')
    copy(repo / 'settings-qt/assets/wheels', usr / 'share/juhradial/assets/wheels')
    copy(a.runtime / f'lib/python{version}', usr / f'lib/python{version}')
    # Prefer the tested app's versions where the runtime has overlapping modules.
    copy(a.python_packages, usr / f'lib/python{version}/site-packages')
    # The wheel includes bindings for Qt modules absent from this runtime and unused
    # by JuhRadial (e.g. QtPdf). Keep only the bindings used by the application.
    pyqt = usr / f'lib/python{version}/site-packages/PyQt6'
    needed = {'QtCore', 'QtDBus', 'QtGui', 'QtNetwork', 'QtQml', 'QtQuick', 'QtSvg', 'QtWidgets', 'sip'}
    for binding in pyqt.glob('*.so'):
        if binding.name.split('.')[0] not in needed:
            binding.unlink()
    copy(a.runtime / f'bin/python{version}' , usr / f'bin/python{version}')
    (usr / 'bin/python3').unlink(missing_ok=True)
    (usr / 'bin/python3').symlink_to(f'python{version}')
    copy(a.daemon, usr / 'bin/juhradiald')
    # The daemon is an explicit native build input; GUI files were copied above.
    copy(repo / 'packaging/appimage/process-launcher.py', usr / 'share/juhradial/process-launcher.py')
    copy(repo / 'packaging/appimage/diagnostics.py', usr / 'share/juhradial/diagnostics.py')
    copy(repo / 'packaging/native_input.py', usr / 'share/juhradial/native_input.py')
    copy(repo / 'packaging/appimage/desktop.py', usr / f'lib/python{version}/site-packages/appimage_desktop.py')
    (usr / 'bin/qt.conf').write_text('[Paths]\nPrefix=..\nPlugins=lib/plugins\nQmlImports=lib/qml\n')
    helpers = ('ydotool', 'ydotoold', 'playerctl', 'wl-copy', 'wl-paste', 'xclip',
               'xdotool', 'dbus-send', 'notify-send', 'pactl') if debian else ()
    for name in helpers:
        copy(a.runtime / 'bin' / name, usr / 'bin' / name)
        launcher = out / 'launchers' / name
        launcher.parent.mkdir(exist_ok=True)
        launcher.write_text('#!/bin/sh\nexec "$APPDIR/usr/bin/' + name + '" "$@"\n')
        launcher.chmod(0o755)
    copy(repo / 'packaging/appimage/AppRun', out / 'AppRun')
    (out / 'AppRun').chmod(0o755)
    for name in ('juhradial-mx', 'juhradial-settings'):
        p = out / 'launchers' / name
        p.parent.mkdir(exist_ok=True)
        p.write_text('#!/bin/sh\nexec "$APPDIR/AppRun" "$@"\n')
        p.chmod(0o755)
    # Keep the distribution's complete Qt runtime tree, including QML plugins.
    copy(qml_root, usr / 'lib/qml')
    copy(plugin_root, usr / 'lib/plugins')
    qt = usr / f'lib/python{version}/site-packages/PyQt6/Qt6'
    qt.mkdir(exist_ok=True)
    for name, target in [('lib', '../../../../x86_64-linux-gnu'),
                         ('plugins', '../../../../plugins'), ('qml', '../../../../qml')]:
        p = qt / name
        if not p.exists() and not p.is_symlink():
            p.symlink_to(target)
    copy(a.runtime / ('lib/x86_64-linux-gnu/girepository-1.0'), usr / 'lib/girepository-1.0')
    (usr / f'lib/python{version}/site-packages/sitecustomize.py').unlink(missing_ok=True)
    (usr / f'lib/python{version}/sitecustomize.py').write_text(textwrap.dedent('''\
    from pathlib import Path
    import ctypes
    import sys
    # Replace Flatpak's /app-specific sitecustomize with process-local GI discovery.
    prefix = Path(sys.prefix)
    sys.path.insert(0, str(prefix / "lib" / ("python" + str(sys.version_info.major) + "." + str(sys.version_info.minor)) / "site-packages"))
    repository = ctypes.CDLL(str(prefix / "lib/x86_64-linux-gnu/libgirepository-1.0.so.1"))
    for function, directory in [("g_irepository_prepend_search_path", "lib/girepository-1.0"),
                                ("g_irepository_prepend_library_path", "lib/x86_64-linux-gnu")]:
        call = getattr(repository, function)
        call.argtypes = [ctypes.c_char_p]
        call.restype = None
        call(str(prefix / directory).encode())
    '''))
    copy(repo / 'assets/juhradial-mx.svg', out / 'juhradial-mx.svg')
    (out / '.DirIcon').unlink(missing_ok=True)
    (out / '.DirIcon').symlink_to('juhradial-mx.svg')
    (out / 'juhradial-mx.desktop').write_text(textwrap.dedent('''\
    [Desktop Entry]
    Type=Application
    Name=JuhRadial MX (AppImage)
    Exec=AppRun
    Icon=juhradial-mx
    Categories=Utility;
    Terminal=false
    '''))
    copy(repo / 'LICENSE', usr / 'share/licenses/juhradial-mx/LICENSE')
    license_dest = usr / 'share/licenses/runtime'
    for link in license_dest.rglob('*'):
        if link.is_symlink():
            link.unlink()
    shutil.copytree(a.runtime / ('share/doc' if debian else 'share/licenses'), license_dest, dirs_exist_ok=True, symlinks=True)
    for link in license_dest.rglob('*'):
        if link.is_symlink() and str(link.readlink()).startswith('/usr/share/licenses/'):
            target = license_dest / str(link.readlink()).removeprefix('/usr/share/licenses/')
            link.unlink()
            link.symlink_to(os.path.relpath(target, link.parent))

    # Resolve the entire ELF dependency closure, including optional Qt/QML plugins.
    # Keep host glibc, display-driver interfaces and actual graphics drivers outside.
    host = re.compile(r'^(ld-linux|lib(c|m|dl|pthread|rt|resolv|util|fontconfig)\.so|lib(EGL|GL|GLX|GLdispatch|OpenGL|GLESv[12]|gbm|drm.*|vulkan)\.so)')
    search = [a.runtime / 'lib/x86_64-linux-gnu', a.runtime / 'lib']
    index = {}
    for folder in search:
        for p in sorted(folder.rglob('*')):
            if p.is_file():
                index.setdefault(p.name, p)
    libdir = usr / 'lib/x86_64-linux-gnu'
    libdir.mkdir(parents=True, exist_ok=True)

    def elf(p):
        try:
            with p.open('rb') as stream:
                header = stream.read(18)
                return header[:4] == b'\x7fELF' and int.from_bytes(header[16:18], 'little') in (2, 3)
        except OSError:
            return False

    queue = [p for p in usr.rglob('*') if p.is_file() and not p.is_symlink() and elf(p)]
    seen, external = set(), set()
    while queue:
        p = queue.pop()
        if p in seen:
            continue
        seen.add(p)
        dynamic = subprocess.check_output(['readelf', '-d', str(p)], text=True)
        for name in re.findall(r'\(NEEDED\).*?\[(.*?)\]', dynamic):
            if host.match(name):
                external.add(name)
                continue
            dest = libdir / name
            if dest.exists():
                continue
            source = index.get(name)
            if source is None:
                raise SystemExit('Unresolved dependency: ' + name + ' required by ' + str(p))
            copy(source, dest)
            queue.append(dest)
        # Relative RUNPATH only; never export LD_LIBRARY_PATH to host programs.
        relative = os.path.relpath(libdir, p.parent)
        rpath = '$ORIGIN:$ORIGIN/' + relative
        p.chmod(p.stat().st_mode | 0o200)
        subprocess.run([a.patchelf, '--set-rpath', rpath, str(p)], check=True,
                       stdout=subprocess.DEVNULL)
    (usr / 'share/juhradial/appimage-build.txt').write_text(
        'Source commit: ' + (os.environ.get('JUHRADIAL_SOURCE_COMMIT') or subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True).strip())
        + '\nIncludes local AppImage packaging changes.\nHost libraries: ' + ', '.join(sorted(external)) + '\n')
    return len(seen)


def build_appdir(args, repo):
    # Never merge into an old payload: deleted modules and old SONAMEs must not
    # survive a rebuild. Only our newly allocated staging tree is cleaned up.
    destination = Path(os.path.abspath(args.appdir))
    if destination.exists() or destination.is_symlink():
        raise SystemExit('Refusing to overwrite an existing AppDir; choose a new output path')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.' + destination.name + '-',
                                     dir=destination.parent) as temporary:
        out = Path(temporary) / 'AppDir'
        out.mkdir()
        (out / '.juhradial-appdir').touch()
        count = assemble(args, repo, out)
        if destination.exists() or destination.is_symlink():
            raise SystemExit('AppDir destination appeared during assembly; leaving it untouched')
        out.rename(destination)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--layout', choices=('kde', 'debian'), default='kde')
    parser.add_argument('--python-version', default='3.13')
    parser.add_argument('--runtime', type=Path, required=True, help='KDE Platform files directory')
    parser.add_argument('--python-packages', type=Path, required=True, help='Matching Python 3.13 site-packages directory')
    parser.add_argument('--daemon', type=Path, required=True, help='Release daemon built from this checkout')
    parser.add_argument('--appdir', type=Path, required=True)
    parser.add_argument('--patchelf', required=True)
    args = parser.parse_args()
    count = build_appdir(args, Path(__file__).resolve().parents[2])
    print('Patched', count, 'ELF files; AppDir:', args.appdir.absolute())


if __name__ == '__main__':
    main()
