"""Non-interactive dependency check; no daemon, devices or desktop requests."""
import importlib
import json
import sys

modules = ['PyQt6.QtCore', 'PyQt6.QtGui', 'PyQt6.QtWidgets', 'PyQt6.QtQml',
           'PyQt6.QtQuick', 'PyQt6.QtQuickControls2', 'PyQt6.QtSvg', 'PyQt6.QtDBus',
           'gi', 'cairo', 'cryptography', 'requests', 'zeroconf', 'ifaddr']
report = {name: importlib.import_module(name).__file__ for name in modules}
import gi
for namespace, version in [('Gtk', '4.0'), ('Adw', '1'), ('Gtk4LayerShell', '1.0')]:
    gi.require_version(namespace, version)
    importlib.import_module('gi.repository.' + namespace)
report['python'] = sys.executable
print(json.dumps(report, indent=2))
