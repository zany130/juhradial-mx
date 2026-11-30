# Native AppImage (x86_64)

## Build from source

Run `packaging/appimage/build.sh /path/to/new-output` with Podman, or set
`CONTAINER_ENGINE=docker`. The output directory must not exist. Nothing is
installed on the host. The container mounts only the source (read-only) and
output; it receives no home, session bus, display or hardware devices.

The release build pins the Debian 12 base image by digest, distribution packages
by signed archive snapshot, and Rust, ydotool, appimagetool and the AppImage
runtime by SHA-256. Cargo uses the committed lockfile. Python/Qt dependencies
come from the same distribution snapshot; no prepared local sysroot is needed.
Package versions, input checksums and the source revision are recorded with the
artifact. SOURCE_DATE_EPOCH normalizes payload timestamps. This is a repeatable
locked-input build, not a claim of proven byte-identical output.

Every bundled ELF is checked against a maximum GLIBC requirement of 2.36.
The bundled Python 3.11/Qt 6.4 uses the application's existing compatibility
fallbacks for newer Qt effects. Host glibc, fontconfig and graphics interfaces
remain desktop prerequisites. The baseline check does not certify every Linux
desktop or GPU. GTK settings are not bundled; this image uses Qt settings.

The lower-level `build-appdir.py` still accepts an explicitly prepared KDE
sysroot for development. Release builds use `--layout debian` through the
container. Assembly publishes only a complete fresh AppDir and refuses existing
outputs. Relative RUNPATHs isolate libraries without exporting LD_LIBRARY_PATH
to commands launched by the user. The bundled interpreter is not placed ahead
of host Python in PATH.

## Running and upgrading

```
./JuhRadialMX.AppImage
./JuhRadialMX.AppImage --background
./JuhRadialMX.AppImage --doctor
./JuhRadialMX.AppImage --install-desktop
./New-JuhRadialMX.AppImage --upgrade --background
./JuhRadialMX.AppImage --restart-daemon
./JuhRadialMX.AppImage --restart-overlay
./JuhRadialMX.AppImage --quit
```

Registration is opt-in. It creates an owned stable launcher under
`$XDG_DATA_HOME/juhradial/appimage` and a settings desktop entry. Keep the image
at its chosen location. Upgrading waits for the previous supervisor and its
children to stop, switches the stable image symlink, and starts the new image.
It never deletes old image files. A different image launched without `--upgrade`
reports the conflict rather than silently controlling an old version. Foreign
desktop entries are preserved. Settings → Start at Login registers the same
stable launcher with a quoted path and `--background`.

Only one JuhRadial installation may own its desktop bus names. Stop other
installations yourself before switching packaging formats. `--quit` contacts
only the AppImage supervisor. No system service, udev rule or login entry is
installed automatically.

Configuration follows absolute XDG paths, normally `~/.config/juhradial`.
Invalid relative/empty values use defaults. Flatpak configuration is not copied.
This integration branch also includes PR #221 desktop file-manager/screenshot
helpers; package-specific behavior remains conditional on the runtime.

## Native commands and device access

The image bundles ydotool/ydotoold, playerctl, wl-clipboard, xclip, xdotool,
notify-send, pactl and dbus-send. Host applications/custom commands remain native.
The supervisor owns an unprivileged input helper and private mode-0600 socket
inside a mode-0700 runtime directory. It safely recovers only its own stale
socket; live, foreign, symlink and custom endpoints are preserved. Both native
packaging formats share this helper implementation.

Existing device ACLs determine hidraw/input/uinput access. `--doctor` reports
access and helper availability without opening devices or starting services.
Missing uinput access can disable synthetic input while HID++ features work.
No host RPM layering or privileged permission changes are performed. The image
is unsandboxed and the overlay still needs the desktop's XWayland support.

`--python` runs the bundled interpreter for diagnostics without starting the app.

## Regression checks

```
python3 tests/test_native_input.py
python3 tests/test_appimage_builder.py
python3 tests/test_appimage_packaging.py
cargo test --locked --manifest-path daemon/Cargo.toml --test xdg_paths
```

Packaging tests use fake processes and temporary sockets, never real devices.
They cover stale socket handling, clean staging, download checksums, the ABI
gate, desktop quoting, and old/new supervisor handoff. CI builds the image and
smoke-tests it in clean Debian 12 and Ubuntu 24.04 containers. These checks do
not substitute for real mouse, compositor, login, multi-computer Flow or GPU
validation on the produced image.

## Local validation (2026-11-30)

A complete 116 MiB AppImage built successfully in the pinned container. All 301
bundled ELF files passed the GLIBC 2.36 gate. The image passed Python imports,
all 14 QML page checks, settings round trips, daemon version and read-only
diagnostics in clean Debian 12 and Ubuntu 24.04 containers (fontconfig and
GL/EGL/OpenGL client libraries supplied as desktop prerequisites). QML smoke
emits existing harness image/teardown warnings but exits successfully.

52 targeted source tests passed in the Fedora development container with
temporary HOME/XDG roots and a private bus, including packaging lifecycle,
profiles, XDG/Flow paths and settings. No installed app or live device was
touched. New GitHub workflows have not run remotely; real mouse, login and
compositor behavior of this newly built image remain untested.

Flow uses the equivalent explicit raw-key serialization API so Debian 12's
cryptography 38 works without changing stored keys or the wire format. All 38
Flow protocol/bridge tests passed with this library in an isolated container,
as did generating/reloading an identity and deriving a Marconi key. The release
build repeats these checks against its bundled Python dependencies.
