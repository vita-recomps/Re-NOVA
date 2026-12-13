"""Windows packaging entry point for Re:NOVA.

release  the player's folder, made by the kit's make-setup.py from a built
         front end, then checked for its payload and forbidden files
check    a folder that already exists, checked without building anything

The wrapper runs the kit's scripts and checks their result. It never
copies game data itself. The kit downloads the toolchain and the
embedded Python on cache misses. Nothing derived from the game or the
firmware may appear in a release, and the check is the last gate before
a folder is shared. The kit's make-setup.py build deletes any existing
output directory, so the wrapper refuses a preexisting --out.

usage
  python -I tools/build-windows.py release --bin DIR --out DIR [--zip]
  python -I tools/build-windows.py check DIR
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT_TOOLS = ROOT / 'third_party' / 'recomp' / 'tools'
GAME_ID = 're-nova'
DEFAULT_LOCK = KIT_TOOLS / 'setup-windows.json'

# Files a release must never carry. This is the kit's list widened with the
# game's own archive and text formats and the names tied to the English
# patch, which the setup downloads during the install, never before it.
# rePatch is refused only as a directory, modules and notes that merely
# carry the name in a file are legitimate.
FORBIDDEN = re.compile(
    r'(?i)(\.(elf|self|suprx|pkg|pup|rif|vpk|psarc|cpk|rmd|'
    r'aif|gxt|gxp|mp4|zip|log|bin)$'
    r'|(^|/)repatch/|work\.bin|elfdumps|savedata|ssd_aot_|novatools|arks-layer)')

# The embedded Python may carry only its stdlib zips, python312.zip and
# any python<digits>.zip, nothing else under setup/python is exempt.
PYTHON_ZIP = re.compile(r'(?i)^python[0-9]+\.zip$')

# The payload a release folder must hold before it is shared. A release
# builds the game from the player's dump, so it carries no compiled
# modules and every entry must be a regular file.
RELEASE_PAYLOAD = (
    're-nova.exe',
    'README.txt',
    'COPYING.txt',
    'setup/python/python.exe',
    'setup/native-build.json',
    'setup/kit/game/game.json',
    'setup/kit/game/overrides/eboot.json',
    'setup/kit/tools/setup.py',
    'setup/kit/tools/setupgui.py',
    'setup/kit/tools/nova_translation.py',
    'setup/toolchain/toolchain.json',
    'setup/toolchain/zig/zig.exe',
)


def find_forbidden(root):
    """The forbidden files under root, as folder-relative paths."""
    root = Path(root)
    bad = []
    for dirpath, _dirs, files in os.walk(root):
        rel = os.path.relpath(dirpath, root).replace(os.sep, '/')
        for name in files:
            path = name if rel == '.' else f'{rel}/{name}'
            if rel == 'setup/python' and PYTHON_ZIP.match(name):
                continue
            if FORBIDDEN.search(path):
                bad.append(path)
    return sorted(bad)


def missing_payload(root):
    """The payload entries that root does not hold as regular files."""
    root = Path(root)
    return [rel for rel in RELEASE_PAYLOAD if not (root / rel).is_file()]


def refuse_existing_out(out, make_zip=False):
    """Refuse a preexisting --out or sibling ZIP, the kit deletes its out."""
    if os.path.lexists(out):
        return f'{out} already exists, the kit would delete it, pick a new name'
    if make_zip:
        zip_path = Path(str(out) + '.zip')
        if os.path.lexists(zip_path):
            return f'{zip_path} already exists, pick a new name'
    return ''


def release_command(project, bin_dir, out, lock):
    """The kit's make-setup.py command line for a player's release folder."""
    return [sys.executable, '-I', str(KIT_TOOLS / 'make-setup.py'), 'build', str(lock),
            '--project', str(project), '--bin', str(bin_dir), '--out', str(out)]


def check_folder(path):
    """Validate one release folder and return the exit code."""
    problems = []
    missing = missing_payload(path)
    if missing:
        problems.append('missing payload entries, ' + ', '.join(missing))
    bad = find_forbidden(path)
    if bad:
        problems.append('forbidden files, ' + ', '.join(bad[:10]))
    if problems:
        print('\n'.join(problems))
        return 1
    print(f'{path} is clean')
    return 0


def package_release(bin_dir, out, make_zip=False, project=ROOT, lock=DEFAULT_LOCK,
                    runner=subprocess.run):
    """Build the release folder with the kit, check it, then optionally zip."""
    out = Path(os.path.abspath(out))
    problem = refuse_existing_out(out, make_zip)
    if problem:
        print(problem)
        return 1
    exe = Path(bin_dir) / f'{GAME_ID}.exe'
    if not exe.is_file():
        print(f'no {exe.name} in {bin_dir}, build the front end first')
        return 1
    done = runner(release_command(project, bin_dir, Path(out), lock))
    if done.returncode:
        return done.returncode
    if check_folder(out):
        return 1
    if make_zip:
        shutil.make_archive(str(out), 'zip', root_dir=str(Path(out).parent),
                            base_dir=Path(out).name)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog='build-windows.py',
        description='Package the Re:NOVA Windows release with the shared kit')
    subs = parser.add_subparsers(dest='command', required=True)

    release = subs.add_parser('release', help="make the player's folder with the kit")
    release.add_argument('--bin', required=True, help='the built front end folder')
    release.add_argument('--out', required=True)
    release.add_argument('--zip', action='store_true')

    check = subs.add_parser('check', help='check a folder without building anything')
    check.add_argument('path')

    args = parser.parse_args(argv)
    if args.command == 'check':
        return check_folder(args.path)
    if os.name != 'nt':
        sys.exit('this command packages for Windows and must run on Windows')
    return package_release(args.bin, args.out, args.zip)


if __name__ == '__main__':
    sys.exit(main())
