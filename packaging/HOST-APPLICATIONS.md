# Host application actions in the Flatpak

The Qt picker uses `bridge/host_applications.py` only when `FLATPAK_ID` is set.
It reads host desktop entries using the host's XDG data directories, including
user and system Flatpak exports. User entries take precedence; hidden entries
mask system entries. Terminal and desktop-incompatible entries are omitted.

Selected actions retain the existing command schema, but the command invokes
the bundled bridge with a quoted desktop ID. At execution time the bridge
resolves the ID again and asks host `gio launch` to open that desktop file.
GLib handles Exec field codes and D-Bus activation. No desktop Exec text is
interpreted by the bridge. Removed applications fail rather than running a
stale command. Native/AppImage discovery and commands remain unchanged.

This requires the host `sh`, `find`, `cat`, `tr`, and `gio` utilities. These are
available on the tested Bazzite KDE host; no extra host service or package was
installed. Flatpak's `flatpak-spawn` is available in the tested KDE runtime.

The manifest now grants `--talk-name=org.freedesktop.Flatpak`. This is broad
host-command access, not a permission restricted to launching applications.
It needs justification and separate permission review for Flathub; acceptance
is not guaranteed. No global session-bus or host-filesystem grant is added.

Desktop commands from ring and button actions now use the shared
`juhradial-run-command` dispatcher. Ordinary commands run on the host; the
ring retains argv semantics and daemon command actions retain shell semantics.
Picker-generated helpers and portal screenshot helpers stay bundled. Media
uses bundled playerctl over MPRIS; screen locking uses the allowed session-bus
ScreenSaver interface. Note/editor and calculator presets resolve installed
desktop entries, including Flatpak applications. Portal-based file/URL opening
remains separate.

Application icons use the icon theme visible inside the Flatpak; unavailable
host-only icons can fall back to the generic application icon. The legacy GTK
picker is unchanged (the package uses the Qt settings UI).
