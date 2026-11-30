# Combined packaging branch

`integration/all-packages` combines these reviewed inputs without changing the
individual packaging branches or upstream pull requests:

- AppImage: fork `appimage`, `0d5775d`.
- Homebrew: fork `homebrew`, `6fce252`.
- Flatpak: upstream PR #215, `c0fa029`, from Harsh Bhanushali. Its KDE 6.11 /
  PyQt BaseApp manifest, dependency inputs, build workflow and host-setup script
  supersede the earlier fork Flatpak build setup. Original commit credit is kept.
- XDG and desktop integration: upstream PR #221, `6c03422`.

## Reconciliation

All formats use the validated shared XDG paths and native interpreter selection.
Flatpak keeps restricted in-sandbox command execution and Background-portal
startup. AppImage keeps its stable launcher, supervised restarts and explicit
upgrade handoff. Homebrew keeps its systemd user-service wrapper and opt-in
startup, selected with `JUHRADIAL_HOMEBREW=1` in its installed wrappers.

Files uses PR #221's FileManager1.ShowFolders implementation. The Flatpak
manifest adds only that scoped D-Bus permission for this action; it does not add
host-command or filesystem access. The earlier directory-chooser utility is
retained separately as `overlay/portal_choose_folder.py`. Custom commands remain
unchanged, and sandbox errors do not fall through to native launchers.

The Homebrew formula is revision 5, pinned to an immutable source commit of this
combined tree. The old inline Rust patch and redundant installation-time source
rewrites are removed: those fixes are already in the merged source. Future source
updates must refresh the formula URL/checksum and revision; moving a branch alone
does not change the installed source payload.

All three packaging workflows run on this integration branch. No existing
application, service, device permission or host setup is changed by creating it.
The Flatpak host-setup script is included from PR #215 but was not executed.

## Local verification

- 129 targeted Python regression tests passed; four private-bus-only tests were
  skipped there and exercised separately below.
- 11 file-manager, screenshot, chooser and Background-portal protocol tests
  passed on a private bus. Test services now release their names between suites.
- Eight package-matrix tests passed for startup defaults and daemon-restart
  ownership across native, Flatpak, AppImage and Homebrew contexts.
- Two Rust XDG tests passed, compiling the merged daemon.
- All 195 registry crate checksums in the Flatpak inputs match Cargo.lock.
- Packaging workflow validation, shell checks and formula syntax/checksum checks
  passed. Full combined package builds are delegated to the branch CI runs;
  previous individual-branch build results are not proof of this merged build.

Live mouse behavior, login startup, compositor integration and two-computer Flow
remain manual validation steps for the combined packages.
