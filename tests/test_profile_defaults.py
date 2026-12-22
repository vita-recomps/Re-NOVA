"""Check the settings contract of a locally built desktop profile."""
import configparser
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


FRONTEND = {'win32': 're-nova.exe', 'darwin': 're-nova.arm64'}.get(sys.platform, 're-nova.x86_64')
EXE = Path(os.environ.get('NOVA_TEST_EXE', f'build/vita3k-games/bin/RelWithDebInfo/{FRONTEND}')).resolve()


@unittest.skipUnless(EXE.is_file(), 'build the desktop profile to verify defaults')
class ProfileDefaults(unittest.TestCase):
    def test_cheats_are_explicitly_opt_in(self):
        with tempfile.TemporaryDirectory() as folder:
            ini = Path(folder) / 'settings.ini'
            subprocess.run([EXE, '--write-ini', ini], cwd=folder, check=True, timeout=20)
            settings = configparser.ConfigParser(interpolation=None, strict=False)
            settings.read(ini, encoding='utf-8-sig')
            for name in ('invincible', 'infinite_hp', 'infinite_gp', 'one_hit_kills',
                         'unlimited_healing_items', 'max_gran_energy'):
                with self.subTest(setting=name):
                    self.assertFalse(settings.getboolean('cheats', name))
