#!/bin/sh
# Interpreter and application root are explicit arguments from the formula.
python="$1"
app="$2"
shift 2
if [ "${1:-}" = --keypad-template ]; then
    shift
    exec "$python" -s "$app/settings-qt/bridge/keypad_cli.py" "$@"
fi
if [ "${JUHRADIAL_SETTINGS:-}" = gtk ]; then
    exec "$python" -s "$app/settings_dashboard.py" "$@"
fi
exec "$python" -s "$app/settings-qt/main.py" "$@"
