# Desktop actions and Flow in the experimental Flatpak

Desktop commands use the dispatcher documented in HOST-APPLICATIONS.md.
Host command access was already required by the application picker. No blanket
session-bus access or new host filesystem permissions are added by this work.

The package bundles playerctl for media, wl-clipboard for Wayland clipboard
operations, xdotool for X11 fallback, and ydotool/ydotoold for native Wayland
input. The launcher starts ydotoold as an app child with a mode-0600 socket
inside the app's runtime directory and terminates it on exit. No host service
is installed or used. Existing /dev/uinput permission is still necessary;
the package cannot supply host device access where that permission is missing.

Flow's settings, approval store, keys and status now honor XDG_CONFIG_HOME.
Its token/linked-computer data honor XDG_DATA_HOME. Existing native defaults
are retained when the XDG variables are unset. No old pairing data is copied.
Requests, zeroconf and their dependencies are pinned in python-sources.json.
The manifest adds --share=network for LAN discovery and peer connections.
Flow is not automatically enabled, and no host firewall rules are changed.

Local validation uses isolated network namespaces, temporary identities and
mock clipboard callbacks. It cannot establish LAN discovery/firewall behavior,
real clipboard transfer, or physical cross-computer cursor/device handoff.
Those require manual testing and a second computer. Clipboard tools target
Wayland; the optional X11-only xclip fallback is not bundled in this build.

Media and lock actions are exercised on a private D-Bus session against mock
services. Input event ordering is checked through a fake socket; helper startup
is tested separately without sending input to the desktop. Actual key effects,
volume changes, desktop switching, screen lock, and interactive screenshot
capture require manual verification on the installed build.
