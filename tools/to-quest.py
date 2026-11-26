"""Drive a running re-nova.exe by recognising screens: from boot through Continue and the save
dialogs into the game, then through dialogue, help panels and loading until the player has control.
Each step presses a button only when the screen shows what that step expects (a reference region
matched against a screenshot), so loading times and menu timing don't matter.

usage: python -X utf8 -I tools/to-quest.py <folder with re-nova.exe> [--shots DIR] [--from-title]
           [--until field|title] [--timeout S]
         (the game must already be started: v3kdrive.py <folder> --exe re-nova.exe start)
         default: boot -> title -> Continue -> slot 1 -> loaded -> advance until the field HUD
         --from-title: skip the boot movie wait (the title menu is already up)
         --here: only advance, from whatever the game shows now
       python -I tools/to-quest.py --capture <screen> <screenshot>   (set a reference)
       python -I tools/to-quest.py --which <screenshot>              (name the screens it matches)

The references are screenshots of the game, so they live in the ignored build/screens/ folder.
Buttons: Circle confirms and advances the game's own dialogue and choices; Cross closes help panels
and confirms the system dialogs (Vita3K's enter button is Cross); Select skips the story movie.
"""
import os
import subprocess
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DRIVE = os.path.join(HERE, '..', 'third_party', 'recomp', 'tools', 'v3kdrive.py')
REF_DIR = os.path.join('build', 'screens')

# screens, recognised by regions (960x544 coordinates) of a reference screenshot whose mean absolute
# pixel difference must stay under the limit
SCREENS = {
    'title': [(400, 412, 560, 508), (880, 515, 960, 544)],   # the menu (cursor on Continue), "ver. 1.05"
    'load_list': [(18, 40, 68, 90)],                          # the system Load dialog's x button
    'load_confirm': [(130, 225, 830, 265), (140, 420, 820, 472)],  # "Do you want to load..." No / Yes
    'load_done': [(130, 225, 830, 265), (320, 420, 640, 472)],     # "Loading complete." OK
    'loading': [(760, 445, 940, 475)],                       # "NOW LOADING"
    'panel': [(820, 120, 940, 146)],                         # a help panel's "x Close"
    'notice': [(628, 122, 712, 144)],                        # the hub's update notices' "x Close"
    # a speaker's message over the field (the plate's right end, the box's right edge): the HUD is up, but the
    # game waits for Circle
    'radio': [(380, 6, 404, 30), (780, 40, 796, 160)],
    # the action palette bottom right (the HUD's other parts are translucent over the scene)
    'field': [(860, 455, 960, 535)],
}
LIMIT = 18.0


def drive(folder, *args):
    return subprocess.run([sys.executable, '-X', 'utf8', '-I', DRIVE, folder, '--exe', 're-nova.exe', *args],
                          capture_output=True, text=True)


def press(folder, steps):
    r = drive(folder, 'run', steps, os.devnull)
    if r.returncode:
        sys.exit(f'to-quest: the driver failed: {(r.stdout + r.stderr).strip()}')


def load(path):
    return Image.open(path).convert('RGB').resize((960, 544))


def screen(folder, path):
    if os.path.exists(path):
        os.remove(path)
    press(folder, f'shot:{path}')
    for _ in range(25):
        if os.path.exists(path):
            break
        time.sleep(0.2)
    return load(path)


_refs = {}


def matches(img, name):
    if name not in _refs:
        ref_path = os.path.join(REF_DIR, name + '.png')
        if not os.path.exists(ref_path):
            sys.exit(f'to-quest: no reference {ref_path} (capture it with --capture {name} <png>)')
        _refs[name] = load(ref_path)
    ref = _refs[name]
    for box in SCREENS[name]:
        a, b = img.crop(box).tobytes(), ref.crop(box).tobytes()
        if sum(abs(x - y) for x, y in zip(a, b)) / len(a) > LIMIT:
            return False
    return True


def which(img):
    return [n for n in SCREENS if os.path.exists(os.path.join(REF_DIR, n + '.png')) and matches(img, n)]


class Run:
    def __init__(self, folder, shots):
        self.folder, self.shots, self.n = folder, shots, 0
        os.makedirs(shots, exist_ok=True)

    def look(self):
        self.n += 1
        img = screen(self.folder, os.path.join(self.shots, 'now.png'))
        return img, which(img)

    def keep(self, img, name):
        img.save(os.path.join(self.shots, f'{self.n:03d}-{name}.png'))

    def wait_for(self, name, timeout, nudge=None, every=5.0, also=()):
        """until the screen is `name` (or one of `also`); with nudge, press it every `every`
        seconds meanwhile. Returns the name seen."""
        start, last = time.time(), 0.0
        while time.time() - start < timeout:
            img, seen = self.look()
            hit = next((n for n in (name, *also) if n in seen), None)
            if hit:
                self.keep(img, hit)
                print(f'{time.time() - start:5.1f}s {hit}')
                return hit
            if nudge and time.time() - last > every:
                press(self.folder, nudge)
                last = time.time()
            time.sleep(0.5)
        img, seen = self.look()
        self.keep(img, 'timeout')
        sys.exit(f'to-quest: no {name} after {timeout} s (the screen matches {seen or "nothing known"}; '
                 f'{self.shots}/{self.n:03d}-timeout.png)')

    def advance(self, until, timeout):
        """help panel -> Cross, loading -> wait; anything else (dialogue, cutscenes, the game's
        own choices, whose default is taken) -> Circle, and Select now and then for story movies.
        The dialogue box is translucent, so it isn't recognised: it simply gets Circle. Stops when
        the screen is `until`."""
        start, idle = time.time(), 0
        while time.time() - start < timeout:
            img, seen = self.look()
            if until in seen and 'radio' not in seen:
                self.keep(img, until)
                print(f'{time.time() - start:5.1f}s {until}')
                return img
            if 'radio' in seen:
                press(self.folder, 'circle,wait 400')
                idle = 0
            elif 'panel' in seen or 'notice' in seen:
                self.keep(img, 'panel')
                press(self.folder, 'cross,wait 800')
                idle = 0
            elif 'loading' in seen:
                time.sleep(1)
            else:
                idle += 1
                if idle % 10 == 0:
                    self.keep(img, 'other')
                press(self.folder, 'select' if idle % 12 == 0 else 'circle')
        img, seen = self.look()
        self.keep(img, 'timeout')
        sys.exit(f'to-quest: no {until} after {timeout} s (the screen matches {seen or "nothing known"})')


def main():
    args = sys.argv[1:]
    if args[:1] == ['--capture'] and len(args) == 3:
        os.makedirs(REF_DIR, exist_ok=True)
        load(args[2]).save(os.path.join(REF_DIR, args[1] + '.png'))
        print(f'reference {args[1]} <- {args[2]}')
        return
    if args[:1] == ['--which'] and len(args) == 2:
        print(which(load(args[1])) or 'nothing known')
        return
    if not args or args[0].startswith('-'):
        print(__doc__)
        sys.exit(2)
    folder = args[0]

    def opt(name, default):
        return args[args.index(name) + 1] if name in args else default

    run = Run(folder, opt('--shots', os.path.join('build', 'to-quest')))
    until = opt('--until', 'field')
    timeout = float(opt('--timeout', '900'))
    t0 = time.time()
    if '--here' in args:
        run.advance(until, timeout)
        print(f'to-quest: {until} after {time.time() - t0:.0f} s')
        return
    seen = None
    if '--from-title' not in args:
        # the opening movie: Start skips it, then the title screen; Start again opens the menu
        # (and on the menu, Start may confirm Continue already)
        seen = run.wait_for('title', 150, nudge='start', every=6, also=('load_list',))
    if until == 'title':
        return
    if seen != 'load_list':
        # the menu's cursor rests on Continue when a save exists
        time.sleep(1)
        press(folder, 'circle')
        run.wait_for('load_list', 30, nudge='circle', every=6)
    press(folder, 'cross')                      # slot 1
    run.wait_for('load_confirm', 15)
    press(folder, 'right,wait 500,cross')       # Yes
    run.wait_for('load_done', 30)
    press(folder, 'cross')
    run.advance(until, timeout)
    print(f'to-quest: {until} after {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
