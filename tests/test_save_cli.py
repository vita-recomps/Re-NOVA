"""Integration tests against a local build. Never point the game at an installed save."""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile


FRONTEND = {'win32': 're-nova.exe', 'darwin': 're-nova.arm64'}.get(sys.platform, 're-nova.x86_64')
EXE = Path(os.environ.get('NOVA_TEST_EXE', f'build/vita3k-games/bin/RelWithDebInfo/{FRONTEND}')).resolve()


@unittest.skipUnless(EXE.is_file(), 'build the desktop frontend to test save commands')
class SaveCommands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.live = self.root / 'fs/ux0/user/00/savedata/PCSG00351'
        self.source = self.root / 'nested/PCSG00351'
        self.source.mkdir(parents=True)
        self.data = bytearray(569108)
        struct.pack_into('<I', self.data, 0, 569116)
        (self.source / 'savedata0.bin').write_bytes(self.data)
        (self.source / 'system.bin').write_bytes(bytes(384))
        for n in (0, 255):
            (self.source / f'SlotParam_{n}.bin').write_bytes(bytes(844))

    def cli(self, *args, ok=True):
        result = subprocess.run([EXE, '--game', self.root, '--quiet', *args],
                                cwd=self.root, timeout=20, capture_output=True)
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr)

    def test_roundtrip(self):
        self.cli('--import-save', self.source.parent)
        dest = self.root / 'export'
        self.cli('--export-save', dest)
        for path in self.source.iterdir():
            self.assertEqual(path.read_bytes(), (dest / path.name).read_bytes())
        self.cli('--export-save', dest, ok=False)
        self.cli('--export-save', self.live / 'out', ok=False)

    def test_zip_backup_and_slot(self):
        self.cli('--import-save', self.source)
        self.data[20] = 10
        archive = self.root / 'test.zip'
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('folder/savedata0.bin', self.data)
            z.writestr('folder/system.bin', bytes([1]) * 384)
            z.writestr('../outside.txt', 'ignored')
        self.cli('--import-save', archive, '--slot', '0')
        self.assertEqual((self.live / 'savedata0.bin').read_bytes(), self.data)
        self.assertEqual((self.live / 'system.bin').read_bytes(), bytes(384))
        old, = (self.root / 're-nova/save-backups').glob('*/savedata0.bin')
        self.assertEqual(old.read_bytes(), (self.source / old.name).read_bytes())
        self.assertFalse((self.live.parent / 'outside.txt').exists())

    def test_invalid(self):
        self.cli('--import-save', self.source)
        for value in ('-1', '20', 'zero', '1x'):
            self.cli('--import-save', self.source, '--slot', value, ok=False)
        bad = self.data.copy()
        struct.pack_into('<I', bad, 0x408B4, 301)
        for blob in (b'bad', bytes(len(self.data)), bad):
            (self.source / 'savedata0.bin').write_bytes(blob)
            self.cli('--import-save', self.source, ok=False)
        self.assertEqual((self.live / 'savedata0.bin').read_bytes(), self.data)
        self.assertFalse((self.root / 're-nova/save-backups').exists())

    def test_player_two(self):
        self.cli('--player', '2', '--import-save', self.source)
        self.assertFalse(self.live.exists())
        other = self.root / 'fs/ux0/user/01/savedata/PCSG00351'
        self.assertEqual((other / 'savedata0.bin').read_bytes(), self.data)
