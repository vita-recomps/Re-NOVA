"""Soak an already-running Re:NOVA field session and track the window-title frame rate.

The game must already be started and standing in a field (for example with
tools/to-quest.py <folder> --here --until field). Each chunk drives one rotating
move (running, camera sweeps, attacks, jumps, strafing), samples the title FPS
through the kit's v3kdrive, takes its first screenshot immediately and one every
--shot-every seconds after that, and appends every sample to one structured time series under the ignored build/ path.
The session stops on its own after --duration seconds, or aborts when the game
window disappears (the game exited), the title stops carrying an FPS reading for
--stale seconds, a requested screenshot is missing, three screenshots in a row
are byte-identical (a possibly frozen scene), the driver reports it cannot post
input, or the hard --timeout cap is reached (the summary is still written with
the partial data). A stable reading (a steady
60 FPS, for example) is valid: staleness is measured from sample timestamps, not
from repeated values. The window title carries an integer FPS and a frame time in
ms; there is no frame counter, so staleness is detected by timestamps alone.

usage: python -X utf8 -I tools/field-session.py <folder with re-nova.exe>
           [--duration S] [--timeout S] [--chunk S] [--shot-every S]
           [--stale S] [--target FPS] [--exe NAME] [--player N] [--out DIR] [--close]
         (the game must already be running: v3kdrive.py <folder> --exe re-nova.exe start)
         --duration: soak length in seconds (default 900); the session ends on its own
         --timeout: hard wall-clock cap, at least --duration (default duration + 600)
         --chunk: seconds per driver chunk, bounding one v3kdrive call (default 12)
         --shot-every: seconds between screenshots; 0 disables them (default 30)
         --stale: abort when the title carries no FPS for this many seconds (default 10)
         --target: the frame rate the session should hold (default 60)
         --exe / --player: the front end and its Ad Hoc Play copy, as in v3kdrive
         --out: output folder, kept under the ignored build/, new or empty (default
         build/field-session/<stamp>)
         --close: close the game gracefully (v3kdrive close) after the summary; by
           default the game is left running and the saves are untouched
       exit codes: 0 completed (see the verdict); 1 usage, preflight or driver error;
         2 game exited; 3 stale or no FPS; 4 timeout.
"""
import argparse
import csv
import hashlib
import math
import os
import re
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DRIVE = os.path.join(HERE, '..', 'third_party', 'recomp', 'tools', 'v3kdrive.py')
REPO = os.path.dirname(HERE)
BUILD = os.path.join(REPO, 'build')

# the same window-title shape v3kdrive parses: "... | <name> | 60 FPS (16 ms) | 960x544 | ..."
TITLE_RE = re.compile(r"\| (?:\S+) \| (\d+) FPS \((\d+) ms\) \| (\d+)x(\d+)")
TITLE_ID_RE = re.compile(r"\([A-Z]{4}\d{5}\)")

# field moves, from the controls the training and quest routes already use: the left stick
# walks, the right stick turns the camera, L locks on, Square attacks, Triangle guards,
# Cross jumps. No Start/Select, so no menus open and no save is touched.
MOVES = (
    ('run-around', (('hold:ls_up', 3.0), ('wait', 0.6), ('hold:ls_up+ls_right', 1.5),
                    ('wait', 0.4), ('hold:ls_down', 1.2))),
    ('camera-sweep', (('hold:rs_right', 2.0), ('wait', 0.5), ('hold:rs_left', 2.0),
                      ('wait', 0.5), ('hold:rs_up', 0.6), ('hold:rs_down', 0.6))),
    ('attack', (('l', 0.4), ('square*3', 1.8), ('wait', 0.6), ('square*3', 1.8),
                ('triangle', 0.5), ('wait', 1.2), ('square*2', 1.4))),
    ('jump-run', (('hold:ls_up', 1.6), ('cross', 0.5), ('wait', 0.6),
                  ('hold:ls_up+ls_left', 1.6), ('square*2', 1.4))),
    ('strafe-turn', (('hold:ls_left', 1.5), ('hold:rs_right', 1.0), ('wait', 0.3),
                     ('hold:ls_right', 1.5), ('hold:rs_left', 1.0))),
)


def parse_title(title):
    """(fps, ms, width, height) from a game window title, or None without an FPS reading."""
    match = TITLE_RE.search(title or '')
    if not match:
        return None
    fps, ms, width, height = match.groups()
    return int(fps), int(ms), int(width), int(height)


def estimate_steps(steps):
    """rough wall-clock seconds a v3kdrive step list takes (taps 0.45 s, holds +0.15 s)."""
    total = 0.0
    for step in steps:
        if step.startswith('hold:'):
            total += int(step.split(':')[2]) / 1000.0 + 0.15
        elif step.startswith('wait '):
            total += int(step.split()[1]) / 1000.0
        elif step.startswith('frame:'):
            total += 0.5
        elif not step.startswith('mark:'):
            _, _, count = step.partition('*')
            total += (int(count) if count else 1) * 0.45
    return total


def chunk_steps(index, chunk, shot_path=None):
    """one chunk: a move label, an optional screenshot, its move, padded with a wait to the chunk."""
    name, segments = MOVES[index % len(MOVES)]
    steps = [f'mark:{name}']
    if shot_path:
        steps.append(f'frame:{shot_path}')
    total = estimate_steps(steps)
    for spec, seconds in segments:
        if spec.startswith('hold:'):
            step = f'{spec}:{int(round(seconds * 1000))}'
        elif spec == 'wait':
            step = f'wait {int(round(seconds * 1000))}'
        else:
            step = spec
        steps.append(step)
        total += estimate_steps([step])
        if total >= chunk:
            break
    if total < chunk:
        pad = max(1, int(round((chunk - total) * 1000)))
        if pad > 0:
            steps.append(f'wait {pad}')
    return steps


def read_chunk_csv(path, offset):
    """v3kdrive's FPS rows (t relative to the chunk) as absolute-time dicts; bad rows skipped."""
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, newline='', encoding='utf-8') as handle:
        for row in csv.reader(handle):
            if len(row) < 4:
                continue
            try:
                rel, fps, ms = float(row[0]), int(row[2]), int(row[3])
            except ValueError:
                continue
            if not math.isfinite(rel):
                continue
            rows.append({'t': offset + rel, 'label': row[1], 'fps': fps, 'ms': ms,
                         'width': int(row[4]) if len(row) > 4 and row[4].isdigit() else None,
                         'height': int(row[5]) if len(row) > 5 and row[5].isdigit() else None})
    return rows


def worst_window(rows, window=10.0):
    """the lowest mean FPS over any 10 s slice; slices are scored once the series has
    covered the window and hold at least two samples, and a series shorter than the
    window falls back to its overall mean."""
    if not rows:
        return None
    if len(rows) == 1 or rows[-1]['t'] - rows[0]['t'] < window:
        return sum(row['fps'] for row in rows) / len(rows)
    worst, head, total = None, 0, 0.0
    for i, row in enumerate(rows):
        total += row['fps']
        while rows[head]['t'] < row['t'] - window:
            total -= rows[head]['fps']
            head += 1
        if row['t'] - rows[0]['t'] < window or i == head:
            continue
        mean = total / (i - head + 1)
        if worst is None or mean < worst:
            worst = mean
    if worst is None:
        return sum(row['fps'] for row in rows) / len(rows)
    return worst


def summarize(rows, target, end, start=None):
    """the session's performance summary; `start` and `end` are the wall-clock seconds the
    session began and stopped, so the first and last gaps are measured too."""
    summary = {'samples': 0, 'verdict': 'no FPS data'}
    if not rows:
        return summary
    times = [row['t'] for row in rows]
    first = times[0] - start if start is not None else 0.0
    gaps = [first] + [b - a for a, b in zip(times, times[1:])] + [end - times[-1]]
    fpss = [row['fps'] for row in rows]
    frames = sorted(row['ms'] for row in rows)
    summary.update({
        'samples': len(rows),
        'span': times[-1] - times[0],
        'mean': statistics.mean(fpss),
        'median': statistics.median(fpss),
        'min': min(fpss),
        'p95_frame': frames[min(len(frames) - 1, int(0.95 * len(frames)))],
        'below': sum(1 for fps in fpss if fps < target - 5) / len(fpss),
        'worst': worst_window(rows),
        'max_gap': max(gaps),
    })
    stable = summary['worst'] >= target - 5 and summary['below'] <= 0.05
    summary['verdict'] = (f'STABLE at ~{target:.0f} FPS' if stable else
                          f"BELOW TARGET (worst 10 s window {summary['worst']:.1f} FPS)")
    return summary


class Driver:
    """the kit's v3kdrive, scoped to one folder and front end."""

    def __init__(self, folder, exe, player):
        self.folder, self.exe, self.player = folder, exe, player

    def _cmd(self, *args):
        cmd = [sys.executable, '-X', 'utf8', '-I', DRIVE, self.folder, '--exe', self.exe]
        if self.player != 1:
            cmd += ['--player', str(self.player)]
        return cmd + list(args)

    def window(self):
        """the game window's title, or None when this folder's game is not showing one."""
        result = subprocess.run(self._cmd('title'), capture_output=True,
                                encoding='utf-8', errors='replace', timeout=30)
        for line in result.stdout.splitlines():
            _, _, title = line.partition(' ')
            if 'FPS' in title or TITLE_ID_RE.search(title):
                return title
        return None

    def run(self, steps, csv_path, timeout):
        result = subprocess.run(self._cmd('run', steps, csv_path),
                                capture_output=True, encoding='utf-8',
                                errors='replace', timeout=timeout)
        return result.returncode, (result.stdout + result.stderr).strip()

    def close(self):
        subprocess.run(self._cmd('close'), capture_output=True, encoding='utf-8',
                       errors='replace', timeout=60)


class Soak:
    """the soak itself; driver and clock are injectable so unit tests never touch a game."""

    def __init__(self, folder, exe='re-nova.exe', player=1, duration=900.0, timeout=None,
                 chunk=12.0, shot_every=30.0, stale=10.0, target=60.0, out='.', close=False,
                 driver=None, clock=time):
        self.driver = driver if driver is not None else Driver(folder, exe, player)
        self.clock = clock
        self.duration, self.chunk, self.stale, self.target = duration, chunk, stale, target
        self.timeout = duration + 600.0 if timeout is None else timeout
        self.shot_every, self.out, self.close = shot_every, out, close
        self.chunks = 0
        self.screenshots = 0
        self.series = []
        self.session_wall = None
        self.last_shot_digest = None
        self.frozen_shots = 0

    def run(self):
        if os.path.isdir(self.out) and os.listdir(self.out):
            sys.exit('field-session: refusing to append to the non-empty output '
                     f'folder {self.out} (it would hold duplicate v3kdrive CSV); '
                     'use a new --out')
        os.makedirs(os.path.join(self.out, 'shots'), exist_ok=True)
        os.makedirs(os.path.join(self.out, 'chunks'), exist_ok=True)
        self.session_wall = self.clock.time()
        if self.driver.window() is None:
            return self._finish('no game window; start the game first '
                                '(v3kdrive.py <folder> --exe re-nova.exe start)', 1)
        start = self.clock.monotonic()
        reason, code = None, 0
        next_shot = 0.0 if self.shot_every > 0 else None
        while True:
            elapsed = self.clock.monotonic() - start
            if elapsed >= self.duration:
                break
            if elapsed >= self.timeout:
                reason, code = f'timeout after {elapsed:.0f} s', 4
                break
            self.chunks += 1
            if self.driver.window() is None:
                reason, code = f'game exited at {elapsed:.1f} s', 2
                break
            shot_path = None
            if next_shot is not None and elapsed >= next_shot:
                shot_path = os.path.join(self.out, 'shots',
                                         f'{self.screenshots:04d}-t{elapsed:07.1f}s.png')
                next_shot += self.shot_every
            steps = chunk_steps(self.chunks - 1, self.chunk, shot_path)
            csv_path = os.path.join(self.out, 'chunks', f'chunk-{self.chunks:03d}.csv')
            offset = self.clock.time()
            try:
                return_code, text = self.driver.run(','.join(steps), csv_path,
                                                    min(self.chunk + 60.0,
                                                        self.timeout - elapsed))
            except subprocess.TimeoutExpired:
                rows = read_chunk_csv(csv_path, offset)
                self.series.extend(rows)
                print(f'{elapsed:6.1f}s chunk {self.chunks:03d} timed out '
                      f'({len(rows)} partial samples kept)')
                reason, code = f'driver call timed out during chunk {self.chunks}', 4
                break
            rows = read_chunk_csv(csv_path, offset)
            self.series.extend(rows)
            note = f', shot {os.path.basename(shot_path)}' if shot_path else ''
            print(f'{elapsed:6.1f}s chunk {self.chunks:03d} ({len(rows)} samples{note})')
            if 'input: posted keys' in text:
                reason, code = (f'chunk {self.chunks}: v3kdrive reported "input: posted keys" '
                                '(no stick input possible)', 1)
                break
            if shot_path:
                if not os.path.isfile(shot_path):
                    reason, code = (f'requested screenshot '
                                    f'{os.path.basename(shot_path)} was never written', 1)
                    break
                self.screenshots += 1
                with open(shot_path, 'rb') as handle:
                    digest = hashlib.sha256(handle.read()).hexdigest()
                repeat = digest == self.last_shot_digest
                self.frozen_shots = self.frozen_shots + 1 if repeat else 0
                self.last_shot_digest = digest
                if self.frozen_shots >= 2:
                    reason, code = (f'scene looks frozen: 3 byte-identical screenshots '
                                    f'ending at {elapsed:.1f} s', 3)
                    break
            if return_code != 0:
                if self.driver.window() is None:
                    reason, code = f'game exited at {elapsed:.1f} s', 2
                else:
                    reason, code = f'driver failed (rc {return_code}): {text}', 1
                break
            if not rows:
                title = self.driver.window()
                if title is None:
                    reason, code = f'game exited at {elapsed:.1f} s (no FPS samples)', 2
                else:
                    reading = parse_title(title)
                    detail = (f'the title now reads {reading[0]} FPS' if reading else
                              'the window title carries no FPS reading')
                    reason, code = f'no FPS samples in chunk {self.chunks}: {detail}', 3
                break
            gap = self.clock.time() - max(row['t'] for row in rows)
            if gap > self.stale:
                reason, code = f'FPS stale for {gap:.1f} s at the end of chunk {self.chunks}', 3
                break
        return self._finish(reason, code)

    def _finish(self, reason, code):
        end = self.clock.time()
        summary = summarize(self.series, self.target, end, start=self.session_wall)
        if reason:
            summary['verdict'] = f'ABORTED: {reason} ({summary["verdict"]})'
        if self.close:
            self.driver.close()
        self._write(summary)
        return code

    def _write(self, summary):
        series_path = os.path.join(self.out, 'fps.csv')
        with open(series_path, 'w', newline='', encoding='utf-8') as handle:
            writer = csv.writer(handle)
            writer.writerow(('t', 'label', 'fps', 'ms', 'width', 'height'))
            for row in self.series:
                writer.writerow((f"{row['t']:.1f}", row['label'], row['fps'], row['ms'],
                                 row['width'], row['height']))
        lines = ['field-session summary',
                 f'  chunks: {self.chunks}, screenshots: {self.screenshots}']
        if self.series:
            lines += [
                f"  FPS samples: {summary['samples']} over {summary['span']:.1f} s "
                f"(largest gap {summary['max_gap']:.1f} s)",
                f"  mean {summary['mean']:.2f}  median {summary['median']:.0f}  "
                f"min {summary['min']}  p95 frame {summary['p95_frame']} ms",
                f"  slowest 10 s window: {summary['worst']:.1f} FPS; "
                f"samples below {self.target - 5:.0f}: {100 * summary['below']:.1f}%",
            ]
        lines.append(f'  verdict: {summary["verdict"]}')
        lines.append(f'  series: {series_path}')
        text = '\n'.join(lines)
        with open(os.path.join(self.out, 'summary.txt'), 'w', encoding='utf-8') as handle:
            handle.write(text + '\n')
        print(text)


def ensure_under_build(path):
    """the output must stay inside the ignored build/ folder."""
    resolved = os.path.normcase(os.path.realpath(path))
    build = os.path.normcase(os.path.realpath(BUILD))
    if not resolved.startswith(build + os.sep):
        sys.exit(f'field-session: --out must be inside the ignored build/ folder (got {path})')


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog='tools/field-session.py',
        description='Soak a running Re:NOVA field session and track the title FPS.',
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('folder', help='the folder with re-nova.exe, as started by v3kdrive')
    parser.add_argument('--duration', type=float, default=900.0,
                        help='soak seconds, then the session ends on its own (default 900)')
    parser.add_argument('--timeout', type=float,
                        help='hard wall-clock cap, at least --duration (default duration + 600)')
    parser.add_argument('--chunk', type=float, default=12.0,
                        help='seconds per driver chunk, bounding one v3kdrive call (default 12)')
    parser.add_argument('--shot-every', type=float, default=30.0,
                        help='seconds between screenshots, 0 disables them (default 30)')
    parser.add_argument('--stale', type=float, default=10.0,
                        help='abort when the title carries no FPS for this many seconds (default 10)')
    parser.add_argument('--target', type=float, default=60.0,
                        help='the frame rate the session should hold (default 60)')
    parser.add_argument('--exe', default='re-nova.exe', help='front end executable (default re-nova.exe)')
    parser.add_argument('--player', type=int, default=1,
                        help='Ad Hoc Play copy, 1-4 (default 1)')
    parser.add_argument('--out', help='output folder under build/, new or empty (default build/field-session/<stamp>)')
    parser.add_argument('--close', action='store_true',
                        help='close the game gracefully after the summary; default leaves it running')
    args = parser.parse_args(argv)
    if args.duration <= 0 or args.chunk <= 0 or args.stale <= 0:
        parser.error('--duration, --chunk and --stale must be positive')
    finite = {'--duration': args.duration, '--chunk': args.chunk,
              '--stale': args.stale, '--shot-every': args.shot_every,
              '--target': args.target}
    if args.timeout is not None:
        finite['--timeout'] = args.timeout
    bad = sorted(name for name, value in finite.items() if not math.isfinite(value))
    if bad:
        parser.error(f'{", ".join(bad)} must be finite numbers')
    if args.shot_every < 0:
        parser.error('--shot-every must be 0 or positive')
    if not 1 <= args.player <= 4:
        parser.error('--player must be 1, 2, 3 or 4')
    if args.timeout is not None and args.timeout < args.duration:
        parser.error('--timeout must be at least --duration')
    if not os.path.isdir(args.folder):
        parser.error(f'{args.folder} is not a folder')
    if not os.path.isfile(os.path.join(args.folder, args.exe)):
        parser.error(f'{args.exe} is not in {args.folder}')
    if args.out is None:
        stamp = time.strftime('%Y%m%d-%H%M%S', time.gmtime())
        args.out = os.path.join(REPO, 'build', 'field-session', stamp)
    return args


def main(argv=None):
    args = parse_args(argv)
    out = os.path.abspath(args.out)
    ensure_under_build(out)
    if ',' in out:
        sys.exit('field-session: --out must not contain commas (they separate v3kdrive steps)')
    soak = Soak(args.folder, exe=args.exe, player=args.player, duration=args.duration,
                timeout=args.timeout, chunk=args.chunk, shot_every=args.shot_every,
                stale=args.stale, target=args.target, out=out, close=args.close)
    try:
        return soak.run()
    except subprocess.TimeoutExpired:
        print('field-session: a driver call timed out', file=sys.stderr)
        return 1
    except OSError as error:
        print(f'field-session: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
