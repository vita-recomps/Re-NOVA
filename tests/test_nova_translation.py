import sys
import tempfile
import unittest
from pathlib import Path
import json
from string import Formatter
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import nova_translation as nova


class LocalizationTest(unittest.TestCase):
    def test_catalog_matches_shared_languages_and_placeholders(self):
        root = Path(__file__).resolve().parents[1]
        path = root / 'third_party/recomp/tools/setup_strings.json'
        catalog = nova.catalog()
        self.assertEqual(set(catalog), set('en fr es de it pt-BR zh-Hant zh-Hans ko ru ja'.split()))
        if path.is_file():
            self.assertEqual(set(catalog), set(json.loads(path.read_text(encoding='utf-8'))['languages']))

        def fields(text):
            return {field for _, field, _, _ in Formatter().parse(text) if field is not None}

        english = catalog['en']
        for language, strings in catalog.items():
            with self.subTest(language=language):
                self.assertEqual(set(strings), set(english))
                for key, value in strings.items():
                    with self.subTest(key=key):
                        self.assertTrue(value.strip())
                        self.assertEqual(fields(value), fields(english[key]))
                        values = {field: 'sample' for field in fields(value)}
                        self.assertTrue(nova.tr(key, language, **values))

    def test_explicit_language_and_fallback(self):
        self.assertEqual(nova.tr('saved', 'ja'), nova.catalog()['ja']['saved'])
        self.assertEqual(nova.tr('saved', 'unknown'), nova.catalog()['en']['saved'])

    def test_process_language_from_setup(self):
        nova.default_language.cache_clear()
        self.addCleanup(nova.default_language.cache_clear)
        with patch.dict(nova.os.environ, {'VITA_RECOMP_SETUP_LANGUAGE': 'ru'}):
            self.assertEqual(nova.tr('saved'), nova.catalog()['ru']['saved'])


class TranslationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / 'fs' / 'ux0' / 'rePatch' / nova.TITLE
        self.folder.mkdir(parents=True)
        self.ini = self.root / 're-nova.ini'
        self.ini.write_text('[game]\nrepatch = false\nconfirm_button = cross\n')
        self.source = self.root / 'local.zip'
        with zipfile.ZipFile(self.source, 'w') as archive:
            archive.writestr('rePatch/PCSG00351/' + nova.PATCH, b'CPK text')
            archive.writestr('../stray', b'do not extract')
        self.movie = self.root / nova.MOVIE
        self.movie.write_bytes(b'CPK movie')
        (self.root / 're-nova').mkdir()
        (self.root / 're-nova/build.json').write_text('{}')

    def test_launcher_import(self):
        root = Path(__file__).resolve().parents[1]
        game = json.loads((root / 'game.json').read_text(encoding='utf-8'))
        manifest, = [root / f for f in game['release_files'] if Path(f).name == 'recomplauncher.json']
        launcher = json.loads(manifest.read_text(encoding='utf-8'))
        prepare = launcher['prepare']
        self.assertEqual(prepare['program'], launcher['start']['program'])
        self.assertEqual(prepare['done'], ['{install}/re-nova/build.json'])
        files = {'{input:english}': str(self.source), '{input:movies}': str(self.movie)}
        env = {k: files[v] for k, v in prepare['env'].items()}
        args = ['--install', 'game dump', '--progress']
        with patch.dict(nova.os.environ, env), patch.object(nova, 'fetch', side_effect=AssertionError):
            nova.run(args, self.root, lambda rest: self.assertEqual(rest, args))
        self.assertEqual((self.folder / nova.PATCH).read_bytes(), b'CPK text')
        self.assertEqual((self.folder / nova.MOVIE).read_bytes(), b'CPK movie')

    def test_launcher_optional_files(self):
        args = ['--install', 'dump']
        with patch.dict(nova.os.environ, {'RENOVA_PATCH_ZIP': '', 'RENOVA_MOVIE_CPK': '{input:movies}'}):
            self.assertEqual(nova.run(args, self.root, lambda rest: rest), args)
            nova.os.environ['RENOVA_MOVIE_CPK'] = str(self.movie)
            with self.assertRaises(SystemExit):
                nova.run(args, self.root, self.fail)

    def test_local_then_japanese(self):
        with patch.object(nova, 'fetch', side_effect=AssertionError):
            nova.run(['--translation', str(self.source), '--cutscenes', str(self.movie)], self.root, self.fail)
            self.assertEqual((self.folder / nova.PATCH).read_bytes(), b'CPK text')
            self.assertEqual((self.folder / nova.MOVIE).read_bytes(), b'CPK movie')
            self.assertIn('repatch = true', self.ini.read_text())
            self.assertFalse((self.root / 'stray').exists())
            nova.run(['--translation', 'japanese'], self.root, self.fail)
            self.assertIn('repatch = false', self.ini.read_text())
            self.assertIn('confirm_button = cross', self.ini.read_text())
            self.assertTrue((self.folder / nova.PATCH).exists())

    def test_invalid_archive_does_not_change_install(self):
        self.movie.write_bytes(b'<html>error')
        with self.assertRaises(SystemExit):
            nova.run(['--translation', str(self.source), '--cutscenes', str(self.movie)], self.root, self.fail)
        self.assertFalse((self.folder / nova.PATCH).exists())
        self.assertIn('repatch = false', self.ini.read_text())

    def test_local_repatch_folder_with_movies(self):
        source = self.root / 'dump' / 'rePatch' / nova.TITLE
        source.mkdir(parents=True)
        (source / nova.PATCH).write_bytes(b'CPK text')
        (source / nova.MOVIE).write_bytes(b'CPK cutscenes')
        nova.run(['--translation', str(self.root / 'dump')], self.root, self.fail)
        self.assertEqual((self.folder / nova.MOVIE).read_bytes(), b'CPK cutscenes')

    def test_swapped_archives_rejected(self):
        with self.assertRaisesRegex(SystemExit, 'swapped'):
            nova.run(['--translation', str(self.movie)], self.root, self.fail)

    def test_no_choice_leaves_existing_install_unchanged(self):
        args = ['--update', '--console']
        with patch.object(nova, 'stage', side_effect=AssertionError):
            self.assertEqual(nova.run(args, self.root, lambda argv: argv), args)

    def test_translation_alone_needs_an_installation(self):
        (self.root / 're-nova/build.json').unlink()
        with self.assertRaises(SystemExit):
            nova.run(['--translation', 'download'], self.root, self.fail)

    def test_download_uses_page_and_applies_after_install(self):
        def fake(url, path, *args):
            if url == nova.PAGE:
                path.write_text('<a href="/new.zip">Patch ZIP (Direct)</a>'
                                '<a href="/movie.cpk">Cutscene CPK (Direct)</a>')
            elif url == 'https://arks-layer.com/new.zip':
                path.write_bytes(self.source.read_bytes())
            elif url == 'https://arks-layer.com/movie.cpk':
                path.write_bytes(self.movie.read_bytes())
            else:
                self.fail(url)

        def install(parts):
            self.assertEqual(parts, ['--install', 'dump'])
            (self.folder / nova.PATCH).write_bytes(b'CPK old')

        with patch.object(nova, 'fetch', fake):
            nova.run(['--translation', 'download', '--install', 'dump'], self.root, install)
        self.assertEqual((self.folder / nova.PATCH).read_bytes(), b'CPK text')

    def test_rollback(self):
        old = self.folder / nova.PATCH
        old.write_bytes(b'CPK old')
        replace = nova.os.replace
        def fail_movie(src, dst):
            if dst == self.folder / nova.MOVIE:
                raise PermissionError
            replace(src, dst)
        with patch.object(nova.os, 'replace', fail_movie), self.assertRaises(SystemExit):
            nova.run(['--translation', str(self.source), '--cutscenes', str(self.movie)], self.root, self.fail)
        self.assertEqual(old.read_bytes(), b'CPK old')

    def test_offsite_and_plain_http_rejected(self):
        for url in ('https://example.com/nova.zip', '//example.org/x', 'http://arks-layer.com/x'):
            with self.assertRaises(ValueError):
                nova.official(url)

    def test_install_failure_leaves_language_unchanged(self):
        def fail(args):
            raise SystemExit(1)
        with self.assertRaises(SystemExit):
            nova.run(['--install', 'dump', '--translation', str(self.source)], self.root, fail)
        self.assertIn('repatch = false', self.ini.read_text())
        self.assertFalse((self.folder / nova.PATCH).exists())
