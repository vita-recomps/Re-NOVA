"""Unit tests for tools/field-session.py: fakes only, no game, no driver subprocess
(the single --help check runs the script itself, which only prints and exits)."""
import csv
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'field-session.py')
spec = importlib.util.spec_from_file_location('field_session', MODULE)
field_session = importlib.util.module_from_spec(spec)
spec.loader.exec_module(field_session)

TITLE = 'Re:NOVA | sceRtc | 60 FPS (16 ms) | 960x544 | Steel Wastelands 1'
TITLE_30 = 'Re:NOVA | sceRtc | 30 FPS (33 ms) | 960x544 | Gran Water Rig 2'
TITLE_ID = 'Re:NOVA (PCSG00351)'


class FakeClock:
    """monotonic and wall clocks that only move when the fake driver advances them."""

    def __init__(self):
        self.mono = 0.0
        self.wall = 1000.0

    def monotonic(self):
        return self.mono

    def time(self):
        return self.wall

    def advance(self, seconds):
        self.mono += seconds
        self.wall += seconds


class FakeDriver:
    """plays back a scripted session: window titles, chunk results and CSV rows."""

    def __init__(self, clock, rows_per_chunk=4, sample_step=1.0, fps=60, ms=16):
        self.clock = clock
        self.windows = [TITLE] * 500
        self.no_rows = False
        self.short_rows = False
        self.fail_chunk = None
        self.fps, self.ms = fps, ms
        self.rows_per_chunk = rows_per_chunk
        self.sample_step = sample_step
        self.chunk_steps = []
        self.closed = False
        self.done = 0
        self.same_shots = False
        self.skip_shots = False
        self.timeout_chunk = None
        self.output = ''

    def window(self):
        return self.windows.pop(0) if self.windows else None

    def run(self, steps, csv_path, timeout):
        self.chunk_steps.append(steps)
        self.clock.advance(field_session.estimate_steps([s for s in steps.split(',')]))
        if self.fail_chunk == self.done:
            self.done += 1
            return 1, 'v3kdrive: no Vita3K game window'
        if self.timeout_chunk == self.done:
            with open(csv_path, 'w', newline='', encoding='utf-8') as handle:
                writer = csv.writer(handle)
                writer.writerow(('0.0', f'chunk-{self.done}', self.fps, self.ms, 960, 544))
            raise subprocess.TimeoutExpired('v3kdrive', timeout)
        if not self.no_rows:
            count = 2 if self.short_rows else self.rows_per_chunk
            with open(csv_path, 'w', newline='', encoding='utf-8') as handle:
                writer = csv.writer(handle)
                for i in range(count):
                    writer.writerow((f'{i * self.sample_step:.1f}', f'chunk-{self.done}',
                                     self.fps, self.ms, 960, 544))
        for step in steps.split(','):
            if step.startswith('frame:') and not self.skip_shots:
                content = b'identical' if self.same_shots else f'shot-{self.done}'.encode('utf-8')
                with open(step[6:], 'wb') as handle:
                    handle.write(content)
        self.done += 1
        return 0, self.output

    def close(self):
        self.closed = True


def make_soak(driver, clock, out=None, **kwargs):
    options = dict(duration=25.0, chunk=10.0, shot_every=0.0, stale=10.0, target=60.0,
                   out=out or tempfile.mkdtemp(prefix='field-session-test-'))
    options.update(kwargs)
    return field_session.Soak('', driver=driver, clock=clock, **options)


class TestTitle(unittest.TestCase):
    def test_parses_the_title_fps(self):
        self.assertEqual(field_session.parse_title(TITLE), (60, 16, 960, 544))
        self.assertEqual(field_session.parse_title(TITLE_30), (30, 33, 960, 544))

    def test_without_an_fps_reading_is_none(self):
        self.assertIsNone(field_session.parse_title(TITLE_ID))
        self.assertIsNone(field_session.parse_title('Re:NOVA'))
        self.assertIsNone(field_session.parse_title(''))
        self.assertIsNone(field_session.parse_title(None))


class TestEstimate(unittest.TestCase):
    def test_shapes(self):
        self.assertAlmostEqual(field_session.estimate_steps(['wait 500']), 0.5)
        self.assertAlmostEqual(field_session.estimate_steps(['hold:ls_up:1000']), 1.15)
        self.assertAlmostEqual(field_session.estimate_steps(['hold:ls_up+ls_right:1500']), 1.65)
        self.assertAlmostEqual(field_session.estimate_steps(['square*3']), 1.35)
        self.assertAlmostEqual(field_session.estimate_steps(['l']), 0.45)
        self.assertAlmostEqual(field_session.estimate_steps(['frame:x.png']), 0.5)
        self.assertAlmostEqual(field_session.estimate_steps(['mark:run-around']), 0.0)


class TestChunkSteps(unittest.TestCase):
    def test_labels_the_move_and_cycles(self):
        first = field_session.chunk_steps(0, 12.0)
        second = field_session.chunk_steps(1, 12.0)
        self.assertEqual(first[0], 'mark:run-around')
        self.assertEqual(second[0], 'mark:camera-sweep')
        self.assertEqual(first[0], field_session.chunk_steps(5, 12.0)[0])

    def test_fills_the_chunk_and_stays_close(self):
        for index in range(len(field_session.MOVES)):
            for chunk in (6.0, 12.0, 20.0):
                steps = field_session.chunk_steps(index, chunk)
                total = field_session.estimate_steps(steps)
                self.assertGreaterEqual(total, chunk - 0.01)
                self.assertLessEqual(total, chunk + 2.0)  # one hold segment can overshoot

    def test_screenshot_goes_after_the_label(self):
        steps = field_session.chunk_steps(2, 12.0, 'C:\\out\\shots\\0000.png')
        self.assertEqual(steps[0], 'mark:attack')
        self.assertEqual(steps[1], 'frame:C:\\out\\shots\\0000.png')
        self.assertIn('square*3', steps)

    def test_movement_camera_and_gameplay_inputs_all_appear(self):
        used = set()
        for index in range(len(field_session.MOVES)):
            used.update(field_session.chunk_steps(index, 20.0))
        self.assertTrue(any(step.startswith('hold:ls_') for step in used))
        self.assertTrue(any(step.startswith('hold:rs_') for step in used))
        self.assertTrue(any('*' in step for step in used))
        for step in used:
            self.assertFalse(step.startswith(('start', 'select')))


class TestReadChunkCsv(unittest.TestCase):
    def test_offset_applies_and_bad_rows_are_skipped(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'chunk.csv')
            with open(path, 'w', newline='', encoding='utf-8') as handle:
                writer = csv.writer(handle)
                writer.writerow(('0.5', 'run-around', 60, 16, 960, 544))
                writer.writerow(('1.0', 'run-around', 59, 17, 960, 544))
                writer.writerow(('x', 'broken', 'row'))
                writer.writerow(('short',))
            rows = field_session.read_chunk_csv(path, 100.0)
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows[0]['t'], 100.5)
        self.assertEqual(rows[1]['fps'], 59)
        self.assertEqual(rows[0]['width'], 960)

    def test_missing_file_is_empty(self):
        self.assertEqual(field_session.read_chunk_csv('no-such-file.csv', 0.0), [])

    def test_nonfinite_times_are_skipped(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'chunk.csv')
            with open(path, 'w', newline='', encoding='utf-8') as handle:
                writer = csv.writer(handle)
                writer.writerow(('nan', 'a', 60, 16))
                writer.writerow(('inf', 'b', 60, 16))
                writer.writerow(('1.0', 'c', 60, 16))
            rows = field_session.read_chunk_csv(path, 0.0)
        self.assertEqual([row['t'] for row in rows], [1.0])


class TestSummarize(unittest.TestCase):
    @staticmethod
    def rows(fps_series, step=1.0, ms=16):
        return [{'t': i * step, 'label': 'x', 'fps': fps, 'ms': ms, 'width': 960, 'height': 544}
                for i, fps in enumerate(fps_series)]

    def test_stable_60_is_valid_and_stable(self):
        summary = field_session.summarize(self.rows([60] * 120), 60.0, 120.0)
        self.assertEqual(summary['samples'], 120)
        self.assertAlmostEqual(summary['mean'], 60.0)
        self.assertAlmostEqual(summary['worst'], 60.0)
        self.assertEqual(summary['verdict'], 'STABLE at ~60 FPS')
        self.assertLessEqual(summary['max_gap'], 1.0)

    def test_drop_is_reported_below_target(self):
        summary = field_session.summarize(self.rows([60] * 30 + [40] * 30), 60.0, 60.0)
        self.assertIn('BELOW TARGET', summary['verdict'])
        self.assertGreater(summary['below'], 0.05)

    def test_worst_window_finds_the_dip(self):
        rows = self.rows([60] * 5 + [30] * 5 + [60] * 20)
        self.assertLess(field_session.worst_window(rows), 50.0)

    def test_partial_windows_are_not_scored(self):
        rows = [{'t': i, 'fps': 60 if i else 5} for i in range(60)]
        self.assertAlmostEqual(field_session.worst_window(rows), 55.0)

    def test_worst_window_survives_chunk_sized_timestamps(self):
        rows = [dict(t=i * 0.53, fps=20 if 20 <= i < 40 else 60) for i in range(120)]
        self.assertAlmostEqual(field_session.worst_window(rows), 20.0)

    def test_sparse_series_falls_back_to_the_overall_mean(self):
        rows = [{'t': 0.0, 'fps': 30}, {'t': 20.0, 'fps': 60}]
        self.assertAlmostEqual(field_session.worst_window(rows), 45.0)

    def test_no_samples(self):
        summary = field_session.summarize([], 60.0, 10.0)
        self.assertEqual(summary['samples'], 0)
        self.assertEqual(summary['verdict'], 'no FPS data')

    def test_max_gap_reaches_the_session_end(self):
        summary = field_session.summarize(self.rows([60, 60], step=1.0), 60.0, 100.0)
        self.assertAlmostEqual(summary['max_gap'], 99.0)

    def test_first_gap_measured_from_session_start(self):
        rows = self.rows([60, 60], step=1.0)
        rows[0]['t'], rows[1]['t'] = 5.0, 6.0
        summary = field_session.summarize(rows, 60.0, 100.0, start=0.0)
        self.assertAlmostEqual(summary['max_gap'], 94.0)


class TestSoak(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.clock = FakeClock()
        self.driver = FakeDriver(self.clock)

    def make(self, **kwargs):
        return make_soak(self.driver, self.clock, out=self.folder.name, **kwargs)

    def summary_text(self, soak):
        with open(os.path.join(soak.out, 'summary.txt'), encoding='utf-8') as handle:
            return handle.read()

    def test_completes_and_writes_outputs(self):
        soak = self.make()
        self.assertEqual(soak.run(), 0)
        self.assertEqual(soak.chunks, 3)
        self.assertEqual(len(soak.series), 12)
        series_path = os.path.join(soak.out, 'fps.csv')
        self.assertTrue(os.path.isfile(series_path))
        with open(series_path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
        self.assertEqual(lines[0], 't,label,fps,ms,width,height')
        self.assertEqual(len(lines), 13)
        self.assertIn('STABLE at ~60 FPS', self.summary_text(soak))

    def test_no_window_at_start_is_a_preflight_error(self):
        self.driver.windows = []
        soak = self.make()
        self.assertEqual(soak.run(), 1)
        self.assertEqual(soak.chunks, 0)
        self.assertIn('no game window', self.summary_text(soak))

    def test_game_exit_midway_is_detected(self):
        self.driver.windows = [TITLE, TITLE, None]
        soak = self.make()
        self.assertEqual(soak.run(), 2)
        self.assertEqual(soak.chunks, 2)
        self.assertIn('game exited', self.summary_text(soak))

    def test_driver_failure_with_game_gone_is_an_exit(self):
        self.driver.windows = [TITLE, TITLE, None]
        self.driver.fail_chunk = 0
        self.assertEqual(self.make().run(), 2)

    def test_driver_failure_with_game_present_is_an_error(self):
        self.driver.fail_chunk = 0
        self.assertEqual(self.make().run(), 1)

    def test_no_fps_samples_is_stale(self):
        self.driver.no_rows = True
        soak = self.make()
        self.assertEqual(soak.run(), 3)
        self.assertIn('no FPS samples', self.summary_text(soak))

    def test_frozen_samples_are_stale(self):
        self.driver.short_rows = True
        soak = self.make(stale=5.0)
        self.assertEqual(soak.run(), 3)
        self.assertIn('stale', self.summary_text(soak))

    def test_timeout_stops_the_session(self):
        soak = self.make(duration=10000.0, timeout=25.0)
        self.assertEqual(soak.run(), 4)
        self.assertEqual(soak.chunks, 3)
        self.assertIn('timeout', self.summary_text(soak))

    def test_first_shot_is_immediate_and_on_schedule(self):
        soak = self.make(shot_every=10.0)
        self.assertEqual(soak.run(), 0)
        self.assertEqual(soak.screenshots, 3)
        self.assertIn('frame:', self.driver.chunk_steps[0])
        self.assertIn('frame:', self.driver.chunk_steps[1])
        self.assertIn('frame:', self.driver.chunk_steps[2])

    def test_close_only_with_the_flag(self):
        self.assertEqual(self.make(close=True).run(), 0)
        self.assertTrue(self.driver.closed)
        self.driver = FakeDriver(self.clock)
        second = make_soak(self.driver, self.clock,
                           out=tempfile.mkdtemp(prefix='field-session-test-'))
        self.assertEqual(second.run(), 0)
        self.assertFalse(self.driver.closed)

    def test_nonempty_out_is_refused(self):
        with open(os.path.join(self.folder.name, 'stale.csv'), 'w', encoding='utf-8'):
            pass
        soak = make_soak(self.driver, self.clock, out=self.folder.name)
        with self.assertRaises(SystemExit):
            soak.run()

    def test_driver_timeout_keeps_partial_data(self):
        self.driver.timeout_chunk = 1
        soak = self.make()
        self.assertEqual(soak.run(), 4)
        self.assertEqual(len(soak.series), 5)
        self.assertIn('timed out', self.summary_text(soak))
        self.assertTrue(os.path.isfile(os.path.join(soak.out, 'summary.txt')))

    def test_posted_keys_output_aborts(self):
        self.driver.output = 'v3kdrive: input: posted keys, stick input unavailable'
        soak = self.make()
        self.assertEqual(soak.run(), 1)
        self.assertIn('posted keys', self.summary_text(soak))

    def test_missing_screenshot_aborts(self):
        self.driver.skip_shots = True
        soak = self.make(shot_every=10.0)
        self.assertEqual(soak.run(), 1)
        self.assertIn('screenshot', self.summary_text(soak))

    def test_identical_screenshots_abort_as_frozen(self):
        self.driver.same_shots = True
        soak = self.make(shot_every=10.0)
        self.assertEqual(soak.run(), 3)
        self.assertEqual(soak.screenshots, 3)
        self.assertIn('frozen', self.summary_text(soak))


class TestEnsureUnderBuild(unittest.TestCase):
    def test_build_paths_pass(self):
        field_session.ensure_under_build(os.path.join(field_session.BUILD, 'field-session', 'x'))

    def test_outside_build_exits(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(SystemExit):
                field_session.ensure_under_build(folder)


class TestParseArgs(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        with open(os.path.join(self.folder.name, 're-nova.exe'), 'wb'):
            pass

    def test_defaults(self):
        args = field_session.parse_args([self.folder.name])
        self.assertEqual(args.duration, 900.0)
        self.assertEqual(args.chunk, 12.0)
        self.assertEqual(args.shot_every, 30.0)
        self.assertEqual(args.stale, 10.0)
        self.assertEqual(args.target, 60.0)
        self.assertEqual(args.exe, 're-nova.exe')
        self.assertEqual(args.player, 1)
        self.assertIn('field-session', args.out)
        self.assertTrue(os.path.realpath(args.out).startswith(os.path.realpath(field_session.BUILD)))

    def test_timeout_below_duration_is_rejected(self):
        with self.assertRaises(SystemExit):
            field_session.parse_args([self.folder.name, '--duration', '100', '--timeout', '50'])

    def test_missing_folder_is_rejected(self):
        with self.assertRaises(SystemExit):
            field_session.parse_args(['no-such-folder'])

    def test_missing_exe_is_rejected(self):
        with self.assertRaises(SystemExit):
            field_session.parse_args([self.folder.name, '--exe', 'other.exe'])

    def test_bad_player_is_rejected(self):
        with self.assertRaises(SystemExit):
            field_session.parse_args([self.folder.name, '--player', '5'])

    def test_nonfinite_times_are_rejected(self):
        with self.assertRaises(SystemExit):
            field_session.parse_args([self.folder.name, '--duration', 'nan'])
        with self.assertRaises(SystemExit):
            field_session.parse_args([self.folder.name, '--target', 'inf'])


class TestHelp(unittest.TestCase):
    def test_help_prints_usage(self):
        result = subprocess.run([sys.executable, '-I', os.path.abspath(MODULE), '--help'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn('usage:', result.stdout)
        self.assertIn('--duration', result.stdout)


if __name__ == '__main__':
    unittest.main()
