# Native Homebrew development tap (Linux)

This integration branch combines the AppImage, Homebrew, Flatpak PR #215 and
XDG/desktop PR #221 work. See ../INTEGRATION.md for reconciliation and tests. It is a **formula**, not an installer wrapper
or binary application bundle. Revision 5 builds the checksummed merged
source commit `3c6232f93014a05c3f1407120c930fda68993ec2` from the fork, using its Cargo lockfile. The GUI/overlay are installed from that same
source. No files are installed into `/usr`, `/etc`, or the boot image.

## Development installation

Use an existing Homebrew installation. Clone this branch, then register the
checkout as a local development tap (the tap name is used by helper dependencies):

```sh
git clone --branch integration/all-packages https://github.com/zany130/juhradial-mx.git juhradial-homebrew
brew tap --custom-remote zany130/juhradial-dev "$PWD/juhradial-homebrew"
brew install zany130/juhradial-dev/juhradial-mx
brew test zany130/juhradial-dev/juhradial-mx
```

The registered tap is a separate clone: after committing
local changes, update it with `git -C "$(brew --repo zany130/juhradial-dev)" pull
--ff-only`. Do not change branches in an in-use tap. A future standalone
`homebrew-juhradial` repository should carry these formulae and support files;
change dependency tap names together when promoting it.

Installation does not start services, register a login entry, grant device
permissions or modify your configuration. Stop other JuhRadial installations
before running this one; they share the same D-Bus names and physical mouse.

```sh
juhradial-python "$(brew --prefix juhradial-mx)/libexec/share/juhradial/homebrew/check-runtime.py"
juhradial-mx             # radial overlay only; daemon is managed by systemd
juhradial-settings       # Qt settings
juhradial-mx status      # upstream diagnostic CLI
juhradial-mx doctor
```

Qt/Python are resolved from the installed formula, even when Plasma does not
include Homebrew in PATH. Custom commands still execute natively as your user.
Homebrew tools precede host command paths; host desktop applications remain
available. No separate D-Bus daemon is started: all components connect to your
existing session bus, KWin, Wayland and XWayland.

## Desktop menu and login

```sh
juhradial-desktop install
```

This opt-in command registers one visible Homebrew settings entry in
`$XDG_DATA_HOME/applications` (default `~/.local/share/applications`). It removes the old overlay menu link only when it belongs to this tap. The
overlay desktop file is hidden from menus; its launcher remains available for
login startup and terminal use. It refuses
to overwrite unrelated files and uses stable `opt` paths for upgrades. The
settings entry keeps its canonical desktop-file ID so KDE portals can identify
the application; a pre-existing user entry of that name must be reviewed first. Icons use
absolute Homebrew paths, so no global icon cache update is necessary. If Plasma
does not notice the new entries immediately, refresh its application cache or
log in again. Remove registration before uninstalling:

```sh
juhradial-desktop remove
```

The daemon is managed exclusively by the upstream systemd user unit. Neither
menu entries nor the overlay launcher spawn it directly. For a temporary test,
use `brew services run zany130/juhradial-dev/juhradial-mx`. For persistent startup:

```sh
brew services start zany130/juhradial-dev/juhradial-mx
brew services restart zany130/juhradial-dev/juhradial-mx
brew services stop zany130/juhradial-dev/juhradial-mx
journalctl --user -u juhradialmx-daemon.service
```

Never use `sudo brew services`. The unit is named `juhradialmx-daemon.service`
so the GUI's restart action continues to work. An existing native service of the
same name must be inspected before enabling this one; do not overwrite it.
The unit retains upstream ordering/resource limits and does not pull in the
graphical-session target. KWin script files remain visible in the normal `/tmp`.

Settings → Start at Login runs `brew services start`, which enables the daemon
for the next login, and writes the separate overlay autostart entry. The overlay
launcher itself does not start or enable the service. Stopping the daemon
service does not close the overlay or settings.
Do not enable both the old package and Homebrew at login. New configurations
start with login startup off; existing configurations are preserved.

The daemon wrapper starts an input helper with a private mode-0600 socket under
`$XDG_RUNTIME_DIR`, and reaps its children on shutdown. It refuses duplicate
Homebrew sessions or a daemon already owning the bus name. No global ydotool
service or world-writable socket is installed. With unavailable uinput access,
HID++ controls can still work but synthetic keyboard/mouse actions may fail.
If the daemon dies from a signal, the wrapper cleans up its helper and socket,
then preserves that signal termination so `Restart=on-abnormal` can restart the
service. An ordinary service stop still exits cleanly without a restart.

Qt, GTK, overlay, Flow and Rust profiles now agree on absolute XDG base paths;
empty and relative XDG values use the standard defaults. Existing configuration
is not moved. Keep the GUI and user-service environment consistent when choosing
custom XDG paths. The source pin includes PR #221 screenshot/file-manager changes and the
package-aware startup paths; Flatpak restrictions apply only inside Flatpak.

## Troubleshooting login startup

Homebrew startup has two independent parts: the daemon's systemd user service
and the overlay's desktop autostart entry. A saved `app.start_at_login: true` is
not proof that either registration still exists. Removing another package or its
shared startup entry can leave the setting enabled with nothing to start.

With other JuhRadial installations stopped, open Homebrew Settings and enable
**Start at Login**, or use **Repair** when it is already enabled. That writes
the overlay entry and runs `brew services start zany130/juhradial-dev/juhradial-mx`,
then `systemctl --user enable juhradialmx-daemon.service`. Homebrew does not
enable a service that is already running, so the systemctl step is required. Turning Start at Login off removes the overlay entry and disables that
service without stopping a daemon that is already running.

Read-only checks:

```sh
systemctl --user is-enabled juhradialmx-daemon.service
systemctl --user is-active juhradialmx-daemon.service
cat "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/juhradial-mx.desktop"
```

Expect `enabled` and an `Exec` pointing to the Homebrew `opt` launcher. `brew
services run` is temporary and does not enable future login startup. Close and
relaunch overlay/settings after an upgrade. AppImage and Homebrew share the native
configuration and autostart entry; Flatpak uses its own configuration and portal
startup. Do not enable more than one format at login.

## Hardware access on Bazzite

An unprivileged Homebrew package cannot grant itself access to Linux devices.
Inspect permissions first; existing Bazzite rules may already suffice. HID++
uses hidraw, gesture events use input event devices, and synthesized input uses
uinput. XWayland is a desktop prerequisite for the current Qt overlay.

Reference upstream rules are installed under
`$(brew --prefix juhradial-mx)/share/juhradial-mx/udev`. They are **not activated**.
A system administrator may separately review/install:

- `70-juhradialmx-uaccess.rules`: active-seat access to Logitech USB/Bluetooth
  hidraw and input devices, before systemd-logind processes seat ACLs.
- `60-ydotool-uinput.rules`: active-seat uinput access. This permits input
  injection and deserves explicit review; it is not device-specific.

Any copy to `/etc/udev/rules.d`, rule reload or module setup is a separate host
administration action. No RPM layering is needed just to place a reviewed rule
in `/etc`, but no such change is performed by this formula. Reconnection or a
new login may be needed after changing rules. Avoid `chmod 666`, running the
app as root, or granting the entire `input` group merely to make a test pass.
Generic non-Logitech mice and global macro recording may need broader device
access than the supplied Logitech rules; this limitation is deliberate.

## Dependency architecture

Verified against actual Homebrew metadata, not Fedora package names:

- Homebrew `pyqt` supplies Qt6 Python bindings; `qtdeclarative`, `qtsvg` and
  `qtwayland` supply QML/SVG/Wayland functionality. The full PyQt formula has a
  large dependency tree, including QtWebEngine and multimedia. Reusing it avoids
  maintaining another PyQt build but increases download/disk costs.
- Python 3.15, PyGObject, pycairo, cryptography, GTK4 and libadwaita are supplied
  by Homebrew. A private virtualenv excludes user site-packages and links only
  the Python bindings from declared Homebrew dependencies.
- Requests, Zeroconf and their missing Python runtime dependencies are declared
  as checksummed resources. Pure Python wheels also pin setuptools, poetry-core
  and Cython. Resource installation disables build isolation and package-index
  access, so Zeroconf builds in its supported pure-Python mode using those
  declared backends. Homebrew dependency versions still follow the tap/core
  state; this is not a claim of bit-for-bit reproducible bottles.
- Homebrew/core lacked `ydotool`, `playerctl` and `gtk4-layer-shell` during this
  audit. This tap supplies small independent source formulae rather than copying
  host binaries or vendoring their libraries into the application.
- PulseAudio's client tools can talk to Plasma/PipeWire's compatible server;
  installing them does not start a second audio server. wl-clipboard/xclip,
  xdotool, libnotify and MPRIS provide native desktop helpers.
- The compositor, session bus, logind, graphics drivers and kernel devices are
  intentionally provided by the user's desktop. Dependency isolation does not
  mean replacing those desktop services with Homebrew instances.

Upstream's current KWin integration generates its scripts at runtime; this
revision has no separate `kwin-script` npm project to build. No Node dependency
or silently ignored optional npm build is introduced.

## Upgrades, removal and troubleshooting

```sh
# For this local development tap, pull the source checkout first.
# git -C /path/to/juhradial-homebrew pull --ff-only
brew update
brew upgrade zany130/juhradial-dev/juhradial-mx
brew services restart zany130/juhradial-dev/juhradial-mx
```

Close/relaunch the GUI and overlay after upgrading. A source update requires
updating the immutable revision/version/hash and retesting the formula. Homebrew
manages dependency upgrades; Qt/Python ABI upgrades require rebuilding this
formula. The application's release checker does not install updates; use brew,
not upstream's curl installer, to update this installation.

```sh
# Turn off Settings -> Start at Login first, if enabled.
juhradial-desktop remove
brew services stop zany130/juhradial-dev/juhradial-mx
brew uninstall zany130/juhradial-dev/juhradial-mx
```

Do not use `brew autoremove` blindly on a shared Homebrew installation. User
configuration under `~/.config/juhradial` and Flow data are deliberately retained.
Device rules that an administrator installed separately also require a separate,
reviewed removal. The tap's helper formulae may be shared by other applications.

For missing modules, run the runtime checker and inspect `brew linkage --test`.
For missing mouse events, inspect `juhradial-mx doctor` and device ACLs; installing
more Python packages will not fix device permissions. For graphics problems,
compare Qt's Wayland and xcb backends; do not export a global `LD_LIBRARY_PATH`
or borrow another installation's Qt plugin directory. For duplicate services,
inspect `brew services list`, `systemctl --user cat juhradialmx-daemon.service`
and the session D-Bus owners before changing anything.

See [validation results and limitations](VALIDATION.md) for the executed checks.

## Contribution and maintenance

A dedicated third-party tap is the practical starting point. The current
upstream version is a beta, depends on desktop/hardware integration, and needs
small installed-path adaptations. Homebrew/core's stable-release, dependency
scope and no-downstream-patches requirements need further work; passing a local
audit is not acceptance. Do not sacrifice functionality just to remove these
limitations from the description.

This work was AI-assisted with Codex. A human contributor must review it and
disclose AI assistance and validation in any Homebrew contribution, retain human
authorship, and answer maintainer questions personally, per Homebrew's current
contribution policy. No upstream or Homebrew PR is opened automatically.

References: [formula conventions](https://docs.brew.sh/Formula-Cookbook),
[Python resources](https://docs.brew.sh/Language-Specific-Formulae),
[acceptance policy](https://docs.brew.sh/Acceptable-Formulae),
[AI policy](https://docs.brew.sh/Responsible-AI-Usage).

## Packaging locks and CI

Runtime support files are individually SHA-256 checked against the formula
before installation. After intentionally editing one, bump the formula revision
and run `python3 packaging/homebrew/lock-support.py`; CI checks the lock with
`--check`. The shared `packaging/native_input.py` must stay identical across
native packaging branches. The managed socket is now
`$XDG_RUNTIME_DIR/juhradial-homebrew/input.sock`. Only a stale socket at that
private path is recovered; live and custom endpoints are not deleted.

The packaging workflow builds, tests, audits and checks linkage, exercises
private-bus lifecycle tests, then bottles and reinstalls without starting a live
service. Running the workflow remotely requires publishing these local changes.
