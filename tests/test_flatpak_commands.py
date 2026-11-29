"""Desktop action routing: host commands versus bundled implementation helpers."""
import importlib.util
from pathlib import Path
import shlex
import sys
import unittest

spec=importlib.util.spec_from_file_location('commands',Path(__file__).resolve().parents[1]/'packaging/flatpak-command.py')
commands=importlib.util.module_from_spec(spec);spec.loader.exec_module(commands)

class CommandsTest(unittest.TestCase):
 def test_user_exec_preserves_argument_boundaries(self):
  self.assertEqual(commands.plan("example 'two words' '$(not-a-shell)'"),['flatpak-spawn','--host','example','two words','$(not-a-shell)'])
 def test_user_shell_preserves_pipeline(self):
  command='example | other > output'
  self.assertEqual(commands.plan(command,True),['flatpak-spawn','--host','sh','-c',command])
 def test_picker_helper_remains_local(self):
  args=['python3',commands.INTERNAL_APP_HELPER,'launch','org.example.App.desktop']
  self.assertEqual(commands.plan(shlex.join(args),True),[sys.executable,*args[1:]])
 def test_media_uses_bundled_tool(self):
  self.assertEqual(commands.plan('playerctl play-pause'),['/app/bin/playerctl','play-pause'])
 def test_compound_media_command_is_not_misparsed(self):
  self.assertEqual(commands.plan('playerctl next; echo done',True)[:4],['flatpak-spawn','--host','sh','-c'])
 def test_flatpak_note_and_calculator_use_desktop_entries(self):
  apps=[dict(id='org.kde.kwrite.desktop',path='/exports/org.kde.kwrite.desktop'),dict(id='org.kde.kcalc.desktop',path='/exports/org.kde.kcalc.desktop')]
  self.assertEqual(commands.plan('kwrite',inventory=apps),['flatpak-spawn','--host','gio','launch','/exports/org.kde.kwrite.desktop'])
  self.assertEqual(commands.plan(commands.CALCULATOR_PRESET,True,apps)[-1],'/exports/org.kde.kcalc.desktop')
 def test_lock_uses_allowed_session_bus(self):
  self.assertIn('org.freedesktop.ScreenSaver.Lock',commands.plan('loginctl lock-session',True))
 def test_missing_editor_reports_failure(self):
  with self.assertRaises(ValueError):commands.plan('kwrite',inventory=[])

if __name__=='__main__':unittest.main()
