# Flatpak

`packaging/org.juhlabs.JuhRadialMX.yaml` builds JuhRadial MX as a Flatpak from this source tree. It is meant for [Flatpark](https://flatpark.org/) or a repository hosted by the project, not for Flathub (see the last section).

The Flatpak ships the application. It cannot grant itself access to the mouse, so there is a one-time host step (below).

## Credits

The desktop-integration side is [zany130](https://github.com/zany130)'s work from [zany130/juhradial-mx@flatpak](https://github.com/zany130/juhradial-mx/tree/flatpak), kept with its original commits: the portal helpers for the file manager and screenshots, the `juhradial-run-command` mapping, login startup through the Background portal, the Python supervisor, the XDG config paths, the bundled `wl-clipboard`/`playerctl`/`xdotool`, and the tests under `tests/test_flatpak_*.py`. The build setup (KDE 6.11 and the PyQt BaseApp, aarch64, the CI workflow, the host setup script, the permission notes) was added on top.

## What the Flatpak can and cannot do

| | |
|---|---|
| Bundled | the daemon (`juhradiald`), the Qt overlay (the radial menu), the Qt Settings app, a private `ydotoold`, `wl-clipboard`, `playerctl`, `xdotool`, PyQt6 (from the BaseApp), `cryptography`, `requests` and `zeroconf` (Flow) |
| Not bundled | the GTK Settings fallback and the niri layer-shell host (both need GTK 4 and libadwaita, which the KDE runtime does not ship) |
| Cannot do from inside the sandbox | install udev rules, load the `uinput` module, add you to a group |
| Needs the host | udev rules for `/dev/hidraw*` and `/dev/uinput` (`host-setup.sh`), a Wayland or X11 session |
| Not covered | the systemd user unit, the Hyprland window rules and the GNOME extension that `install.sh` handles |

`QtQuick.VectorImage` is missing from the PyQt6 base app's Qt; the Settings app has a stand-in for it (spot illustrations only).

Behaviour that depends on the host compositor is unchanged: KWin scripting, GNOME's cursor helper and Hyprland window rules all live on the host.

### Desktop actions without leaving the sandbox

By default the application does not invoke `flatpak-spawn --host` and has no
`org.freedesktop.Flatpak` permission for arbitrary host commands. The optional
override below changes that security model.

- Screenshots use the Screenshot portal. "Files" opens the desktop file manager through `org.freedesktop.FileManager1.ShowFolders`, following PR #221. This grants no home/filesystem access or arbitrary host execution. The older chooser flow remains available as the explicitly named `portal_choose_folder.py` helper.
- Login startup uses the Background portal; only the portal's confirmed answer changes the switch. It is off by default in the Flatpak.
- Volume actions send media keys through the bundled `ydotool`, lock uses the `org.freedesktop.ScreenSaver` D-Bus call, media controls use the bundled `playerctl`.
- Custom commands run inside the sandbox. By default, host programs (for example `hyprctl`, a calculator or an editor) are not reachable; the preset actions for them show a notification that says so. Commands saved by an earlier setup need to be reassigned.
- The supervisor (`juhradial-mx`) accepts `--background`, `--restart-daemon`, `--restart-overlay` and `--quit`, talks to its running instance over a private socket, and refuses to start when a native JuhRadial installation owns the D-Bus name. `status`, `doctor`, `dpi`, `host`, `keypad-page` and `reload` go to `settings-qt/bridge/ctl.py`.

## Optional host commands (not recommended)

**Granting host-command access weakens sandbox security and is not recommended.**
It allows this application, its plugins and any compromised code running inside it
to execute arbitrary programs as your desktop user outside the sandbox, with
access to that user's files and permissions. This is much broader than permission
to launch one chosen application. Prefer desktop shortcuts, links, or the native
AppImage/Homebrew packages if native application integration is required.

The picker checks host-command access whenever it opens. Without permission it
shows instructions; after granting access and restarting the Flatpak it lists
host desktop applications, including exported Flatpak applications. Selected
entries launch explicitly through `flatpak-spawn --host gio launch`, preserving
desktop-entry argument handling. The application never grants itself permission.
Discovery requires Python 3 and `gio` on the host; missing tools are reported.
Host-only icon files are not exposed; some applications may use a fallback icon.

From a host terminal, after closing this Flatpak:

```sh
flatpak override --user --talk-name=org.freedesktop.Flatpak org.juhlabs.JuhRadialMX
```

Restart the Flatpak and reopen **Pick an application**. You can also set a custom
command such as:

```sh
flatpak-spawn --host kcalc
```

The host program must be installed. Use the explicit `flatpak-spawn --host` prefix;
existing application presets and commands are not automatically converted to host
commands. This relies on `flatpak-spawn` being available in the runtime; permission
alone does not install tools. No filesystem override or unfiltered session bus is
needed for this mechanism.

To revoke host-command access without resetting unrelated overrides, close the app
and run this in a host terminal, then restart it:

```sh
flatpak override --user --no-talk-name=org.freedesktop.Flatpak org.juhlabs.JuhRadialMX
```

After restarting, the picker returns to its restricted state. Saved picker actions
will show a desktop notification explaining that host access is unavailable and
pointing back to the picker’s permission instructions. They never fall back to
sandbox execution. Reassign those actions if you intend to keep access disabled. See the official
[Flatpak command reference](https://docs.flatpak.org/en/latest/flatpak-command-reference.html)
for `flatpak-spawn --host` and `flatpak override`. The permissions below describe
the default package, without this optional override.

## Sandbox permissions

| Permission | Why |
|---|---|
| `--socket=wayland`, `--share=ipc`, `--device=dri` | overlay and Settings windows |
| `--socket=x11` | the overlay positions itself through XWayland. `--socket=fallback-x11` would not expose the X socket when Wayland is available, so the overlay would lose positioning. The Settings window runs natively on Wayland |
| `--device=all` | `/dev/hidraw*` (HID++), `/dev/input/event*`, `/dev/uinput` (ydotool). `--device=input` (newer Flatpak) only covers `/dev/input` and uinput, not hidraw, and there is no narrower hidraw permission, so the daemon cannot see the mouse without this. It only makes the nodes visible; the host's udev permissions still decide whether they can be opened |
| `--share=network` | Logitech Flow finds peers on the LAN and pairs with them over HTTP |
| `--own-name=org.kde.juhradialmx`, `--own-name=org.kde.juhradialmx.*` | the daemon's D-Bus name |
| `--talk-name=org.kde.KWin`, `org.kde.kglobalaccel`, `org.kde.plasmashell`, `org.freedesktop.Notifications`, `org.freedesktop.UPower`, `org.kde.StatusNotifierWatcher` | cursor position and window tracking through KWin scripts, global shortcuts, notifications, battery, tray |
| `--talk-name=org.freedesktop.FileManager1` | Opens the home folder in the desktop file manager (PR #221) |
| `--talk-name=org.freedesktop.ScreenSaver`, `--talk-name=org.mpris.MediaPlayer2.*` | the lock action and media controls |

Not requested: any `--filesystem`, `--socket=session-bus`, `--talk-name=org.freedesktop.Flatpak`, `flatpak-spawn`. KWin reads the script file the daemon writes from `$XDG_RUNTIME_DIR/app/org.juhlabs.JuhRadialMX`, which Flatpak already shares with the host at the same path; the supervisor points `TMPDIR` there.

KWin scripting, X11 and `--device=all` are powerful permissions. This is not a strong isolation boundary, only a packaging one.

The config lives in the sandbox (`~/.var/app/org.juhlabs.JuhRadialMX/config/juhradial`), not in `~/.config/juhradial`; the overlay, Settings and Flow all use the same XDG paths (`overlay/config_paths.py`).

## One-time host setup

The daemon needs read and write access to the mouse's hidraw node and to `/dev/uinput`. On the host, once:

```bash
sh "$(flatpak info --show-location org.juhlabs.JuhRadialMX)/files/share/juhradial/host-setup.sh"
```

From a source checkout: `sh packaging/flatpak/host-setup.sh` (add `--dry-run` to print the steps first). It installs `60-ydotool-uinput.rules`, `70-juhradialmx-uaccess.rules` and `99-juhradialmx.rules` into `/etc/udev/rules.d`, loads `uinput` now and at boot, reloads udev and adds you to the `input` group, the same as `install.sh`. Reconnect the mouse, or log out and in.

On image-based systems (Bazzite, Silverblue) `/etc/udev/rules.d` and `/etc/modules-load.d` are writable and survive updates; `usermod -aG input` may need the group entry copied from `/usr/lib/group` first, which `install.sh` handles and this script does not.

## Build and test

```bash
flatpak-builder --user --install-deps-from=flathub --force-clean \
    --install build packaging/org.juhlabs.JuhRadialMX.yaml
flatpak run org.juhlabs.JuhRadialMX                 # Settings, services in the background
flatpak run org.juhlabs.JuhRadialMX --background    # services only
flatpak run org.juhlabs.JuhRadialMX doctor          # status check
```

`.github/workflows/flatpak.yml` builds on every change to the manifest and runs smoke tests in the sandbox (the binaries start, the Python modules and the portal helpers import, the Settings Qt report runs, the host script finds its rules, the supervisor starts the daemon). It has no mouse, no uinput permission and no desktop session, so the overlay is not exercised there.

The portal and supervisor tests run on a private D-Bus session and need `JUH_TEST_PRIVATE_BUS=1` so they never talk to your desktop portal:

```bash
dbus-run-session -- env JUH_TEST_PRIVATE_BUS=1 python3 tests/test_flatpak_background.py
dbus-run-session -- env JUH_TEST_PRIVATE_BUS=1 python3 tests/test_flatpak_file_portals.py
dbus-run-session -- env JUH_TEST_PRIVATE_BUS=1 python3 tests/test_flatpak_desktop_bus.py
dbus-run-session -- env JUH_TEST_PRIVATE_BUS=1 python3 tests/test_flatpak_lifecycle.py
python3 tests/test_flatpak_commands.py
python3 tests/test_flow_xdg.py
python3 tests/test_overlay_config_paths.py
```

### Updating the Rust crates

`packaging/cargo-sources.json` has to match `daemon/Cargo.lock`; CI fails when it does not. Regenerate it after a dependency change:

```bash
git clone https://github.com/flatpak/flatpak-builder-tools
python3 flatpak-builder-tools/cargo/flatpak-cargo-generator.py daemon/Cargo.lock -o packaging/cargo-sources.json
```

### Building a release

The manifest builds the checkout it sits in (`type: dir`). A package repository can point the `dir` sources at a release tag with `type: git` and `tag:`/`commit:` instead.

## Testing status

- CI builds the Flatpak and smoke-tests the sandbox (see above), on x86_64.
- zany130 tested the daemon, the overlay and the KWin integration on Bazzite (KDE Plasma, Wayland) with `--socket=x11`, with an MX Master 2S and an MX 4, on their earlier KDE 6.10 build.
- Not tested: this exact merged build on real hardware or a real desktop, `host-setup.sh` outside `--dry-run`, aarch64 (in the manifest, not built), real Flow pairing between two computers, login autostart across a logout, the real screenshot and folder dialogs.

## Flathub

This is not a Flathub submission. The Flathub requirements prohibit AI-assisted manifests, and zany130's branch notes that its manifest was AI-assisted, so it is not eligible as it stands. Domain ownership, binary dependency policy (the Python wheels), permissions and desktop-specific functionality would also need review first.
