"""Host discovery parsing and safe launching, without touching desktop apps."""
import importlib.util
from pathlib import Path
import shlex
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('host_apps', Path(__file__).resolve().parents[1] / 'settings-qt/bridge/host_applications.py')
host_apps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host_apps)


def inventory(*entries):
    return ('KDE\0' + ''.join(root + '\0' + root + '/' + path + '\0' + '[Desktop Entry]\nType=Application\nName=Example\nExec=example %U\n' + extra + '\0' for root, path, extra in entries)).encode()


class ApplicationsTest(unittest.TestCase):
    def test_user_hidden_masks_system_and_visibility_filters(self):
        data = inventory(('/user', 'hidden.desktop', 'Hidden=true'),
                         ('/system', 'hidden.desktop', ''),
                         ('/system', 'terminal.desktop', 'Terminal=true'),
                         ('/system', 'gnome.desktop', 'OnlyShowIn=GNOME;'),
                         ('/system', 'excluded.desktop', 'NotShowIn=KDE;'),
                         ('/system', 'shown.desktop', 'OnlyShowIn=KDE;'))
        self.assertEqual([a['id'] for a in host_apps.parse_inventory(data)], ['shown.desktop'])

    def test_nested_id_and_metacharacters_are_one_argument(self):
        apps = host_apps.parse_inventory(inventory(('/root', "nested/app '$(touch nope).desktop", '')))
        self.assertEqual(apps[0]['id'], "nested-app '$(touch nope).desktop")
        self.assertEqual(shlex.split(apps[0]['command']), ['python3', host_apps.HELPER, 'launch', apps[0]['id']])

    def test_launch_resolves_current_desktop_path(self):
        with patch.object(host_apps, 'applications', return_value=[{'id': 'test.desktop', 'path': '/current/test.desktop'}]), patch.object(host_apps, 'host') as run:
            host_apps.launch('test.desktop')
            run.assert_called_once_with('gio', 'launch', '/current/test.desktop', capture=False)

    def test_missing_app_does_not_launch(self):
        with patch.object(host_apps, 'applications', return_value=[]), patch.object(host_apps, 'host') as run:
            with self.assertRaises(ValueError):
                host_apps.launch('/tmp/arbitrary.desktop')
            run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
