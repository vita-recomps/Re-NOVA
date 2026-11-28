# CLAUDE.md

Re:NOVA (`re-nova`): a static-recompilation PC port of Phantasy Star Nova
(PS Vita, PCSG00351, update 1.05), played in English through Arks-Layer's
fan translation. Start with `README.md` and `docs/03-plan.md` to find the
current phase. Siblings: ss-delta (Soul Sacrifice Delta) and utakata
(Shinobido 2), whose recompiler, Vita3K fork and tools this project shares
(D1); their `CLAUDE.md` and docs hold most of the know-how.
`CLAUDE.local.md` (not committed) imports the owner's machine-specific
notes, kept in a private repo.

## Hard rules

- Never commit anything derived from the dump or the firmware: extracted or
  decrypted files, ELFs, licences (`work.bin`, `.rif`, zRIFs), generated
  C++, screenshots, logs, PUPs. Check `git status` before every commit.
  Hashes, addresses and notes are fine.
- Never commit or redistribute anything from Arks-Layer (D2): the English
  patch, their translation text, glossaries, tools (Nova-Tools), or files
  from their Discord. Arks-Layer is credited first in the README and
  release notes. Never write or edit translated game text, and never open
  pull requests, issues or comments on their repositories: problems with
  the translation go to the owner, who reports them.
- Never commit anything local either: no absolute paths, host names, user
  or machine names, tokens. Those go in the private notes. Use
  repo-relative paths, or `<ss-delta>` / `<utakata>` for the siblings.
- Treat `rom/` as read-only. Write to `extracted/`, `generated/` or `build/`.
- Never change anything in the ss-delta or utakata checkouts. Changes to
  the shared fork or kit follow Phase 1's rules in `docs/03-plan.md`: they
  are additive, and both siblings are rebuilt and played before a shared
  push.
- Mark unverified claims in docs as **hypothesis**. Promote them only after
  checking against the binary or Vita3K. Community reports are hypotheses
  until checked.
- Vita3K is the reference. When behaviour differs, compare against it
  before guessing.
- Downloaded files (forums, Discord) are read before anything in them is
  run. Run Python that reads game data with `python -I` and pass paths as
  arguments.

## Environment

- Windows 11. PowerShell for Windows-native commands; Bash (Git Bash) is
  also available. In Bash heredocs, backslashes get mangled: use the
  Write tool for scripts.
- Submodules: `third_party/vita3k` (the fork, branch `games`) and
  `third_party/recomp` (vita-recomp-kit, `main`), relative URLs in
  `.gitmodules`. Commit and push inside a submodule first, then commit the
  new pointer here.
- Upstream Vita3K for comparison: a portable copy in `extracted/vita3k/`
  (`pref-path` = its own `fs/`, firmware 3.74 installed). Drive it with
  `python -I third_party/recomp/tools/v3kdrive.py extracted/vita3k launch
  PCSG00351 Vulkan|OpenGL`.
- The game in Vita3K: the app with update 1.05 merged into
  `ux0/app/PCSG00351`. Vita3K has no rePatch, so the English patch's
  `NOVA_FileList_Vita_patch.cpk` (and the English cutscene
  `NOVA_FileList_Vita_movie.cpk`) replace the installed ones there; the
  originals are in `extracted/dump/`.
- `re-nova.exe`: `python -I third_party/recomp/tools/build-vita3k.py
  --project . --target re-nova` → `build/vita3k/bin/RelWithDebInfo/`
  (a fresh build takes ~8 min, the exe alone seconds). It reads
  `re-nova.ini` next to it (`vita_fs` = the shared `extracted/vita3k/fs`)
  and logs to `re-nova/vita3k.log`, flushed on close. Drive it with
  `python -X utf8 -I third_party/recomp/tools/v3kdrive.py <bin dir> --exe
  re-nova.exe start|run|title|close` (`-X utf8`: the game's window titles
  are Japanese and v3kdrive's print fails on cp1252 without it).
  `--dump-elfs <seconds>` writes the modules to `re-nova/elfdumps/`.
- Debug switch: `RENOVA_MEMORY_MAPPING=external-host` (environment) overrides
  `[display] memory_mapping` for one run. The default is `double-buffer`
  after the Phase 4 texture and rendering checks (02-baseline).
- In the game: Start skips the opening movie and Select skips the New
  Game story movie. Circle confirms and Cross cancels by default.
  `[game] confirm_button = cross` reverses those roles in Nova and
  Vita dialogs on the next launch. At the title the game shows a PSO2
  bonus dialog, and at New Game it asks to import a demo save (No is
  the default).
- `extracted/dump/` holds the dump as zipped: its `app/` and `patch/` files
  are **encrypted** (only `rePatch/` is plain). Use Vita3K's installed
  copies, or `extracted/decrypted-1.05/` for the original 1.05 patch and
  movie CPKs (the installed ones are the English patch's).
- `python -I tools/lscpk.py list|extract|header <cpk>` reads the game's
  CRI archives (masked tables and CRILAYLA-packed files included).
- The English patch reference build is the 1.0 release, the website's
  "v1.0.1" zip (`rom/`, SHA-1 of the CPK `af1f1669…`). The dump's own
  (2024) is older; don't test with it. Hash files directly, never through
  `tee >(…)`: a split pipeline once gave a wrong hash.

## Keep docs current

- When a phase task completes, tick it in `docs/03-plan.md`.
- Record irreversible choices in `docs/decisions.md`.
- Put new binary facts in `docs/01-research.md`, baseline results in
  `docs/02-baseline.md`, hashes in `docs/hashes.md`.
