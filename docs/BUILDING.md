# Building Re:NOVA

For players, the [releases](https://github.com/vita-recomps/Re-NOVA/releases)
need no building from source: see [INSTALLING](INSTALLING.md). This guide
covers building the front end from source, installing a game into a
development folder, running tests, and packaging Windows, Linux, macOS and Android
releases.

## Contents

* [Requirements](#requirements)
* [Building from a fresh clone](#building-from-a-fresh-clone)
* [Installing your game into a build](#installing-your-game-into-a-build)
* [Running tests](#running-tests)
* [Packaging and releases](#packaging-and-releases)
* [Tools](#tools)

## Requirements

* Your own `PCSG00351` dump with update 1.05 and PS Vita firmware update
  files (`PSVUPDAT.PUP` and `PSP2UPDAT.PUP`; `third_party/recomp/tools/fetch-firmware.py`
  downloads them from Sony).
* Git and Python 3.12 with `capstone` and `pyyaml` (`pip install capstone
  pyyaml`; `pycryptodome` for SELF decryption in research tools).
* **Windows:** Visual Studio 2022 (or Build Tools) with "Desktop development
  with C++" (MSVC x64, Windows SDK, CMake, Ninja), the Vulkan SDK, and
  optionally Qt 6.11 for MSVC x64 if building Vita3K's own UI (`--games-only`
  builds `re-nova.exe` without Qt).
* **Linux x86-64:** use the Steam Linux Runtime 3.0 (sniper) SDK from the
  shared release workflow for portability, with GCC 14, Ninja, CMake and
  Python 3.12 on PATH. Use a fresh Linux checkout with LF line endings.
* **macOS:** Apple Silicon, Command Line Tools for Xcode, CMake, Ninja and
  Python 3.12. The build downloads MoltenVK and builds Boost and OpenSSL.
* **Android:** Linux host (or WSL) with CMake, Ninja, a host C++ compiler and
  Android NDK r29 (`29.0.14206865`), plus Python 3.12, JDK 21, Android SDK
  platform 35 and build-tools 35 for APK packaging ([docs/android.md](android.md#developer-build)).

## Building from a fresh clone

```powershell
git clone --recurse-submodules https://github.com/vita-recomps/Re-NOVA.git Re-NOVA
cd Re-NOVA
python -I third_party/recomp/tools/build-vita3k.py --project . --games-only --target re-nova
```

* `--games-only` builds the single-game front end without Qt into
  `build/vita3k-games/bin/RelWithDebInfo/re-nova.exe`.
* Omit `--games-only` to also build `Vita3K.exe` (needs Qt 6.11 via
  `Qt6_ROOT`, `--qt <dir>`, or `C:\Qt\<version>\msvc20*_64`) into
  `build/vita3k/bin/RelWithDebInfo/`.
* Pass `--reconfigure` after updating the `third_party/vita3k` pin so CMake
  records the new revision.

## Installing your game into a build

```powershell
python -I third_party/recomp/tools/install-game.py --project . --name re-nova `
    --firmware PSVUPDAT.PUP PSP2UPDAT.PUP `
    --install "<your dump: folder or .zip>"
```

The script installs firmware and the game into a Vita file system, checks
that `eboot.bin` is 1.05, dumps and recompiles the nine modules defined in
`game.json` (applying `overrides/eboot.json`), and lays out `dist/re-nova/`.
Everything in `dist/` is derived from your own copy — never commit or share
it.

For a local test folder sharing an existing `vita_fs`, `make-dist.py` lays
out a private test directory under `dist/` and `tools/junction-fs.ps1`
creates isolated junctioned file systems with copied saves.

## Running tests

Run the repository's Python unit tests:

```powershell
python -I -m unittest discover -s tests -v
```

The settings and save tests look for `re-nova.exe` on Windows,
`re-nova.arm64` on macOS and `re-nova.x86_64` on Linux in the RelWithDebInfo output folder. To test
the packaged executable, set `NOVA_TEST_EXE` to its path before running
the suite. Save tests use temporary directories and synthetic data.

To run the Vita3K runtime tests (as CI does on Windows):

```powershell
python -I third_party/recomp/tools/build-vita3k.py --games-only --configure-only --runtime-tests
python -I third_party/recomp/tools/build-vita3k.py --games-only --target re-nova cooperative_pause_tests kernel_pause_tests audio_pause_tests frame_pacing_tests
ctest --test-dir build/vita3k-games -C RelWithDebInfo -R '^(cooperative_pause|kernel_pause|audio_pause|frame_pacing)$' --output-on-failure
```

## Packaging and releases

A release package contains only the front end, setup tools and bundled
toolchain — nothing derived from the game, firmware or Arks-Layer.

* **Windows package:** see [docs/windows.md](windows.md) for
  `tools/build-windows.py` (`release` and `check`) and CLI installer testing.
* **Linux archive:** see [Linux packaging](#linux-packaging) below.
* **Mac app:** see [macOS packaging](#macos-packaging) below.
* **Android APK:** see [docs/android.md](android.md#developer-build) for
  `tools/build-android.py`, split Linux/Windows builds and signed release
  APKs.
* **GitHub Actions:** `.github/workflows/tests.yml` runs the Python unit test
  suite on pushes and pull requests. `.github/workflows/release.yml` runs on
  `v*` tags (creating a draft release using `docs/alpha.md` as release notes)
  and on manual `workflow_dispatch` (default `android,windows,linux,macos`, or a
  comma-separated subset). The jobs run native-module smoke tests and generate
  SHA-256 checksums and build provenance attestations.
* **Android signing secrets:** repository secrets `ANDROID_KEYSTORE_BASE64`,
  `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD`
  sign release APKs. Keep release keys out of the repository.

Before pushing changes to the shared `third_party/vita3k` or
`third_party/recomp` submodules, follow the sibling regression rules in
[docs/03-plan.md](03-plan.md) (Phase 1) and verify `ss-delta` and `utakata`
without modifying their checkouts.

### Linux packaging

From the project root in the SDK, use the same targets as the release job.
Keep this build tree separate from Windows builds.

```sh
kit=third_party/recomp
python3 -I "$kit/tools/build-vita3k.py" --reconfigure --runtime-tests \
  --target re-nova cooperative_pause_tests kernel_pause_tests audio_pause_tests \
  frame_pacing_tests profile_parity_tests quick_exit_tests trophy_viewer_tests
ctest --test-dir build/vita3k-games -C RelWithDebInfo --output-on-failure \
  -R '^(cooperative_pause|kernel_pause|audio_pause|frame_pacing|profile_parity|quick_exit|trophy_viewer)$'
out=build/release/re-nova
python3 -I "$kit/tools/make-setup.py" build "$kit/tools/setup-linux.json" \
  --project . --bin build/vita3k-games/bin/RelWithDebInfo --out "$out" \
  --zip --archive "$out-local-linux"
"$out/setup/python/bin/python3" -I "$kit/recomp/tests/smoke_module.py" "$out/setup/toolchain"
(cd build/release && sha256sum re-nova-local-linux.tar.gz > re-nova-local-linux.tar.gz.sha256)
```

For a standalone build, dispatch the release workflow with `linux`.
When Android is also selected the workflow bundles the APK in the Linux
setup. Test a fresh extraction using the [Deck instructions](INSTALLING.md#linux-and-steam-deck).
Distribute only the clean setup archive. Never repack an installed copy.

### macOS packaging

On an Apple Silicon Mac, run the same build and CTest commands as Linux
above, then use the macOS lock and preserve symlinks in the ZIP.

```sh
kit=third_party/recomp
python3 -I "$kit/tools/make-setup.py" build "$kit/tools/setup-macos.json" \
  --project . --bin build/vita3k-games/bin/RelWithDebInfo --out build/release/re-nova
(cd build/release && zip -qry re-nova-local-macos.zip re-nova && \
  shasum -a 256 re-nova-local-macos.zip > re-nova-local-macos.zip.sha256)
check=$(mktemp -d)
unzip -q build/release/re-nova-local-macos.zip -d "$check"
app="$check/re-nova/Phantasy Star Nova.app"
codesign --verify --deep --strict "$app"
test -s "$app/Contents/Resources/re-nova.icns"
"$check/re-nova/setup/python/bin/python3" -I "$kit/recomp/tests/smoke_module.py" "$check/re-nova/setup/toolchain"
NOVA_TEST_EXE="$app/Contents/MacOS/re-nova" python3 -I -m unittest discover -s tests -v
```

The kit converts `assets/re-nova-icon.png` to an icon set before ad hoc
signing. The workflow input `macos_app_name` must match the app name
derived from `game.json`. Use `platforms=macos` for an artifact-only test.

## Tools

| Script | Purpose |
|---|---|
| `tools/build-windows.py` | Package and validate a clean Windows setup ZIP (`release`, `check`) |
| `tools/build-android.py` | Build and package the standalone arm64 Android APK (debug or signed release) |
| `tools/nova_translation.py` | Setup extension for Arks-Layer English patch selection and direct download |
| `tools/lscpk.py` | Inspect and extract CRI `.cpk` archives (including masked tables and CRILAYLA) |
| `tools/sweep-save.py` | Generate reproducible compatibility-sweep save fixtures (for local testing only) |
| `tools/field-session.py` | Drive automated field playtests and collect FPS/stability logs |
| `tools/to-quest.py` | Navigate from base into a quest for automated testing |
| `tools/compare-frames.py` | Compare captured frames against reference captures |
| `tools/reference-frames.py` | Capture reference frames for regression checks |
| `tools/junction-fs.ps1` | Create an isolated test `fs` using directory junctions and copied saves |
| `tools/callers.py`, `tools/strrefs.py` | Binary analysis helpers for the 1.05 ELF |
| `tools/ci-retry.py`, `tools/ci-wait-job.py` | Retry and cross-job wait helpers used by GitHub Actions |
