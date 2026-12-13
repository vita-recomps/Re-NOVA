"""Drive a running re-nova.exe by recognising screens: from boot through Continue and the save
dialogs into the game, then through dialogue, help panels and loading until the player has control.
Each step presses a button only when the screen shows what that step expects (a reference region
matched against a screenshot), so loading times and menu timing don't matter.

usage: python -X utf8 -I tools/to-quest.py <folder with re-nova.exe> [--shots DIR] [--from-title]
           [--until DESTINATION] [--timeout S] [--exe NAME] [--player N]
         (the game must already be started: v3kdrive.py <folder> --exe re-nova.exe start)
         default: boot -> title -> Continue -> slot 1 -> loaded -> advance until the field HUD
         --until wastelands: wait for the Steel Wastelands 1 spawn minimap and the field HUD
         --until water_rig, flame_highlands, ancient_city, large_spire, or nova_interior:
           use the sweep-hub save and Quest Gate
         --exe Vita3K.exe: drive a running upstream Vita3K install for comparison
         --from-title: skip the boot movie wait (the title menu is already up)
         --here: only advance, from whatever the game shows now
       python -I tools/to-quest.py --capture <screen> <screenshot>   (set a reference)
       python -I tools/to-quest.py --which <screenshot>              (name the screens it matches)

The references are screenshots of the game, so they live in the ignored build/screens/ folder.
The route uses the confirm layout logged by Re:NOVA. With an older build or upstream Vita3K, it
uses Circle for the game's menus and Cross for Vita system dialogs. Select skips the story movie.
"""
import importlib.util
import os
import re
import subprocess
import sys
import time

from PIL import Image, ImageChops, ImageStat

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
    # The opaque button on the action palette. The surrounding palette changes with state.
    'field': [(862, 489, 904, 535)],
    # Steel Wastelands 1 at spawn: the minimap, around the animated player marker
    'wastelands': [(813, 7, 953, 55), (813, 86, 953, 146)],
    # Gran Water Rig 2 at spawn: the minimap, around the animated player marker
    'water_rig': [(813, 7, 953, 56), (813, 87, 953, 146)],
    'flame_highlands': [(813, 7, 953, 56), (813, 87, 953, 146)],
    'ancient_city': [(813, 7, 953, 56), (813, 87, 953, 146)],
    'large_spire': [(813, 7, 953, 56), (813, 87, 953, 146)],
    'nova_interior': [(813, 7, 953, 56), (813, 87, 953, 146)],
    'quest_gate': [(173, 183, 356, 209)],
    'rig_help': [(27, 121, 181, 145), (852, 122, 929, 144)],
    'rig_map': [(12, 102, 90, 123), (12, 131, 132, 152), (6, 515, 244, 535)],
    'rig_base': [(130, 103, 186, 120), (24, 130, 180, 153)],
    'rig_list': [(75, 104, 241, 120), (18, 130, 297, 152)],
    'flame_list': [(75, 104, 241, 120), (18, 130, 297, 152)],
    'city_list': [(75, 104, 241, 120), (18, 130, 297, 152)],
    'spire_list': [(75, 104, 241, 120), (18, 130, 297, 152)],
    'interior_list': [(75, 104, 241, 120), (18, 130, 297, 152)],
    'rig_difficulty': [(6, 516, 224, 534)],                   # prompt, independent of the available difficulties
    'rig_party': [(15, 103, 135, 122), (15, 133, 112, 151)],
    'rig_confirm': [(364, 204, 595, 224), (396, 270, 565, 329)],
}
LIMIT = 18.0
QUEST_ROUTES = {
    'water_rig': (3, 'rig_list'),
    'flame_highlands': (5, 'flame_list'),
    'ancient_city': (6, 'city_list'),
    'large_spire': (7, 'spire_list'),
    'nova_interior': (8, 'interior_list'),
}
GATE_REFS = ('quest_gate', 'rig_help', 'rig_map', 'rig_base', 'rig_difficulty',
             'rig_party', 'rig_confirm')
FIELD_ROUTES = ('wastelands', *QUEST_ROUTES)


def load(path):
    return Image.open(path).convert('RGB').resize((960, 544))


_refs = {}


def reference(name):
    if name not in _refs:
        ref_path = os.path.join(REF_DIR, name + '.png')
        if not os.path.exists(ref_path):
            sys.exit(f'to-quest: no reference {ref_path} (capture it with --capture {name} <png>)')
        _refs[name] = load(ref_path)
    return _refs[name]


def gate_offset(img):
    # The turn covers a different number of game frames under different renderer settings.
    box, = SCREENS['quest_gate']
    x0, y0, x1, y1 = box
    label = reference('quest_gate').crop(box)
    for dx in sorted(range(-x0, img.width - x1 + 1), key=abs):
        for dy in range(-18, 19):
            crop = img.crop((x0 + dx, y0 + dy, x1 + dx, y1 + dy))
            if sum(ImageStat.Stat(ImageChops.difference(crop, label)).mean) / 3 <= LIMIT:
                return dx
    return None


def matches(img, name):
    ref = reference(name)
    for box in SCREENS[name]:
        a, b = img.crop(box).tobytes(), ref.crop(box).tobytes()
        if sum(abs(x - y) for x, y in zip(a, b)) / len(a) > LIMIT:
            return False
    return True


def which(img):
    return [n for n in SCREENS if n != 'quest_gate'
            and os.path.exists(os.path.join(REF_DIR, n + '.png')) and matches(img, n)]


class Run:
    def __init__(self, folder, shots, exe, player=1):
        self.folder, self.shots, self.exe = folder, shots, exe
        self.player = player
        self.n = 0
        os.makedirs(shots, exist_ok=True)

    def buttons(self):
        """Return the physical game confirm, game cancel and Vita dialog confirm buttons."""
        if self.exe.lower() == 're-nova.exe':
            path = os.path.join(self.folder, 're-nova')
            if self.player > 1:
                path = os.path.join(path, f'player{self.player}')
            path = os.path.join(path, 'vita3k.log')
            try:
                with open(path, encoding='utf-8', errors='replace') as log:
                    layouts = re.findall(r'confirm_button: (Circle|Cross)\s*$', log.read(), re.MULTILINE)
            except FileNotFoundError:
                layouts = []
            if layouts:
                confirm = layouts[-1].lower()
                cancel = 'circle' if confirm == 'cross' else 'cross'
                return confirm, cancel, confirm
        return 'circle', 'cross', 'cross'

    def press(self, steps):
        result = subprocess.run([sys.executable, '-X', 'utf8', '-I', DRIVE,
                                 self.folder, '--exe', self.exe, '--player', str(self.player),
                                 'run', steps, os.devnull],
                                capture_output=True, text=True)
        if result.returncode:
            sys.exit(f'to-quest: the driver failed: {(result.stdout + result.stderr).strip()}')

    def look(self):
        self.n += 1
        # v3kdrive's window capture writes the full PNG before returning.
        path = os.path.join(self.shots, 'now.png')
        self.press(f'shot:{path}')
        img = load(path)
        return img, which(img)

    def keep(self, img, name):
        img.save(os.path.join(self.shots, f'{self.n:03d}-{name}.png'))

    def wait_for(self, name, timeout, nudge=None, every=5.0, also=(), nudge_on=None):
        """until the screen is `name` (or one of `also`); with nudge, press it every `every`
        seconds meanwhile. Returns the name seen."""
        start, last = time.monotonic(), float('-inf')
        while True:
            img, seen = self.look()
            now = time.monotonic()
            hit = next((n for n in (name, *also) if n in seen), None)
            if hit:
                self.keep(img, hit)
                print(f'{now - start:5.1f}s {hit}')
                return hit
            if now - start >= timeout:
                break
            if nudge and now - last > every and (nudge_on is None or nudge_on in seen):
                self.press(nudge)
                last = time.monotonic()
            time.sleep(0.5)
        self.keep(img, 'timeout')
        sys.exit(f'to-quest: no {name} after {timeout} s (the screen matches {seen or "nothing known"}; '
                 f'{self.shots}/{self.n:03d}-timeout.png)')

    def advance(self, until, timeout):
        """Dismiss help panels with cancel, wait for loading, and press confirm to advance dialogue
        and choices. Select skips story movies. Stop when the screen is `until`."""
        confirm, cancel, _ = self.buttons()
        start, idle = time.monotonic(), 0
        while True:
            img, seen = self.look()
            elapsed = time.monotonic() - start
            in_field = until not in FIELD_ROUTES or 'field' in seen
            if until in seen and 'radio' not in seen and in_field:
                self.keep(img, until)
                print(f'{elapsed:5.1f}s {until}')
                return img
            if elapsed >= timeout:
                break
            if 'radio' in seen:
                self.press(f'{confirm},wait 400')
                idle = 0
            elif 'panel' in seen or 'notice' in seen:
                self.keep(img, 'panel')
                self.press(f'{cancel},wait 800')
                idle = 0
            elif 'loading' in seen:
                time.sleep(1)
            else:
                idle += 1
                if idle % 10 == 0:
                    self.keep(img, 'other')
                self.press('select' if idle % 12 == 0 else confirm)
        self.keep(img, 'timeout')
        sys.exit(f'to-quest: no {until} after {timeout} s (the screen matches {seen or "nothing known"})')

    def face_quest_gate(self):
        # From sweep-hub's spawn, turn until the label lines up for the diagonal walk.
        self.press('hold:rs_left:700,wait 600')
        for _ in range(20):
            img, seen = self.look()
            if 'field' not in seen:
                break
            offset = gate_offset(img)
            if offset is not None and abs(offset) <= 40:
                self.keep(img, 'quest_gate')
                print(f'quest_gate (label offset {offset:+d}px)')
                return
            direction = 'rs_right' if offset is not None and offset > 40 else 'rs_left'
            fine = offset is not None and abs(offset) <= 120
            self.turn_camera(direction, fine)
        self.keep(img, 'timeout')
        sys.exit(f'to-quest: could not align with the Quest Gate ({self.shots})')

    def turn_camera(self, direction, fine):
        duration = 60 if fine else 100
        if self.exe.lower() == 'vita3k.exe':
            self.press(f'hold:{direction}:{duration},wait 600')
            return

        # A process/FPS sample can take longer than the short correction itself.
        spec = importlib.util.spec_from_file_location('v3kdrive', DRIVE)
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        driver.ROOT = self.folder
        driver.PLAYER = self.player
        driver.select_frontend(self.folder, self.exe, None)
        hwnd, _ = driver.game_window()
        if not hwnd:
            sys.exit('to-quest: the game window closed during Quest Gate alignment')
        pad = driver.Pad(hwnd)
        try:
            pad.connect()
            if fine and pad.pipe:
                # Keep a small turn active across several frames, even at low FPS.
                yaw = -0.3 if direction == 'rs_left' else 0.3
                pad.pipe.write(f'hold none\naxes 0 0 {yaw} 0\n')
                pad.pipe.flush()
                duration = 180
            else:
                pad.set([direction])
            time.sleep(duration / 1000)
        finally:
            pad.release([direction])
            if pad.pipe:
                pad.pipe.close()
        time.sleep(0.6)

    def quest_gate(self, until, timeout):
        confirm, cancel, _ = self.buttons()
        tabs, quest_list = QUEST_ROUTES[until]
        self.advance('field', timeout)
        self.face_quest_gate()
        self.press('hold:ls_up+ls_left:750,wait 450')
        # If the field is still visible, step away from the pillar and try forward again.
        state = self.wait_for('rig_help', 35, also=('rig_map', 'rig_base'),
                              nudge='hold:ls_right:260,hold:ls_up:500', every=6, nudge_on='field')
        if state == 'rig_help':
            self.press(cancel)
            state = self.wait_for('rig_map', 20, also=('rig_base',))
        if state != 'rig_base':
            self.press(confirm)
            self.wait_for('rig_base', 15)
        self.press(',wait 650,'.join(['r'] * tabs))
        self.wait_for(quest_list, 20)
        self.press(confirm)
        self.wait_for('rig_difficulty', 20)
        self.press(confirm)
        self.wait_for('rig_party', 20)
        self.press(f'down,{confirm}')
        self.wait_for('rig_confirm', 20)
        self.press(confirm)
        self.advance(until, timeout)


def main():
    args = sys.argv[1:]
    if args[:1] == ['--capture'] and len(args) == 3:
        os.makedirs(REF_DIR, exist_ok=True)
        load(args[2]).save(os.path.join(REF_DIR, args[1] + '.png'))
        print(f'reference {args[1]} <- {args[2]}')
        return
    if args[:1] == ['--which'] and len(args) == 2:
        img = load(args[1])
        seen = which(img)
        if 'field' in seen and os.path.isfile(os.path.join(REF_DIR, 'quest_gate.png')) and gate_offset(img) is not None:
            seen.append('quest_gate')
        print(seen or 'nothing known')
        return
    if not args or args[0].startswith('-'):
        print(__doc__)
        sys.exit(2)
    folder = args[0]

    def opt(name, default):
        return args[args.index(name) + 1] if name in args else default

    player = opt('--player', '1')
    if player not in ('1', '2', '3', '4'):
        sys.exit('to-quest: --player must be 1, 2, 3 or 4')
    shots = os.path.join('build', 'to-quest')
    if player != '1':
        shots = os.path.join(shots, f'player{player}')
    run = Run(folder, opt('--shots', shots), opt('--exe', 're-nova.exe'), int(player))
    until = opt('--until', 'field')
    if until not in ('field', 'title', *FIELD_ROUTES):
        sys.exit(f'to-quest: unknown destination {until}')
    run_from_here = '--here' in args
    if until in QUEST_ROUTES and run_from_here:
        sys.exit(f'to-quest: the {until} route starts by loading sweep-hub from the title')
    refs = (until,) if until in FIELD_ROUTES else ()
    if until in QUEST_ROUTES:
        refs += (*GATE_REFS, QUEST_ROUTES[until][1])
    for name in refs:
        if not os.path.isfile(os.path.join(REF_DIR, name + '.png')):
            sys.exit(f'to-quest: capture the {name} reference with --capture {name} <png>')
    timeout = float(opt('--timeout', '900'))
    t0 = time.monotonic()
    if run_from_here:
        run.advance(until, timeout)
        print(f'to-quest: {until} after {time.monotonic() - t0:.0f} s')
        return
    seen = None
    if '--from-title' not in args:
        # the opening movie: Start skips it, then the title screen; Start again opens the menu
        # (and on the menu, Start may confirm Continue already)
        seen = run.wait_for('title', 150, nudge='start', every=6, also=('load_list',))
    if until == 'title':
        return
    confirm, _, dialog_confirm = run.buttons()
    if seen != 'load_list':
        # the menu's cursor rests on Continue when a save exists
        time.sleep(1)
        run.wait_for('load_list', 60, nudge=confirm, every=6, nudge_on='title')
    run.press(dialog_confirm)                  # slot 1
    run.wait_for('load_confirm', 15)
    run.press(f'right,wait 500,{dialog_confirm}')  # Yes
    run.wait_for('load_done', 30)
    run.press(dialog_confirm)
    if until in QUEST_ROUTES:
        run.quest_gate(until, timeout)
    else:
        run.advance(until, timeout)
    print(f'to-quest: {until} after {time.monotonic() - t0:.0f} s')


if __name__ == '__main__':
    main()
