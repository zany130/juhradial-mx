# Linux Homebrew validation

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
