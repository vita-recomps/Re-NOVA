# AGENTS.md

Re:NOVA (`re-nova`): a static-recompilation port of **Phantasy Star Nova**
(PS Vita, `PCSG00351`, update 1.05) for **Windows x64**, **Linux x86-64** (including Steam Deck),
**macOS on Apple Silicon** and **Android arm64**, played in Japanese or in English through Arks-Layer's fan
translation.

Start with `README.md`, `docs/alpha.md`, and `docs/03-plan.md` for the
current status and exit criteria. Siblings: **ss-delta** (Soul Sacrifice
Delta) and **utakata** (Shinobido 2: Revenge of Zen), whose recompiler,
Vita3K fork and tools this project shares ([D1](docs/decisions.md)); their
`AGENTS.md` and docs hold most of the shared know-how.

If `CLAUDE.local.md` (or `AGENTS.local.md`) exists alongside this file
(untracked, ignored by Git), read it when machine-specific paths or private
setup matter. Verify the current checkout, build and save fixture before
relying on an older note.

## Hard rules

- **No game or firmware data in Git or releases ([D2](docs/decisions.md)):**
  never commit anything derived from the dump or firmware — extracted or
  decrypted files, ELFs, licences (`work.bin`, `.rif`, zRIFs), generated C++,
  screenshots, logs, captures, or PUPs. Check `git status` before every
  commit. Hashes, addresses and notes are fine.
- **Arks-Layer terms ([D2](docs/decisions.md), [D7](docs/decisions.md)):**
  never commit or redistribute anything from Arks-Layer (the English patch,
  translation text, glossaries, Nova-Tools, or Discord files). Setup may
  download the current patch directly from `arks-layer.com` during install
  (D7). Arks-Layer is credited first and foremost in `README.md` and release
  notes. Never write or edit translated game text, and never open pull
  requests, issues or comments on Arks-Layer's repositories — report
  translation findings to the owner.
- **No local or private details:** never commit absolute paths, host names,
  user or machine names, or tokens. Those belong in the private notes
  referenced by `CLAUDE.local.md`. Use repo-relative paths, or `<ss-delta>` /
  `<utakata>` when referring to siblings.
- **Keep `rom/` read-only.** Write working outputs to `extracted/`,
  `generated/`, or `build/`.
- **Leave sibling checkouts untouched.** Never modify `<ss-delta>` or
  `<utakata>`. Changes to the shared Vita3K fork or kit follow Phase 1's
  rules in `docs/03-plan.md`: additive changes, and both siblings are rebuilt
  and played before pushing shared changes.
- **Verify claims:** mark unverified claims in docs as **hypothesis**.
  Promote them only after checking against the binary or Vita3K. Community
  reports are hypotheses until checked.
- **Vita3K is the baseline:** compare against Vita3K (and real Vita footage
  when Vita3K's output is in question) before guessing.
- **Untrusted inputs:** read downloaded third-party files before running
  them. Run Python that reads game data with `python -I` and pass paths as
  arguments. Hash files directly (never through split pipelines such as
  `tee >(...)`).

## Environment & build conventions

- **Platform & shell:** primary development host is Windows 11. Use
  PowerShell for Windows-native commands; Git Bash is also available (use
  `MSYS_NO_PATHCONV=1` for Windows paths). In Bash heredocs, backslashes get
  mangled — edit files directly instead.
- **Submodules:** `third_party/vita3k` (shared fork, branch `games`; Nova's
  profile lives at `third_party/vita3k/vita3k/games/re-nova/`) and
  `third_party/recomp` (`vita-recomp-kit`, branch `main`), using relative
  URLs in `.gitmodules`. Shared `game-frontend::Profile` capabilities default
  to **opt-out** (guarded by the `profile_parity` CTest) so sibling games
  inherit them automatically on submodule update. Commit and push inside a
  submodule first, then update the parent gitlink.
- **Cross-project audit & sync (`fleet-audit.py`):**
  * Run `python -I third_party/recomp/tools/fleet-audit.py status` (local
    sibling checkouts) or `--github` (queries `vita-recomps` via `gh api`) to
    see lagging/diverged shared commits across `ss-delta`, `utakata`, and
    `re-nova` and inspect the `Profile` capability matrix.
  * Before tagging `v*`, run `python -I third_party/recomp/tools/fleet-audit.py
    pre-release --project . --fetch --fail-if-behind` (add `--markdown` to
    draft shared release notes).
  * Rolling sync PRs (`sync/vita3k`, `sync/recomp`) are opened automatically
    when shared branches advance. Merge open sync PRs before releasing, and
    close any redundant auto-opened sync PR on the active repo after pinning
    the submodule directly on `main`.
  * Prefix shared submodule commit subjects by layer (`game-frontend:`,
    `Vulkan:`, `install:`, `setup:`, `tools:`) and game-specific commits by
    game (`re-nova:`, `ss-delta:`, `utakata:`/`shinobido2:`) so
    `fleet-audit.py` filters shared vs. game-specific changes accurately.
  * Label cross-project issues `shared` for triage on the shared GitHub
    Project board.
- **Building Windows (`re-nova.exe`):**
  * Games-only (no Qt, used for releases):
    `python -I third_party/recomp/tools/build-vita3k.py --project . --games-only --target re-nova`
    → `build/vita3k-games/bin/RelWithDebInfo/re-nova.exe` (pass
    `--reconfigure` after updating the `third_party/vita3k` pin).
  * Full build (with Qt `Vita3K.exe`): omit `--games-only` →
    `build/vita3k/bin/RelWithDebInfo/`.
  * `re-nova.exe` reads `re-nova.ini` next to it and logs to
    `re-nova/vita3k.log` (flushed on close).
- **Recompiled modules & overrides:** `game.json` defines the nine native
  modules (`eboot`, `libc`, `libfios2`, `sysmodule`, `libSceFt2`, `libpvf`,
  `libsystemgesture`, `libscemp4`, `libsceavplayer`), the `nova_translation`
  setup extension, and `overrides/eboot.json`. Always apply
  `overrides/eboot.json` when regenerating `eboot`.
- **Rendering defaults & debug switches:**
  * `[display] memory_mapping` defaults to `double-buffer`
    ([D9](docs/decisions.md)) with immediate surface sync and the Cast
    composite fix. Override for one run with
    `RENOVA_MEMORY_MAPPING=external-host`.
  * `pipeline_wait_ms = 250` ([D8](docs/decisions.md)) avoids cutscene and
    opening pop-in on cold shader caches.
- **Controls & game quirks:**
  * Start skips the opening movie; Select skips the New Game story movie.
  * Circle confirms and Cross cancels by default; `[game] confirm_button =
    cross` swaps both in-game and Vita dialogs on the next launch (requires
    the rebuilt 1.05 eboot module).
  * `[controls] pstv_mode` defaults to `false` (front touch regions active).
    With `pstv_mode = true`, F (L3) cycles the area map and H (R3) toggles
    free aim. Right Shift is Select.
  * At title, the game shows a PSO2 bonus dialog; at New Game, it asks to
    import a demo save (No is the default).
- **Upstream Vita3K reference:** portable copy in `extracted/vita3k/`
  (`pref-path` = its own `fs/`, firmware 3.74 installed). Drive it with
  `python -I third_party/recomp/tools/v3kdrive.py extracted/vita3k launch
  PCSG00351 Vulkan|OpenGL`.
- **Driving `re-nova.exe`:**
  `python -X utf8 -I third_party/recomp/tools/v3kdrive.py <bin dir> --exe
  re-nova.exe start|run|title|close` (`-X utf8` avoids cp1252 failures on
  Japanese window titles). `--dump-elfs <seconds>` writes modules to
  `re-nova/elfdumps/`. Under RDP, prefer `frame:` captures when window
  `shot:` captures are blank.
- **Archives & dumps:**
  * `extracted/dump/` holds the dump as zipped (`app/` and `patch/` are
    encrypted; only `rePatch/` is plain). Use Vita3K's installed copies or
    `extracted/decrypted-1.05/` for the original 1.05 patch and movie CPKs.
  * `python -I tools/lscpk.py list|extract|header <cpk>` inspects CRI
    archives (including masked tables and CRILAYLA-packed files).
  * Always test with copied save fixtures (never mutate original saves).
    `tools/junction-fs.ps1` creates isolated junctioned test file systems.
- **Tests:**
  * Python unit tests: `python -I -m unittest discover -s tests -v` (also run
    by `.github/workflows/tests.yml`).
  * Runtime CTests: build with `--runtime-tests` and run
    `ctest --test-dir build/vita3k-games -C RelWithDebInfo -R
    '^(cooperative_pause|kernel_pause|audio_pause|frame_pacing)$'
    --output-on-failure`.
- **Packaging & releases (`docs/BUILDING.md`, `docs/windows.md`, `docs/android.md`):**
  * Windows: `tools/build-windows.py release` and `tools/build-windows.py
    check`. Never distribute an installed folder or `make-dist.py` output.
  * Linux and macOS: follow the [packaging guide](docs/BUILDING.md#packaging-and-releases).
    Linux ships as a tar.gz and macOS as a ZIP preserving symlinks.
  * Android arm64: `tools/build-android.py` (Linux/WSL native build with
    NDK r29 + Gradle packaging with JDK 21 and SDK 35). Debug package
    `io.github.vitarecomps.renova.debug` and release package
    `io.github.vitarecomps.renova` have separate data folders.
  * CI: `.github/workflows/release.yml` calls the shared reusable workflow
    `vita-recomps/vita-recomp-kit/.github/workflows/release-reusable.yml@main`
    (building all four platforms by default, running runtime & parity CTests
    plus native-module smoke tests, attesting provenance, and creating a draft
    release on `v*` tags using `.github/release-notes/<tag>.md` or
    `docs/alpha.md`).

## Shared test machine

- Run only **one game instance at a time** across `re-nova.exe`,
  `Vita3K.exe`, `ss-delta.exe`, `shinobido2.exe` and other ports sharing
  this machine. Check for running games before launching. Defer benchmarks
  and heavy jobs (comparison suites, full builds) while the owner or another
  session is using the machine for a game test or build.
- Prefer foreground test loops with a timeout when they fit in ten minutes.
  When stopping a background loop, inspect the process tree and command
  lines with `Get-CimInstance Win32_Process`, stop any surviving shell or
  Python children belonging to that loop by PID, and verify that its game
  has exited before starting another run.
- The current `v3kdrive.py` refuses overlapping launches and uses
  per-install pipes (older checkouts can still share a pipe). If a launch is
  refused because another game is running, wait for it to finish. Leave
  other sessions' processes alone.

## Keep docs current

- Tick completed phase tasks in `docs/03-plan.md`.
- Record irreversible choices in `docs/decisions.md`.
- Put new binary facts in `docs/01-research.md`, baseline results in
  `docs/02-baseline.md`, hashes in `docs/hashes.md`, compatibility sweep
  results in `docs/sweep.md`, and alpha status/known issues in
  `docs/alpha.md`.
