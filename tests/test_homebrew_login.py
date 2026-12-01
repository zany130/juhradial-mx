"""Homebrew login health distinguishes the daemon service from the overlay entry."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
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
        self.assertIn("Repair", status["text"])

    def _settings(self, entry):
        written = []
        instance = SimpleNamespace(
            setLocal=lambda *args: None,
            toast=SimpleNamespace(emit=lambda *args: written.append(args)),
            notify=lambda *args, **kwargs: written.append(args),
            configChanged=SimpleNamespace(emit=lambda: None),
            _find_launcher=lambda: "/opt/juhradial-mx",
            _write_autostart=lambda path: entry.write_text(path, encoding="utf-8"),
            _sync_homebrew_service=lambda enabled: backend.Backend._sync_homebrew_service(
                instance, enabled),
        )
        return instance, written

    def test_enabling_login_registers_the_daemon_service(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_enable(Path(tmp) / "juhradial-mx.desktop")

    def _assert_enable(self, entry):
        instance, _written = self._settings(entry)
        result = subprocess.CompletedProcess([], 0, "", "")
        env = {"JUHRADIAL_HOMEBREW": "1"}
        with patch.dict(os.environ, env, clear=True), patch.object(backend, "AUTOSTART", entry), \
                patch.object(backend.subprocess, "run", return_value=result) as run:
            backend.Backend.setStartAtLogin(instance, True)
        self.assertEqual(
            [call.args[0] for call in run.call_args_list],
            [["brew", "services", "start", "zany130/juhradial-dev/juhradial-mx"],
             ["systemctl", "--user", "enable", "juhradialmx-daemon.service"]])
        self.assertEqual(entry.read_text(encoding="utf-8"), "/opt/juhradial-mx")

    def test_disabling_login_disables_the_service_without_stopping_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_disable(Path(tmp) / "juhradial-mx.desktop")

    def _assert_disable(self, entry):
        entry.write_text("existing", encoding="utf-8")
        instance, _written = self._settings(entry)
        result = subprocess.CompletedProcess([], 0, "", "")
        env = {"JUHRADIAL_HOMEBREW": "1"}
        with patch.dict(os.environ, env, clear=True), patch.object(backend, "AUTOSTART", entry), \
                patch.object(backend.subprocess, "run", return_value=result) as run:
            backend.Backend.setStartAtLogin(instance, False)
        self.assertEqual(
            run.call_args.args[0],
            ["systemctl", "--user", "disable", "juhradialmx-daemon.service"])
        self.assertFalse(entry.exists())

    def test_repair_enables_the_daemon_and_restores_the_overlay_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_repair(Path(tmp) / "juhradial-mx.desktop")

    def _assert_repair(self, entry):
        instance, written = self._settings(entry)
        result = subprocess.CompletedProcess([], 0, "", "")
        env = {"JUHRADIAL_HOMEBREW": "1"}
        with patch.dict(os.environ, env, clear=True), patch.object(backend, "AUTOSTART", entry), \
                patch.object(backend.subprocess, "run", return_value=result) as run:
            backend.Backend.repairAutostart(instance)
        self.assertEqual(
            [call.args[0] for call in run.call_args_list],
            [["brew", "services", "start", "zany130/juhradial-dev/juhradial-mx"],
             ["systemctl", "--user", "enable", "juhradialmx-daemon.service"]])
        self.assertTrue(entry.is_file())
        self.assertIn("Login entry repaired", written[-1])
