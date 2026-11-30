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

The AppDir builder always assembles in a fresh temporary sibling directory and
publishes the requested output only after successful assembly. It refuses every
existing output path, including a previously marked AppDir or a symlink. Use a
new output name for each build; old artifacts remain untouched and failed
assembly removes only its own temporary files. This prevents deleted modules or
old shared libraries from leaking into the next build. It bundles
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

XDG configuration-path fixes are shared with `feature/xdg-portals`, including
GTK settings, Flow, icon lookup and invalid-value handling. The daemon's profile
path now uses the same resolver as its configuration file. The supervisor passes
the validated configuration base to its children. No portal or Flatpak launcher
changes are required for these fixes.

## Isolated packaging checks

```sh
python3 tests/test_appimage_builder.py
cargo test --locked --manifest-path daemon/Cargo.toml --test xdg_paths
```

The staging tests cover complete publication, failure cleanup, pre-existing
payloads, symlinks and competing output creation. They do not build an AppImage
or establish cross-distribution compatibility. Fresh staging is only one part
of reproducibility: dependency provisioning, pinned build tools/runtime and a
lower glibc baseline remain release-build work.

Local follow-up validation (2026-11-29): 77 targeted Python tests passed in the
existing Fedora development container, with temporary HOME/XDG roots, a private
bus and Qt offscreen. This includes six staging/assembler tests, shared XDG and
Flow paths, application profiles, settings startup/defaults and QML smoke. The
assembler fixture checks generated Python syntax, desktop metadata and package
copy precedence without claiming to contain real Qt/ELF dependencies. Two Rust
XDG tests and all-target Clippy passed on the shared Rust source. Repository-wide
format checks find the same 44 pre-existing files on upstream master; new Rust
test formatting and diff whitespace checks passed.

No complete AppImage was rebuilt for this follow-up, and no installed app,
desktop service or device configuration was changed. The earlier artifact
validation below remains specific to that earlier build.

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
