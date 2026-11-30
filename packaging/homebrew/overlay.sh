#!/bin/sh
# Graphical-session component only. systemd owns the daemon lifecycle.
python="$1"
app="$2"
shift 2
case "${1:-}" in
    status|doctor|dpi|host|keypad-page|reload|help|--help|-h)
        exec "$python" -s "$app/settings-qt/bridge/ctl.py" "$@" ;;
esac
if pgrep -f '[j]uhradial-overlay.py' >/dev/null 2>&1; then
    exit 0
fi
exec "$python" -s "$app/juhradial-overlay.py" "$@"
