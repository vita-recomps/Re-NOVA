"""Offline tests for tools/build-windows.py packaging."""
import contextlib
import importlib.util
import io
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('build_windows', ROOT / 'tools' / 'build-windows.py')
build_windows = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_windows)


def touch(base, rel):
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'x')


def make_release_folder(base):
    for rel in build_windows.RELEASE_PAYLOAD:
        touch(base, rel)


class FakeResult:
    def __init__(self, returncode=0):
        self.returncode = returncode


class ForbiddenTests(unittest.TestCase):
    def test_clean_release_is_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            make_release_folder(folder)
            self.assertEqual(build_windows.find_forbidden(folder), [])

    def test_game_data_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            touch(folder, 'fs/ux0/app/PCSG00351/eboot.bin')
            touch(folder, 'fs/ux0/app/PCSG00351/game.cpk')
            touch(folder, 'fs/ux0/app/PCSG00351/work.bin')
            touch(folder, 'notes.log')
            touch(folder, 'elfdumps/eboot.elf')
            touch(folder, 'fs/ux0/user/00/savedata/PCSG00351/icon0.png')
            bad = build_windows.find_forbidden(folder)
            for rel in ('fs/ux0/app/PCSG00351/eboot.bin', 'fs/ux0/app/PCSG00351/game.cpk',
                        'fs/ux0/app/PCSG00351/work.bin', 'notes.log', 'elfdumps/eboot.elf',
                        'fs/ux0/user/00/savedata/PCSG00351/icon0.png'):
                self.assertIn(rel, bad)

    def test_upper_case_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            touch(folder, 'GAME.CPK')
            self.assertEqual(build_windows.find_forbidden(folder), ['GAME.CPK'])

    def test_repatch_directories_are_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            touch(folder, 'rePatch/PCSG00351/notes.txt')
            touch(folder, 'mods/rePatch/extra.txt')
            touch(folder, 'Arks-Layer/tools/readme.txt')
            bad = build_windows.find_forbidden(folder)
            for rel in ('rePatch/PCSG00351/notes.txt', 'mods/rePatch/extra.txt',
                        'Arks-Layer/tools/readme.txt'):
                self.assertIn(rel, bad)

    def test_repatch_named_files_are_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            touch(folder, 'setup/kit/game/rePatch.py')
            touch(folder, 'notes-repatch-guide.txt')
            self.assertEqual(build_windows.find_forbidden(folder), [])

    def test_embedded_python_exempts_only_stdlib_zips(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            touch(folder, 'setup/python/python312.zip')
            touch(folder, 'setup/python/python313.zip')
            touch(folder, 'setup/python/Lib/site-packages/capstone/capstone.pyd')
            self.assertEqual(build_windows.find_forbidden(folder), [])

    def test_cpk_in_embedded_python_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            touch(folder, 'setup/python/game.cpk')
            touch(folder, 'setup/python/Lib/secret.zip')
            bad = build_windows.find_forbidden(folder)
            self.assertIn('setup/python/game.cpk', bad)
            self.assertIn('setup/python/Lib/secret.zip', bad)

    def test_release_refuses_recompiled_modules(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            touch(folder, 'ssd_aot_libc.dll')
            self.assertEqual(build_windows.find_forbidden(folder), ['ssd_aot_libc.dll'])


class PayloadTests(unittest.TestCase):
    def test_complete_release_has_no_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            make_release_folder(folder)
            self.assertEqual(build_windows.missing_payload(folder), [])

    def test_missing_entries_are_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            touch(folder, 're-nova.exe')
            missing = build_windows.missing_payload(folder)
            self.assertIn('COPYING.txt', missing)
            self.assertIn('setup/native-build.json', missing)
            self.assertIn('setup/kit/tools/nova_translation.py', missing)
            self.assertIn('setup/kit/tools/setupgui.py', missing)
            self.assertIn('setup/kit/game/overrides/eboot.json', missing)
            self.assertIn('setup/toolchain/zig/zig.exe', missing)
            self.assertNotIn('re-nova.exe', missing)

    def test_payload_entries_must_be_regular_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            (folder / 're-nova.exe').mkdir()
            self.assertIn('re-nova.exe', build_windows.missing_payload(folder))

    def test_check_folder_reports_problems(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'release'
            folder.mkdir()
            touch(folder, 'game.cpk')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = build_windows.check_folder(folder)
            self.assertEqual(code, 1)
            text = out.getvalue()
            self.assertIn('missing payload entries', text)
            self.assertIn('game.cpk', text)


class CommandTests(unittest.TestCase):
    def test_release_command_invokes_the_kit(self):
        cmd = build_windows.release_command(Path('proj'), Path('bin'), Path('out'),
                                            Path('lock.json'))
        self.assertEqual(cmd[0:2], [build_windows.sys.executable, '-I'])
        self.assertTrue(cmd[2].endswith('make-setup.py'))
        self.assertEqual(cmd[3], 'build')
        self.assertEqual(cmd[4], 'lock.json')
        self.assertEqual(cmd[cmd.index('--project') + 1], 'proj')
        self.assertEqual(cmd[cmd.index('--bin') + 1], 'bin')
        self.assertEqual(cmd[cmd.index('--out') + 1], 'out')
        self.assertNotIn('--zip', cmd)
        self.assertNotIn('--archive', cmd)

    def test_help_lists_the_commands(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as ctx:
            build_windows.main(['--help'])
        self.assertEqual(ctx.exception.code, 0)
        text = out.getvalue()
        self.assertIn('release', text)
        self.assertIn('check', text)


class ReleaseFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.bin_dir = self.tmp / 'bin'
        touch(self.bin_dir, 're-nova.exe')

    def run_release(self, out, make_zip=False, returncode=0, on_run=None):
        calls = []

        def runner(cmd):
            calls.append(cmd)
            if on_run:
                on_run()
            return FakeResult(returncode)

        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = build_windows.package_release(self.bin_dir, out, make_zip, runner=runner)
        return code, calls, text.getvalue()

    def test_existing_install_survives_without_kit(self):
        out = self.tmp / 'out'
        touch(out, 'fs/ux0/user/00/savedata/PCSG00351/dat0.bin')
        touch(out, 're-nova.ini')
        code, calls, text = self.run_release(out)
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [])
        self.assertIn('already exists', text)
        self.assertTrue((out / 're-nova.ini').is_file())
        self.assertTrue((out / 'fs/ux0/user/00/savedata/PCSG00351/dat0.bin').is_file())

    def test_existing_sibling_zip_is_refused(self):
        out = self.tmp / 'out'
        touch(self.tmp, 'out.zip')
        code, calls, text = self.run_release(out, make_zip=True)
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [])
        self.assertIn('already exists', text)
        self.assertFalse(out.exists())

    def test_trailing_separator_out_is_refused(self):
        out = self.tmp / 'out'
        touch(self.tmp, 'out.zip')
        code, calls, text = self.run_release(str(out) + '/', make_zip=True)
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [])
        self.assertIn('already exists', text)
        self.assertFalse(out.exists())

    def test_invalid_output_is_not_archived(self):
        out = self.tmp / 'out'
        code, calls, _ = self.run_release(out, make_zip=True, on_run=lambda: touch(out, 'game.cpk'))
        self.assertEqual(len(calls), 1)
        self.assertNotEqual(code, 0)
        self.assertFalse(Path(str(out) + '.zip').exists())

    def test_kit_failure_stops_before_check_and_zip(self):
        out = self.tmp / 'out'
        code, calls, _ = self.run_release(out, make_zip=True, returncode=3)
        self.assertEqual(code, 3)
        self.assertFalse(out.exists())
        self.assertFalse(Path(str(out) + '.zip').exists())

    def test_clean_output_is_archived(self):
        out = self.tmp / 'out'
        code, calls, _ = self.run_release(out, make_zip=True, on_run=lambda: make_release_folder(out))
        self.assertEqual(code, 0)
        self.assertTrue(Path(str(out) + '.zip').is_file())

    def test_clean_output_without_zip_stays_a_folder(self):
        out = self.tmp / 'out'
        code, calls, _ = self.run_release(out, on_run=lambda: make_release_folder(out))
        self.assertEqual(code, 0)
        self.assertTrue(out.is_dir())
        self.assertFalse(Path(str(out) + '.zip').exists())


if __name__ == '__main__':
    unittest.main()
