# Linux Homebrew validation

## Revision 4 development checks (2026-11-30)

- Five private-bus lifecycle tests and four shared socket-safety tests passed.
- Formula syntax, support checksum verification and workflow YAML parsing passed.
- All declared Python resources were downloaded and checksum-verified. In a
  project-local Python 3.15 virtualenv, pinned wheel resources installed with
  no dependency resolution and Zeroconf built/imported with SKIP_CYTHON=1,
  PIP_NO_INDEX=1 and build isolation disabled. No host packages were installed.
- CI now builds/tests/audits/checks linkage, bottles and reinstalls. This new
  workflow and a complete revision-4 Homebrew bottle have not run yet. Local
  Python resource verification does not substitute for that formula build.
- No current installed application, user service, desktop entry or device
  permission was changed. Earlier live results below remain version-specific.

## Revision 3 development checks (2026-11-29)

Local-only follow-up: preserves crash signals through the supervisor and pins
the formula to the published shared XDG source commit `ea773d5`, with the Rust
profile-path correction included as an inline patch. No installed package,
service, desktop registration or user preferences were changed for these checks.

- Five integration tests passed in the existing Fedora development container
  using fake daemon/helper processes and a private session bus. The new crash
  test observes SIGKILL termination of the wrapper after helper/socket cleanup;
  the existing test verifies a requested stop exits cleanly. No real mouse or
  input injector is started, and this does not simulate systemd itself.
- The formula source archive was downloaded, its SHA-256 recorded in the
  formula, and the inline Rust patch applied and compared with the shared fix.
  GNU patch accepted the inline patch in a dry-run check as well.
- 71 targeted tests passed against that extracted source with temporary HOME
  and XDG roots, a private bus and Qt's offscreen backend. They cover XDG,
  Flow paths, profiles, app discovery, settings startup/defaults and QML smoke.
  These run against source before the formula's installation-time adaptations.
- Two Rust XDG tests and `cargo clippy --all-targets` passed on the identical
  shared Rust source. Ruby syntax and `git diff --check` passed.
- Whole-daemon formatting checks report pre-existing differences in the same
  44 files on upstream master; unrelated formatting was left untouched.

Revision 3 has not been installed or upgraded on the desktop. A full Homebrew
build, formula audit, bottle build and live systemd restart test remain unrun
for this revision. The earlier installed-package results below apply only to
the revisions they identify.

## Earlier installed-package validation

Validated 2026-11-29 on Bazzite 45, KDE Wayland, with an MX Master 4 over a
Bolt receiver. Homebrew 7.0.15 supplied Python 3.15 and Qt 6.12. The formula
builds upstream b6fb1741577863e6ba53135c98224aaafe3df902 as 0.4.5-beta.7_1.
Only Formula/ and packaging/homebrew/ differ from that upstream base.

## Successful checks

- Source installation, revision upgrade, full application uninstall and clean
  source reinstall completed. Uninstall preserved existing user configuration
  (hash comparison); desktop registration was removed and restored explicitly.
- All four formula tests, strict audit, formula style and application linkage
  checks passed after the clean reinstall. The tap remained clean: installation
  copies support files rather than moving them out of the tap.
- Six daemon protocol tests, 14 QML smoke targets, two isolated integration
  tests and 38 Flow tests passed. Flow pairing also passed on localhost with
  temporary state, mocked discovery and no access to the real clipboard.
- Runtime imports resolved the declared brewed Python/Qt/GTK bindings. User
  Python packages and inherited plugin paths were excluded.
- Live native settings and overlay started. The daemon reported the MX Master 4,
  Bolt connection, 50% battery, 1000 DPI and enabled haptics. A haptic request
  was accepted. KWin tracking was active after startup/restart readiness.
- A user-service restart changed the daemon PID and reconnected to the mouse.
  Login service registration was verified, then stopped and removed. The input
  helper used a mode-0600 socket. Isolated tests covered duplicate-session
  rejection, child shutdown and socket cleanup.
- Application discovery returned 596 entries, including 221 Flatpak launch
  entries. This checks discovery, not launching every listed application.
  Canonical settings desktop registration removed the observed portal warning.
- With temporary HOME and a private bus, GUI login startup defaulted off,
  enabling it wrote the stable Homebrew opt launcher, and disabling removed it.

The native package and desktop entries remain installed. Its service is stopped
and not enabled. The original Flatpak was restored and is running. Stop that
installation before trying the native package; both use the same bus names.
No host udev rules, firewall, kernel settings or system services were changed.

## Limits and remaining checks

- No second computer was available: real LAN discovery, cross-machine Flow,
  clipboard synchronization and firewall behavior remain unverified.
- Physical button mappings, haptic sensation, Bluetooth, every profile/action,
  screenshots, manual GTK UI use and actual logout/login remain unverified.
  The daemon logged a failed/unsupported diversion warning for CID 0x00C4;
  investigate physical button behavior before calling hardware support complete.
- Existing device ACLs were sufficient on this machine. This does not prove a
  clean host has adequate permissions; reference rules are deliberately inactive.
- QML smoke checks passed with harness image/teardown warnings. They are not a
  substitute for exhaustive interactive GUI testing.
- Homebrew warns that this source-build platform is unsupported. The build
  succeeded here; other distributions/architectures need their own validation.
- A local bottle attempt was rejected because the installation was not built
  with --build-bottle. No bottle is supplied or claimed tested. The final clean
  reinstall was from source. Python build-backend downloads mean this is not
  an offline or bit-reproducible build.

Earlier build failures exposed CMake compatibility, launcher quoting and a
support-file move bug; these were fixed before the successful final checks.
This remains a third-party development tap, not an accepted Homebrew/core formula.

## Desktop startup cleanup (revision 2)

The revision-2 source upgrade and installed formula test passed. Four isolated
integration tests passed, including removal of only this tap's old menu link,
preservation of foreign entries, overlay/CLI argument routing without daemon
startup, and private-bus daemon lifecycle. Formula style passed. The installed
overlay desktop entry has NoDisplay=true; user registration retains only the
settings entry. The overlay launcher no longer starts a daemon: use the systemd
user service separately. No service or login-startup preferences were changed
for this update. Live hardware testing was not repeated for this launcher change.
