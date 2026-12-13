"""Build the standalone arm64 Re:NOVA APK. See docs/android.md for prerequisites."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
FORK = ROOT / 'third_party/vita3k'
KIT = ROOT / 'third_party/recomp/tools'
APP = FORK / 'vita3k/game-frontend/android'
OUT = ROOT / 'build/android'
GAME = json.loads((ROOT / 'game.json').read_text(encoding='utf-8'))
LIBS = ('re-nova', 'hook_impl', 'main_hook', 'file_redirect_hook', 'gsl_alloc_hook')


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def verify(apk):
    with zipfile.ZipFile(apk) as package:
        names = set(package.namelist())
        required = {f'lib/arm64-v8a/lib{name}.so' for name in (*LIBS, 'zig', 'python-launcher')}
        if required - names:
            sys.exit(f'Missing APK libraries: {sorted(required - names)}')
        data = package.read('assets/buildtools.zip')
        stamp = json.loads(package.read('assets/buildtools.json'))
        if hashlib.sha256(data).hexdigest() != stamp['zip_sha256']:
            sys.exit('Build tools checksum mismatch')
        with zipfile.ZipFile(io.BytesIO(data)) as tools:
            names.update(tools.namelist())
            for path in ['game.json', *GAME['recomp_overrides'].values()]:
                if tools.read(path) != (ROOT / path).read_bytes():
                    sys.exit(f'Stale build input: {path}')
            modules = json.loads(tools.read('native-build.json'))['modules']
            if modules != stamp['native_modules'] or set(modules) != set(GAME['modules']):
                sys.exit('Unexpected module manifest')
        for name in names:
            if (Path(name).name.lower().startswith('ssd_aot_') or
                    name.lower().endswith(('.cpk', '.elf', '.self', '.pup', '.rif', '/eboot.bin', '/work.bin'))):
                sys.exit(f'Unexpected payload: {name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ndk', type=Path, required=True)
    parser.add_argument('--native-bin', type=Path, help='reuse an NDK build output bin directory')
    parser.add_argument('--tools', type=Path, help='reuse android-build-tools.py output')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--release', action='store_true')
    parser.add_argument('--version', default='0.1.0-dev')
    parser.add_argument('--code', type=int, default=1)
    args = parser.parse_args()
    if args.release and not all(os.getenv('ANDROID_' + key) for key in
                                ('KEYSTORE', 'KEYSTORE_PASSWORD', 'KEY_ALIAS')):
        parser.error('Release builds require the Android signing environment')
    ndk = args.ndk.resolve()
    strip = next((p for p in (ndk / 'toolchains/llvm/prebuilt').glob('*/bin/llvm-strip*')
                  if p.name in ('llvm-strip', 'llvm-strip.exe')), None)
    if not strip:
        parser.error('Cannot find llvm-strip in the NDK')
    OUT.mkdir(parents=True, exist_ok=True)
    obj = OUT / 'native'
    if not args.native_bin:
        if sys.version_info < (3, 12):
            parser.error('The Vita3K language generator needs Python 3.12 or later')
        run('cmake', '-S', FORK, '-B', obj, '-G', 'Ninja',
            f'-DPython3_EXECUTABLE={sys.executable}',
            f'-DCMAKE_TOOLCHAIN_FILE={ndk}/build/cmake/android.toolchain.cmake',
            '-DANDROID_ABI=arm64-v8a', '-DANDROID_PLATFORM=28', '-DCMAKE_BUILD_TYPE=RelWithDebInfo',
            '-DVITA3K_GAMES_ONLY=ON', '-DUSE_DISCORD_RICH_PRESENCE=OFF')
        run('cmake', '--build', obj, '--target', GAME['id'], '-j', str(args.jobs))
    native = (args.native_bin or obj / 'bin').resolve()
    tools = (args.tools or OUT / 'buildtools').resolve()
    if not args.tools:
        run(sys.executable, '-I', KIT / 'android-build-tools.py', KIT / 'android-build-tools.json',
            tools, '--ndk', ndk, '--project', ROOT, '--cache', OUT / 'downloads')
    variant = 'release' if args.release else 'debug'
    package = GAME['android_package'] + ('' if args.release else '.debug')
    wrapper = FORK / 'android/gradlew'
    gradle = [wrapper.with_suffix('.bat')] if os.name == 'nt' else ['bash', wrapper]
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        jni = Path(tmp) / 'arm64-v8a'
        jni.mkdir()
        for lib in LIBS:
            filename = f'lib{lib}.so'
            run(strip, '--strip-debug', '-o', jni / filename, native / filename)
        run(*gradle, '-p', APP, 'assemble' + variant.title(), '-Pgame=' + GAME['id'],
            '-PapplicationId=' + package, '-PappName=Re:NOVA', '-PversionName=' + args.version,
            f'-PversionCode={args.code}', f'-PjniLibsDir={tmp}', f'-PbuildToolsDir={tools}')
    apk = APP / f'build/outputs/apk/{variant}/game-frontend-{variant}.apk'
    verify(apk)
    output = OUT / f're-nova-{variant}.apk'
    shutil.copyfile(apk, output)
    print(f'{package}  {output}')


if __name__ == '__main__':
    main()
