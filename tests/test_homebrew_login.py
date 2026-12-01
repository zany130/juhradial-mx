"""Homebrew login health distinguishes the daemon service from the overlay entry."""
import os
from pathlib import Path
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "settings-qt"))
from bridge import backend


class HomebrewLoginTest(unittest.TestCase):
    def status(self, state, entry):
        instance = SimpleNamespace(get=lambda *args: True)
        result = subprocess.CompletedProcess(
            [], 0 if state == "enabled" else 1, state + "\n", "")
        env = {key: value for key, value in os.environ.items()
               if not key.startswith("JUHRADIAL_")}
        env["JUHRADIAL_HOMEBREW"] = "1"
        with patch.dict(os.environ, env, clear=True), patch.object(backend, "AUTOSTART", entry), \
                patch.object(backend.subprocess, "run", return_value=result) as run:
            status = backend.Backend.autostartStatus(instance)
        self.assertEqual(
            run.call_args.args[0],
            ["systemctl", "--user", "is-enabled", "juhradialmx-daemon.service"])
        return status

    def test_enabled_daemon_still_checks_the_overlay_entry(self):
        entry = Path(self.id() + ".desktop")
        status = self.status("enabled", entry)
        self.assertFalse(status["ok"])
        self.assertIn("login entry", status["text"].casefold())

    def test_missing_daemon_is_reported_before_the_overlay_entry(self):
        entry = Path("/does/not/need/to/exist.desktop")
        status = self.status("disabled", entry)
        self.assertFalse(status["ok"])
        self.assertIn("brew services start", status["text"])
