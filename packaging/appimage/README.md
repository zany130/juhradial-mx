# Diagnostic AppImage (x86_64)

This packages an explicitly supplied native Rust daemon, plus the current
Python settings and overlay code, Python 3.13, Qt 6.10 and their dependencies.
It runs directly on the desktop without Flatpak or a host daemon service.
Flatpak's KDE runtime is used only as a build input, not a runtime dependency.

## Build

This branch does not depend on the `flatpak` branch or its launcher/manifest.
Build the native daemon from this checkout (`cargo build --release --locked
--manifest-path daemon/Cargo.toml`) in a compatible development environment.
Provide a matching KDE 6.10/Python 3.13 dependency sysroot and a site-packages
directory containing PyQt6, PyGObject, pycairo, cryptography and their dependencies.
The recovered assembler does not provision these inputs; its original prepared
dependency directory can be reused. A dependency sysroot is a build input only.
With `patchelf`, `readelf` and `appimagetool` available, run from the repository root:

```sh
python3 packaging/appimage/build-appdir.py \
  --runtime /path/to/org.kde.Platform/6.10/files \
  --python-packages /path/to/python3.13/site-packages \
  --daemon daemon/target/release/juhradiald \
  --appdir /path/to/JuhRadialMX.AppDir \
  --patchelf /path/to/patchelf
ARCH=x86_64 appimagetool /absolute/path/to/JuhRadialMX.AppDir /absolute/path/to/JuhRadialMX.AppImage
```

The AppDir builder refuses to overwrite an unrecognized directory. It bundles
the needed ELF dependency closure and patches relative RUNPATHs, instead of
exporting its libraries via `LD_LIBRARY_PATH` to host programs. Qt plugins/QML
and GI typelibs are resolved inside the bundle. Internal settings launches use
the bundled interpreter; ordinary host commands retain the host Python PATH.
Host glibc, fontconfig (to match host font rules), and graphics-driver
interfaces/drivers are intentionally not bundled.

The current build targets Bazzite 45 and references GLIBC 2.42 symbols.
It is not compatible with older glibc systems and is not certified across distributions.
Use an appropriately old build sysroot for a broadly portable release.
`appimagetool` may download its runtime; pin the tool and runtime for release builds.

## Usage

```sh
./JuhRadialMX.AppImage
./JuhRadialMX.AppImage --background
./JuhRadialMX.AppImage --restart-daemon
./JuhRadialMX.AppImage --restart-overlay
./JuhRadialMX.AppImage --quit
```

Stop the Flatpak version first: both use the same D-Bus names. The launcher
refuses to start if a different daemon/overlay already owns those names.
`--quit` affects only this AppImage's supervisor, not a running Flatpak.

Configuration uses the native XDG location, normally `~/.config/juhradial`,
which is separate from the Flatpak's `~/.var/app/org.juhlabs.JuhRadialMX/config`.
No configuration is automatically copied from the Flatpak. Compare equivalent
settings when diagnosing a feature. For disposable tests, set `XDG_CONFIG_HOME`
to a test directory; host programs launched by those tests inherit that setting.

Startup is off by default and no login entry is automatically installed. No udev
rules or system services are installed. Existing device ACLs still determine
HID++/input/uinput access; an AppImage cannot grant permissions by itself.

`--python` runs the bundled Python for diagnostics, e.g.:

```sh
./JuhRadialMX.AppImage --python -c 'import os; print(os.path.exists("/.flatpak-info"))'
```

This should print `False`. The AppImage is unsandboxed and can use host commands,
files, networking and D-Bus services available to your account. The radial
overlay still uses XWayland on KDE; packaging does not change that design.

XDG configuration-path fixes are also present independently on the Flatpak
branch; they are shared application fixes, not a dependency between branches.

## Recovery validation (2026-11-28)

Recovered independently on upstream `b6fb174` (0.4.5-beta.7). The native daemon
was built from this branch; the assembler copied application sources from this
branch and used only third-party Python packages from the prepared dependency
sysroot. No Flatpak launcher or Flatpak application payload was reused.

Assembly resolved 446 ELF files. AppImage packaging succeeded; the actual
AppImage imported Python/Qt and reported no Flatpak environment. All 14 QML
smoke targets instantiated (the harness still emits image/teardown warnings).
The daemon reported version 0.4.5-beta.7. This recovered build has not had a new
live mouse, autostart, or cross-computer Flow test. It was not installed and the
running Flatpak was not interrupted.
