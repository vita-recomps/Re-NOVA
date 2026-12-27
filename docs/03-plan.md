# 03 — Plan

**Re:NOVA**: a static-recompilation PC port of Phantasy Star Nova (PS
Vita, PCSG00351). Project id and repo name `re-nova`; executable
`re-nova.exe` (D4).

## Release status

[v0.2.3](../CHANGELOG.md) shipped on 2026-12-27 for Windows, Linux,
macOS and Android. It includes cutscene rendering fixes, hold-to-speed-up
and desktop add-on folder installation. See [alpha coverage](alpha.md)
for test limits and [building](BUILDING.md) for the current toolchain.
The dated milestones below describe the scope at each stage.

Same rules as ss-delta and utakata (Shinobido 2). A phase is done when its
**exit criterion** is met, not when its tasks are ticked.

Sizes are relative effort: S = a session or two, M = several sessions,
L = many sessions. For scale, utakata reached native code in its first day by
reusing ss-delta's work, and this port reuses both.

Status key: ☐ not started · ◐ in progress · ☑ done

The approach is the family's (ss-delta D1, D17; utakata D4):

* recompile the game's Thumb-2 code to C++ ahead of time with the shared
  recompiler (`third_party/recomp`, vita-recomp-kit);
* run it in the shared Vita3K fork (`third_party/vita3k`, branch `games`),
  which supplies the HLE, GXM, the renderer and the shader translator;
* end on NativeCPU, with no JIT, in a single-game executable built from
  `vita3k/game-frontend/` plus a small `vita3k/games/<id>/` profile.

Compared with the siblings, three things are new: **the game is Japanese-only
and is played through a third-party English patch**, **two bundled modules
neither sibling has** (`libsmart`, `libface`), and **a known Vita3K
regression and a graphics bug on this title** (below).

---

## What we know before starting (2026-11-24)

### The dump

`rom/Phantasy Star Nova (v1.05)(English 08-25-2024)[NoNpDrm].zip` holds three
layers, the way a Vita would see them:

| Layer | Contents | Version |
|---|---|---|
| `app/PCSG00351/` | eboot 11,435,760 B (CRC32 `e86fce8f`), `NOVA_FileList_Vita.cpk` (2.83 GB), `NOVA_FileList_Vita_movie.cpk` (395,112,448 B), `sce_module/` libc, libfios2, libult, **libsmart, libface** | 1.00 (SFO `APP_VER`) |
| `patch/PCSG00351/` | eboot 11,793,520 B (CRC32 `07cb5e67`), `NOVA_FileList_Vita_patch.cpk` (154,735,600 B), same five modules | **1.05** |
| `rePatch/PCSG00351/` | English patch: `NOVA_FileList_Vita_patch.cpk` 232,657,896 B (CRC32 `1ced3b10`, dated 2024-08-26) and the English cutscene `NOVA_FileList_Vita_movie.cpk` 395,276,064 B (2025-04-01) | EN patch of Aug 2024 |

Title ID PCSG00351 (the Japanese release). SHA-256 hashes come in Phase 0.

### The English patch: the dump's copy is out of date

* Arks-Layer's page (arks-layer.com/nova.html) offers
  **`Nova EN Patch v1.0.1.zip`**. The page gives no version history or date.
  The server's `Last-Modified` is 2026-11-14. The zip holds one file,
  `rePatch/PCSG00351/NOVA_FileList_Vita_patch.cpk`: **233,072,176 B,
  CRC32 `cbb89bb1`, dated 2026-11-13**. That differs from the dump's
  (2024-08-26, `1ced3b10`), so **the dump's patch is about two years old**.
  The owner's copy of v1.0.1 is in `rom/`.
* The cutscene CPK on the site (`Last-Modified` 2026-11-14) is
  395,276,064 B, the same size as the one in the dump. **Hypothesis:** they
  are the same file. Only a CRC comparison of a 395 MB download would settle
  it.
* Arks-Layer posts beta builds in the PSO2 Discord (#jp-nova). Those can be
  newer than v1.0.1.
* The patch is rePatch-only: one CPK that **replaces the official 1.05
  update's `NOVA_FileList_Vita_patch.cpk`** (154.7 MB → 233 MB). So it
  contains 1.05's patch data plus the translation, and works only on 1.05.
  **Hypothesis:** it holds data only (text RMDs, fonts/glyphs, textures) and
  no code. If so, the recompiled 1.05 eboot is the same whichever patch
  version a player uses, and a new patch never needs a rebuild. Phase 2
  checks this by listing the CPK.

### The translation repo (github.com/Arks-Layer/PSNovaTranslations)

* It holds the **translation source**, not the patch: JSON per RMD message
  file (`OriginalText` / `Text` / `Enabled`) plus helper scripts. It has no
  releases. The patch is built from it with Arks-Layer's own tools in
  `Arks-Layer/Nova-Tools` (NovaParse, an RMD text editor and inserter,
  AIF↔GXT texture converters, `glyphs.json`). The repo is active (latest
  commit 2026-11-14, 1,927 commits). It has **no licence**.
* **How useful it is for the port:** not needed to build or run anything.
  We take the patch CPK the player supplies. It helps with **diagnosis**:
  RMD ID ranges map strings to screens, the README lists text control codes
  and box-size limits, coverage shows what is still Japanese, and Nova-Tools
  documents the text and texture formats. Use it as a reference only.
* **Its `AGENTS.md` sets terms that bind this project** (and any AI working
  in it):
  * never copy, vendor or redistribute their text, tools or patch
    (including in `dist/`, setups or releases);
  * never open PRs or write contributions for that repo. Translation bugs
    the owner finds go to Arks-Layer as the owner's own reports;
  * never write or edit translated text;
  * any project that uses their work or tools must **credit Arks-Layer
    first and foremost**, naming them and linking the repo. The port does
    this in its README and release notes from the first commit, even though
    it only consumes the player's own copy of the patch;
  * their work has no licence. The port's own LICENSE must say it does not
    cover the patch or anything from Arks-Layer.

### Vita3K on this title (Vita3K/compatibility #224, PCSH00143 #1218)

* Rated **Playable, with a graphics bug**.
* **Character models invisible** (character creator and gameplay) unless
  surface sync is on (we already keep `disable-surface-sync: false`) **and**
  memory mapping is `external-host`. ss-delta needs `double-buffer`
  (`external-host` hides objects there). The two games want opposite
  settings, so this becomes a per-game profile setting, or a real fix in
  the fork.
* **Regression:** recent upstream builds hang on a **black screen after the
  splash** (reported on build 4100, still on 4190 in Oct 2026, Windows and
  Android, OpenGL and Vulkan). Build 4040 works. Our fork's upstream base is
  `b75d5e62` (2026-10-09), after 4100, so **it is probably affected**
  (**hypothesis**).
* macOS arm64 hits an unhandled write-protect access violation at boot
  (relevant to the macOS phase only).

### Saves

* **The forum saves** come from a Japanese save-editing board's thread for
  requesting checksum-fix tools (emu.web-g-p.com, PS Vita board, thread
  No.12164). One uploader posted both on 2016-10-09:
  * `12736.zip` (No.12736): **Phantasy Star Nova 1.05**, two slots. Slot 1
    is far in: Gran energy 1,110,735; Hunter Lv 100 (exp 4,394,495),
    Ranger Lv 100 (4,392,562), Force Lv 87 (2,611,556), Buster Lv 87
    (2,581,850); 10 Monomates; Rising Edge Lv 8. Slot 2 is near the
    start: Gran energy 245, Hunter Lv 3 (exp 370), other classes Lv 1,
    5 Monomates, Rising Edge Lv 1.
  * `12737.zip` (No.12737) is **another game** (Valkyrie Drive: Bhikkhuni,
    PCSG00632): not ours, ignore it.
* Both are Content Manager (CMA) backups: `savedata.psvimg` / `.psvinf` /
  `.psvmd`, all encrypted with a key derived from the **PSN account ID
  (AID) of the uploader**. A CMA backup normally sits under
  `PSAVEDATA/<AID>/<title id>/`. The zips lost that folder, and nothing in
  the thread gives the AID. (The thread's rules asked for *decrypted* saves,
  and its own guide says CMA saves are encrypted; the uploader posted CMA
  backups anyway, and no one answered the Nova request.) The two `.psvinf`
  are identical, which fits "same account". **`12736.zip` can't be
  decrypted** without that ID, and a 64-bit ID can't be guessed. If it ever
  were: the key from the AID (psvimg-tools' key service), then
  `psvimg-extract`; the files inside may still need a PFS step
  (**hypothesis**). Its slot 1 stats would then check SuperNova's offsets.
* A later post in the same thread (No.12982, 2017) recalls that Nova's
  save has **no checksum**. That matches SuperNova.
* **SuperNova 1.26** (posted in #jp-nova 2026-11-14, file in
  `extracted/discord/`; a 2026 Avalonia rewrite continuing cearp's v0.8;
  the release has the two exes, README and CHANGELOG, not the source or
  its `docs/SAVE_FORMAT.md`). Its README says:
  * the save is **`savedata0.bin`**, PFS-encrypted on the Vita; export it
    with VitaShell ("Open decrypted"), Apollo or vita-savemgr. (The README
    gives the title ID as PCSG00141; our game is PCSG00351, so that looks
    like a slip in the README.)
  * the word at 0x04 is not a checksum, and the game doesn't validate it;
  * it edits **story progress, quest availability and ranks, and story
    event flags by name**, and learned skills (list at 0x3B6DC, log at
    0x88FE4), plus levels, items, storage, attachments and the 18 DLC
    items. `supernova-cli` scripts all of it (`set … progress`,
    `quest … unlock`, `flag … on`, `diff`);
  * **the game hard-codes Circle as confirm and ignores the system's
    enter-button setting.** Their `tools/button_swap.py` (not in the
    release) patches the decrypted 1.05 eboot where pad input is
    converted, so it applies everywhere; button icons stay Japanese.
  * Credits the translation project, so Arks-Layer's terms apply.
* **Inspected before use (2026-11-24, static, nothing run):**
  `supernova-cli.exe` (SHA-256 `37e5a8f2…591e`) is a .NET 8 single-file
  bundle. Unpacked without running it, it holds 168 runtime files, all
  validly signed by Microsoft (.NET), plus `supernova-cli.dll` and
  `SuperNova.Core.dll` (unsigned; the same Core as the GUI's). Those two
  reference no networking, processes, registry, native code (no P/Invoke,
  no module refs), dynamic loading or reflection beyond reading their own
  embedded resources. File access is reading and writing the save, with
  `File.Copy`/`File.Move` for its `.bak` backups, and a settings folder
  under the user profile. No URLs, shell commands, encoded blobs or
  startup hooks. Embedded data: game tables (items, skills, quests,
  `event_flags.csv`, …) and the translation project's text. **Verdict:
  no malicious signs; use the CLI.** The GUI (`SuperNova.exe`, `7fdf0120…`)
  adds 26 unsigned Avalonia/Skia libraries that weren't checked; we don't
  need it.
* **What this means for testing:** late-game saves can be made from our
  own early save with `supernova-cli` (story progress + flags), so R8
  shrinks. The owner OKed running it (2026-11-24). Run it only on copies
  of saves, from its own folder. A community report (2026-01) says copying only
  `savedata0.bin` from a Vita into Vita3K didn't load: the slot record
  matters (see Phase 5's `sdslot.dat` item).
* **Save format**, from llakssz's SuperNova editor (C#, 2016, **no
  licence**: read it for format facts, never copy its code, credit it).
  It reads a decrypted save `.bin` as plain data and writes edits back
  without fixing any checksum, which suggests the game checks none
  (**hypothesis**). Offsets (little-endian):
  * `0x08`: character name, UTF-16, 0x14 bytes;
  * `0x20`: play time, int32 seconds;
  * `0x30`: inventory, 199 entries of 0x2C bytes (uid i32, type i16,
    category i32, id i16, "new" flag i16, quantity u16, affix u16, then
    6×i32 + i16 unknown);
  * `0x3B448`: class levels and experience, i32 pairs: Hunter, Ranger,
    Force, Buster;
  * `0x4442C`: Gran energy, int32.
  It covers no story progress flags.
* **What this means for testing:** we don't depend on foreign saves. We
  make our own in the port, and a small tool of our own
  (`tools/novasave.py`, written from the offsets above) raises levels,
  items and Gran energy for combat and late-game tests. A save far into
  the story still needs either the play time, a decrypted shared save
  (a `.bin` from VitaShell or Apollo, not a CMA backup), or flags found
  in Phase 2.
* The GBATemp release thread for SuperNova refuses automated fetches.
  Anything useful there (save file name, sizes, shared saves) has to be
  pasted in by the owner.

### GBATemp: the translation thread (No.441705; pages 1, 15, 16 saved)

* **Known patch builds** (for the exe's "which patch" note, Phase 1):

  | Build | Date | SHA-1 of `NOVA_FileList_Vita_patch.cpk` |
  |---|---|---|
  | "formal 1.0 release" (thread post, MD5 `69ffafa9…3b3d`) = the website's "v1.0.1" zip | 2026-11-12 | `af1f1669bc8471ce80669baa6cc2f7c67d637d08` |

  (Corrected 2026-11-25: a first measurement of the website zip gave
  `1327d734…`; it was wrong, made through a shell pipeline that fed two
  hash programs at once. Measured again directly, the zip's CPK matches
  both hashes the thread publishes for 1.0.)
  | the dump's | 2024-08-26 | `8e8625076e556ad53a86dc882cc380bc635aa358` |

  The two October 2026 betas from Discord are `0b745c96…` and `72cc6383…`.
* **The patch itself had crash bugs until 1.0:** overflowing text corrupted
  the game's memory and hard-crashed it; tutorial dialog has a hard
  192-character limit, and longer text makes the UI chop it. So with an
  older patch, crashes and cut text may be the patch's. The triage rule
  above applies, and we test only with v1.0.1 or newer.
* **Emulator installs** replace the update's own file
  (`patch/PCSG00351/NOVA_FileList_Vita_patch.cpk`) instead of using
  rePatch. → the installer accepts both: a rePatch layout, or a patch
  folder where that file is already an English build (recognised by
  hash).
* **Cutscenes:** the translated cutscene CPK is still the 2022 one (hard
  subtitles). They were re-encoded as **MP4: H.264 baseline, level 4.0,
  960×544, 29.97 fps, AAC 48 kHz** (the posted ffmpeg command), so the
  game's movies are MP4 played through the system's video player (Vita3K's
  AvPlayer / `libscemp4`), not CRI Sofdec. (**hypothesis** until Phase 2.)
* **The game supports the PS TV**, with L2/R2 and L3/R3 used (R3 aims
  freely) (2016 post). → Phase 5: run it as a PS TV, so a controller's
  extra buttons work as the game intends and touch matters less.
* 2016 history: the game's textures are AIF (a RIFF-like container,
  little endian, "AIF "/"VITA" magic); the first patch needed a CPK
  repacker that can't be redistributed.

### Community knowledge: #jp-nova (Phantasy Star Fleet Discord)

Arks-Layer's own channel: the translator posts there, and the patch's
pinned post lives there. Its knowledge and files are Arks-Layer's work, so
their terms (above) apply. Raw saves of the channel stay in
`extracted/discord/` (never committed). From the pinned messages and
recent chat (saved 2026-11-24), all **community reports** until we check
them:

* **Current patch:** the pinned post (edited 2026-11-14) links the same
  v1.0.1 as the website, "requires the 1.05 game update", with translated
  cutscenes as a separate download.
* **DLC:** 28 add-on files exist (8 story, the rest quests and items).
  v1.0.1 has their translations built in (an older separate DLC
  translation CPK is no longer needed); the add-ons themselves are
  installed separately. → the installer takes add-on (addcont) inputs as
  utakata's does, and Phase 5's add-on item is real.
* **Vita3K advice (2024):** Vulkan, scale no higher than 2×, "Disable
  Surface Sync" off, asynchronous pipeline compilation on. → Phase 4
  checks scales 3–4 for what goes wrong there.
* **Glitches only seen on Vita3K** (2026-11-17; the translator confirmed
  a real Vita doesn't show them): a dialog box flashing at startup, and
  a startup message with a green background, cut off. → Phase 4.
* **Kyle873's notes** (gist `7a874d64…`, written against 1.05):
  * the game's data is CSV tables inside the CPKs
    (`game_global_parameter.csv`, `MovieList.csv`,
    `ClassExperiensmanager.csv`, `PlayerLevel.csv`, drop tables, AI
    tables, …); text in RMD, textures in AIF, audio in CRI ACB/AWB
    (CRI ADX2, so audio decoding runs in the game's own code), animation
    in AAI/AXS, plus unknown AET files;
  * quest and game logic uses **Lua** (a decompiled set was posted in 2016
    as a Discord attachment) → Phase 2 finds the Lua VM in the eboot;
  * memory (1.05): the player block moves in steps of 0x100000
    (`0x87#…`): Gran energy `0x87#644AC`; level, HP, GP, EXP from
    `0x87#B0790`; inventory `0x87#200B0` (200 × 44 bytes, the same
    entry as SuperNova's save), storage `0x87#22340` (2000 entries).
    Useful for `memdump` checks.
* **From the `has:file` search** (pages 1–10 of 61, saved 2026-11-24):
  * **Player character textures corrupt on Vita3K**: many reports,
    2024–2026. Partner NPCs are fine, and so are the premade characters
    before detailed editing in the character creator. Casts (androids)
    break with Vulkan + `external-host` but look right on OpenGL, where
    other textures break instead. **Hypothesis:** the player's textures
    are composited at runtime (render to texture, then sampled), which is
    surface-sync and memory-mapping territory. → Phase 4's first target.
  * Vita3K froze after the cutscene where the ship's captain dies
    (2025-10). → a Phase 7 checkpoint.
  * The patch version text on the title screen is cut off (2026-11-14,
    Vita3K). Likely the same as the "startup message cut off" report.
  * Ad hoc play works on Vita3K, at a poor frame rate (2026-09).
  * DLC: the separate DLC translation was `DQST000000000028.cpk`, so the
    add-ons appear to be CPKs named `DQST…NN.cpk` (**hypothesis**).
  * Files posted there (now in `extracted/discord/`): SuperNova 1.26 (see
    Saves), `PSNovaLuaDecompiled.zip`, two October 2026 beta patch CPKs
    and the DLC translation CPK (both obsolete since v1.0.1). Also
    posted, not downloaded: `Repacker_CPK.7z` + `cpk.bms` (the patch's
    CPK packer), `criware.zip` (contents unknown), `glyphs.json`/`.zip`
    (font glyphs).
* **The Lua scripts** (5,756 files, decompiled in 2016): character, enemy
  and weapon behaviour (`*_Doll`, `*_Animation`, `*_Action`, `*_Effect`),
  story and quest event scripts (`MP_*`, `SP_*`, `PQ_*`), and 61
  `debug_event_script_*`, which are test cutscenes, not a debug menu.
  Event scripts are lists of engine commands (`SC(" Command : args ")`,
  e.g. `ShowMessage`, `CreateCharacter`, `WaitFrame`) and calls into
  `Nova.Script.*` bindings. → Phase 2 finds the Lua VM and the command
  dispatcher in the eboot.
* **Update 1.05's own changes:** class level cap 150 → 200, an Extra Hard
  difficulty (enemies from Lv 151), Gran Arts cap 20 → 25.
* **References for progression and test routes:** the Japanese wiki
  (seesaawiki.jp/psnova), an archive of psnova.net, the arks-visiphone
  Nova portal, a PSNProfiles trophy guide.

### Living with a Japanese-only game

* Test with the English patch installed from day one. The UI in English
  makes screen recognition and navigation scripts (as in utakata's
  `to-mission.py`) possible.
* Japanese strings in the eboot, logs and untranslated screens are
  machine-translated **for our own notes only**. That text never goes to
  Arks-Layer, and no translated game text is committed.
* Triage rule for anything wrong with text (overflow, missing glyphs,
  Japanese left over): first reproduce it in **upstream Vita3K with the same
  patch**. If it shows there too, it is the patch's (owner reports it to
  Arks-Layer), not the port's.
* Japanese convention: **Circle confirms, Cross cancels**. System dialogs
  (save data, IME) follow the system's enter-button setting. The game's own
  menus probably hard-code it (**hypothesis**, Phase 2).

---

## Phase 0 — Workspace, dump, baseline (S) ☑

* ☑ Repository skeleton like utakata: `CLAUDE.md`, `README.md` (Arks-Layer
  credit at the top of the credits), `LICENSE` (MIT, not covering
  Arks-Layer's work, the game or the firmware), `docs/`, `.gitignore`, the
  owner's git identity, the leak-scan pre-push hook, the submodules with
  relative URLs, a preliminary `game.json`. Local commits only (no remote
  repository yet).
* ☑ Decisions D1–D4 written (`decisions.md`).
* ☑ Dump extracted into `extracted/dump/`, v1.0.1 into
  `extracted/enpatch-1.0.1/` (zip moved to `rom/`). Hashes of both eboots,
  the five modules (1.00 and 1.05) and the patch CPKs in `hashes.md`.
* ☑ Upstream Vita3K, portable (`extracted/vita3k`, build 4152, firmware
  3.74): game installed (app + 1.05). Without an audio device it crashes
  (no silent fallback); with one it **hangs on a black screen**, like our
  fork. Bisected on upstream's builds: 4263 hangs, 4269 works
  ([02-baseline](02-baseline.md#first-boots-2026-11-25-japanese-105-data)).
* ☑ The hang's fix: upstream `fc9fadfc` (GXM display queue limits) with
  `bb2e1fb1` and `8b2f8520`, cherry-picked onto the fork's local `re-nova`
  branch. `re-nova.exe` boots to the opening at 30 FPS. **It changes shared
  code**: it goes to `games` only through Phase 1's rules (both siblings
  rebuilt and played first).
* ☑ `re-nova.exe` built early (Phase 1's profile, settings only), with the
  flushed log the generic `Vita3K.exe` lacks.
* ☑ Decrypted, relocated ELFs (`re-nova.exe --dump-elfs 45`): eboot 1.05,
  libc, libfios2 and the firmware modules, hashed
  ([01-research](01-research.md#modules-loaded-re-novaexe---dump-elfs-45-2026-11-25)).
  `libult`, `libsmart`, `libface` never load, at boot or through the first
  quest; the only module play adds is `libime` (HLE).
* ☑ Baseline with the English patch to the first quest ("Movement
  Basics"), 30 FPS throughout, name typed by the owner
  ([02-baseline](02-baseline.md#to-the-first-quest-2026-11-25)). The player
  character is black with `double-buffer` and right with `external-host`
  (#224 confirmed).
* ☑ A run without the patch: the original Japanese data boots normally
  ([02-baseline](02-baseline.md#without-the-english-patch-2026-11-25)). (A
  first attempt "crashed" because it used the dump's encrypted files:
  retracted.)

**Exit:** 1.05 + EN v1.0.1 boots to a quest in our fork with characters
visible (whatever settings it takes). ELFs dumped, hashes recorded, the
known issues reproduced or ruled out. **Met** (2026-11-25): "Movement
Basics" under control at 30 FPS with `external-host`; the boot hang
bisected and fixed (in a local fork branch); the black player and the
startup issues reproduced.

## Phase 1 — The game's executable in the shared front end (S) ☑

Touches the shared fork and recompiler kit. **The owner OKed this
(2026-11-24) on one condition: ss-delta and utakata must not break.** So:

* every shared change is additive: new code lives in `vita3k/games/re-nova/`
  and in `Profile` hooks whose defaults keep today's behaviour; changes to
  shared code paths are kept small and named in the commit;
* before any shared commit is pushed: `ss-delta.exe` and `shinobido2.exe`
  are rebuilt from it, ss-delta goes title → Stage Select → a quest and
  utakata boot → hub → a mission, on native code, on a junction file system
  (never the owner's saves or `dist/` folders), and ss-delta's
  `ss-delta.ini` default text stays byte-identical;
* the recompiler kit's changes keep both siblings' code hashes unchanged
  (regenerate and compare) and their dynarmic suites at 0 failing;
* the sibling repos themselves aren't edited; only their submodule pointer
  moves, by the owner's choice.

* ☑ `vita3k/games/re-nova/` profile and `re-nova.exe`: `[game] repatch`
  (the shared setting: the English patch is a rePatch mod), `[display]
  memory_mapping`, `[controls] pstv_mode`, the patch build named in the
  log (by the archive's size). Fork branch `re-nova`, local.
* ☑ Per-game memory mapping: Re:NOVA's own `[display] memory_mapping`.
  Phase 2 used `external-host` by default (D6). Phase 4 restored
  `double-buffer` as the default (D9).
* ☑ `game.json`: title PCSG00351, eboot hashes (1.05 supported, 1.00
  other), the modules a 45 s dump loads (preliminary until Phase 3).
* ☑ `install-game.py` from this dump, then the English patch zip, then the
  plain add-on folder: `dist/renova-test`, 2026-11-25 (eboot recognised as
  1.05, patch 1.0 in `rePatch/`, 25 add-ons). Needed a shared fix: a dump
  that carries `rePatch/` beside `app/`/`patch/` was installed as the mod
  alone (the game never went in); it now installs the content, then the
  mod (fork `repatch.cpp` `holds_game_content`).
* ☑ The exe identifies the patch archive by size and reports its build
  and source in the log and under Settings → Game → Mods (rePatch).
  The status describes the archive selected at launch.
* ☑ `v3kdrive.py` picks up `re-nova.exe` (kit `9f35fd0`, local).
* ☐ Bring the fork's `games` branch up to date with upstream (it lacks
  everything after 2026-10-09: the display-queue fix and much kernel
  work), as its own shared change with the sibling checks, then drop the
  cherry-picks.
* ☑ Kit: `v3kdrive.py` prints titles the console can't encode escaped (no
  `-X utf8` needed), and `text:`/`textsubmit` steps; the fork's input pipe
  takes `text <hex>`/`textsubmit` into the game's keyboard dialog. A
  scripted New Game types the name and reaches the first quest.
* ☑ **Sibling checks** (2026-11-25, the branch rebased onto `games`
  `b70141dd` and kit `6a38912`; `tools/junction-fs.ps1` test file systems
  in `build/sibling-check/`, the owners' saves and installs untouched):
  ss-delta from Stage Select into its first quest on NativeCPU, 10 native
  modules, 0 critical errors, field 56.8/57.0 FPS against ss-delta's own
  build's 56.9/57.1 (same quest, alternating, the PC idle), and its
  default `ss-delta.ini` byte-identical to its own build's; utakata from
  boot through the hub to the first mission's field with its
  `to-mission.py`, NativeCPU, 15 AOT modules, 0 critical, 30.4 FPS. The
  kit change is the driver only (no recompiler change: generated code
  can't differ).
* ☑ Pushed (2026-11-25, rebased first; leak scan clean): the fork's
  `games` at `ded71af5`, the kit's `main` at `bfd099d`, and this repository
  to the owner's new `vita-recomps/Re-NOVA` (a new token covers it).
* ☑ Fresh clone: `git clone --recurse-submodules` in 139 s (every nested
  submodule initialised), `re-nova.exe` built from scratch in 8.8 min,
  the game installed by the clone's own `install-game.py` (dump, English
  patch zip, add-on folder) and booted to the title at 30 FPS, the patch
  served from rePatch. Paths passed to the tools from Git Bash must be
  Windows paths (`C:/...`) when they hold brackets: Git Bash leaves such
  `/c/...` arguments unconverted.

**Exit:** a fresh `--recurse-submodules` clone builds the exe, installs the
game from the dump plus the v1.0.1 zip, and reaches a quest on the JIT,
driven by `v3kdrive.py`. ss-delta and utakata still play. **Met**
(2026-11-25): the clone built, installed and booted the game; the same
code reached the first quest on the JIT, driven by `v3kdrive.py` with
`text:` for the name; ss-delta and utakata played on native code at their
usual frame rates.

## Phase 2 — Inventory and game knowledge (S) ☑

* ☑ `velf`/`imix`/inventory/recompile probe on 1.05's eboot, libc, libfios2
  (`libult`, `libsmart`, `libface` never load: not needed); untranslatable
  forms listed: 4 eboot functions (2 NEON with `vuzp`, 2 ARM with data in
  them), 2 trap stubs never reached (01-research, "Inventory"). The
  recompiler needed ARM-mode relocations (types 43/44) and linker veneers.
* ☑ `tools/lscpk.py` (masked tables, CRILAYLA): the base archive, 1.05's
  and the English patch's listed. **The patch is data only**: its rePatch
  folder holds only the two CPKs (no eboot or module), 26,586 files against
  1.05's 8,133 (text, the add-ons' text, textures). D3's hypothesis holds:
  a new patch build never needs a rebuild of the native code.
* ☑ Located (01-research, "Where things are"): GXM init and the display
  queue (2 pending), the display callback, the vblank thread, pad read and
  **the pad conversion** (Cross/Circle tests), touch and gestures, NGS
  sound and its port, movies (AvPlayer + libscemp4), saves (SceAppUtil),
  the add-on probes, the save format, the frame limiter and the field
  render target. The inventory has no camera import, and libsmart and
  libface were absent from the runtime module logs.
* ☑ Located ad hoc init, the Network Check dialog, peer discovery, P2P
  bind and packet traffic in the 1.05 eboot. See [call sites and the
  Vita3K handoff](01-research.md#ad-hoc-multiplayer-calls-eboot-105).
* ☑ `tools/to-quest.py` drives Continue → save slot → hub → Quest Gate →
  field HUD. The copied `build/saves/sweep-hub/` fixture supports
  `--until water_rig`, `flame_highlands`, `ancient_city`, `large_spire`
  and `nova_interior`. The baseline records the field checks.
* **Deferred:** add Shift-JIS string search if the existing
  `tools/strrefs.py` and `tools/callers.py` leave a gap. Revisit runtime
  entry into DebugLobby or Develop Menu if Phase 7 needs a shortcut beyond
  the copied story-point fixtures (01-research, "Debug features").

**Exit met.** The loaded modules are inventoried, the patch's nature is
settled, the locations are recorded, and the driver reaches gameplay
unattended.

## Phase 3 — Native code (M) ☑

* ☑ Recompiled at their load addresses (the dumps are relocated): eboot
  39,700 functions (4 left to the fallback CPU), libc 1,552, libfios2 576,
  and the firmware modules sysmodule, libSceFt2, libpvf, libsystemgesture,
  libscemp4, libsceavplayer, all complete; 9 DLLs built (`build-recomp.py
  --jobs 4`, 27.7 min; the eboot's 220 MB).
* ☑ Comparison suites against dynarmic per module: 0 failing (eboot 8,851
  + 333 function tests, the new NEON forms included; libc 3,025 + 118;
  libfios2 2,196 + 47).
* ☐ JIT as fallback: boot → hub → quest → combat → return. Escapes 0,
  JIT instructions inside the game's modules 0. Differential run
  (`SSD_AOT_DIFF`): 0 mismatches.
* ◐ JIT as fallback, to the title: all 9 modules placed where their native
  code expects and verified against guest memory; after the veneer fix
  (kit `0284678`) **0 escapes, 0 native→JIT calls, 0 JIT instructions
  inside the modules** (before it: 541,073 native→JIT calls in 30 s, all
  through veneers). Differential run: 30,748 calls, 0 mismatching.
* ☑ Firmware modules recompiled (`generated/fw_*`). NativeCPU, no JIT, in
  the game's exe: load → movies → cutscenes → the training quests,
  movement cleared and a fight won, 30 FPS, 0 escapes (01-research).
  Needed kit `73e78fd` (NEON fixed point, `vuzp`, data words in ARM code)
  and `471b706` (ARM jump tables; a stop at an area change).
* ☑ A field quest start to clear and back, on NativeCPU: the owner played
  the first story quest through its areas and the final cutscene to the
  hub (2026-11-25), after the jump-table fix: 10.3 billion native
  instructions in that session, 0 escapes, 0 critical lines, 31 FPS.

**Exit:** a quest played end to end on NativeCPU with no JIT, at the
baseline's speed and look.

## Phase 4 — Rendering correctness (M) ☑

* ☑ Why `double-buffer` draws the player wrong: found and fixed in the
  fork (`bae0df8c`, shared; both siblings played with it). The read-back
  surfaces are byte-identical to `external-host`'s, the hub's player and
  the creator's base character draw right (01-research, "The player under
  double-buffer"). The representative area checks and the creator replays
  support `double-buffer` as the default again (D9). Explicit INI choices
  still take precedence.
* ☑ Player character textures (and casts) corrupt: the bug most
  reported in #jp-nova. **Casts**: the creator's confirmed Cast was flat
  black (either mapping; upstream 4432 on OpenGL: green). Two translator
  bugs in its composite shader, which picks eight of its ten textures
  through the texture buffer: samples with no LOD were dropped (fork
  `026ee57a`), and a buffer word's texture was taken from its position,
  not from the GXP's table (fork `e2630a8a`). The confirmed Cast now
  matches the creator's preview (01-research, "The Cast composite").
  Both shared, both siblings played with them.
* ☑ Startup: the dialog that flashes, and the cut-off message and patch
  version text on a green background. A warm-save and an empty-save scan
  both showed the patch introduction on black. Re:NOVA and stock Vita3K
  place the version text against the left edge of the title. A faster
  capture caught a faint panel just before the Sega logo. Two captures
  reproduce its opening-animation dimensions, which fit the fixed
  save-data card, and the log records a slot `0xffffffff` lookup. The
  same flash also appears on stock Vita3K OpenGL. A diagnostic build
  confirmed `sceSaveDataDialogInit` used `FIXED` mode with display type
  `LOAD` and slot `0xffffffff`. The fixed card was built with a finished
  substatus. The runtime now skips that card and still returns the guest's
  slot-query result. RTX 4090 warm- and empty-save startup captures show
  no flash. Continue still shows the normal save list, confirmation and
  completion dialogs and reaches Nova Interior. The patch-version label
  is baked into the title background atlas. The complete glyph is visible
  in the atlas and clips at the same viewport edge in the Re:NOVA and
  stock Vita3K captures. The owner's patch report can include the
  source-to-display comparison in `02-baseline.md`. A 2× Radeon replay
  with the current patch captured 1,973 frames across warm and empty
  starts and reproduced neither the flash nor the reported green panel.
* ☑ Graphics reports from #224 and our own sweep (character creator,
  hub, each area type, cutscenes, UI at scale 2–4). `02-baseline.md`
  records the reports, the matched shots and the findings.
* ☑ **The sweep's tooling** (what the other port did, 01-research "Other
  ports", and what it lacked):
  * **Story-point saves**: the hub save (`build/saves/hub-lv3/`), then
    saves for each area type and chapter made with SuperNova's CLI or
    `tools/novasave.py` from `event_boot_parameter.csv`'s steps (R8). The
    other port had no way past hand play: "no route to the ruins found".
  * **Routes**: a save fixture (copied per run, hashed before and after,
    the owner's saves never touched), the steps to a place (`to-quest.py`
    recognising screens, not inputs keyed to frame numbers, which drift
    with load times), screenshots at named points, FPS windows with a
    floor, and a **compare** against the previous run of the same route
    and against upstream (OpenGL here). Its `route.py` (save fixture,
    inputs, shots, windows, compare) is the model; ours is written fresh.
    `tools/compare-frames.py` measures selected regions at Vita pixel
    coordinates and writes a labelled comparison sheet when requested.
    Both mappings reached Steel Wastelands 1 from `new-game-nova` on AMD
    Vulkan at 1× and 2×. Both mappings were also compared at the hub at
    those scales. The hub HUD checks at 3× and 4× passed with `external-host`.
    `to-wastelands.sh` checks the spawn minimap before reporting success.
    The Quest Gate route from `sweep-hub` reached Gran Water Rig 2 with both
    mappings at 1× and 2×. Gran Water Rig and Ancient City showed different
    haze across launches. Both quests use randomized weather patterns, and
    a warm Ancient City 2× repeat showed rain and haze. Match weather as
    well as the spawn and camera for those comparisons. Visually selected
    pairs closely match in the foreground and distance at both scales.
    File-read tracing identifies the clear, rain and sandstorm effects
    when they load. Both mappings loaded the same clear effect in each
    quest. Both 1× pairs have identical foreground crops at the matched
    20-second checkpoint. The distant crop differs by 1.094 RGB levels
    in Gran Water Rig and 0.0013 levels in Ancient City.
    `double-buffer` has reached a representative spawn from all six area
    types at both 1× and 2× on AMD. Izuna, Sail and Lutina advanced through
    Ancient City's first fights and reached the Sea Dogios encounter.
    The Nova Interior route also reached the rock corridor beyond spawn.
    Stock Vita3K OpenGL reached Large Spire and Nova Interior at 1×, with
    the same geometry and different lighting. Stock Vulkan closed at the
    hub load on Radeon. Vita footage shows stronger bloom in the Large Spire
    courtyard and brighter rock surfaces at the same Nova Interior spawn.
    Both Vulkan mappings match in the Large Spire static crops. The
    Nova Interior lighting difference is visible at 1× and 2×. The
    fork's Qt OpenGL and Vulkan runs both reproduced the darker view at
    2×, while stock 4432 OpenGL is brighter. Stock 4432 Vulkan also
    showed brighter rock and stronger bloom on the RTX
    4090 at the 2× spawn. Nova's quarter-resolution pass now uses the
    Vita's base-2 exponentials, restoring bloom and bringing four rock
    and floor crop means within 2.6 RGB levels of stock at the first
    checkpoint. The corrected Large Spire and Flame Highlands replays
    restore bloom at both scales.
    The current build also has 1× and 2× comparisons for the hub, Ancient
    City and Gran Water Rig against stock Vulkan. Gran Water Rig's
    distant haze differs by 2.57 RGB levels in the same-4090 1× replay
    and by 1.49 in the matched Radeon 2× replay. Stock Vulkan shows
    both haze levels. Its captures do not expose the weather IDs.
    The current Flame Highlands replays at both scales also match the
    stock Vulkan control, which lacks the dark patch in stock OpenGL.
    Stock Vulkan also matches the current Large Spire courtyard at both
    scales and shows no long shadow, consistent with the nearby Vita
    view. The current Nova Interior replays show the same entrance
    geometry, markers and bloom as stock Vulkan at both scales.
    The animated rock glow varies between samples.
    The Quest Gate reached Steel Wastelands 1 at both scales on
    the current build. Its foreground terrain and player shadow agree
    with stock Vulkan. Lighter-haze runs at both scales show the
    rock formations visible in stock Vulkan with high accuracy.
    The Gran Water Rig HUD, update notices, Quest Gate, item list and
    equipment panels agree at 2×, 3× and 4×. Continue completed at
    all three. DPI-aware window captures confirmed the complete
    save dialogs at 4×.
    See `02-baseline.md` for the sweep results.
  * **Known trouble spots to include** (faults the other port found in its
    own renderer; ours may not have them): the player's shadow edges
    (line primitives), Lutina and Fildia's close-up colours (sRGB), Fildia
    on the bridge against near ground geometry, particle strips and beams
    (instancing), the party missing in the ruins, dark bands on field
    ground, the captain's death scene (a fade that ran double speed at
    60 fps). Matched Vita bridge shots now confirm Fildia's close-up
    colours and the railing and doorway occlusion. Four matched
    opening shots also confirm Lutina's close-up colours against
    stock Vulkan and Vita. The animated Nova Interior corridor rock
    glow cycles at both scales and in stock Vulkan. The Planet's
    Future shows the same blue-purple circular attack effect as Vita
    around Air Dogios, and the same Emergency Code beam. The 2× replay
    also shows the complete rings with the same colour and transparency.
    The Steel Wastelands replays at 1× and 2× show smooth sword arcs
    and discrete combat effects in the field named in the particle strip
    report. The Vita recording shows comparable gold and blue impact
    effects. See `02-baseline.md`.
    The final bridge shots have a blue tint on Fildia that the Vita
    capture lacks.
    The tint also occurs on Radeon with generated mipmaps disabled.
    A direct Radeon replay reproduced it without the preceding movie.
    Using framebuffer copies in place of shader interlock also
    reproduced the tint. The same Radeon run with the retail Japanese
    patch and movie archives still shows it.
    The 4090 shows gold with either mipmap setting in the direct scene
    and with default settings from the full movie lead-in.
    Switching the Radeon to `external-host` mapping renders gold in
    the same direct close-up. The transfer fix in fork `20a21cfd` also
    renders gold on Radeon at 1× and 2× with `double-buffer`. It
    completes the framebuffer copy before the texture upload can
    read its guest memory destination. The bridge fades agree at
    30 FPS. See `02-baseline.md`.
  * **Real-Vita reference**: frames from a published playthrough, one a
    second, kept local and indexed by scene (the other port's
    `reference-index.md` approach), as ground truth where upstream is
    wrong too (the Casts were: green on OpenGL). The owner OKed it
    (2026-11-26); never committed. `tools/reference-frames.py` (fetch, one
    frame a second, contact sheets) is ready, with a playlist of the early
    game (WasabiGalaxy's creator, intro and mission 1). AyaAnnyGaming's
    60-part playthrough is available as public storyboards and through
    the creator's Dailymotion mirror. Selected clips from the mirror
    provided a direct reference for the Large Spire courtyard, Nova
    Interior Area 1 and Fildia's bridge sequence. See `02-baseline.md`.
* ☑ AMD (Radeon 760M) and NVIDIA (RTX 4090), Vulkan. The 4090 ran Japanese
  1.05 with `double-buffer` in Gran Water Rig 2 at 1× through 4× and in
  Steel Wastelands 1, Ancient City 1, Flame Highlands 2, Large Spire 1
  and Nova Interior at 2×. The field HUD rendered at each scale, and
  movement or combat was captured beyond spawn in all six areas. Field
  samples settled at 30–31 FPS with zero NativeCPU escapes and zero
  native-to-JIT calls. The Nova Interior party cleared three Emergency
  Codes and crossed two encounter barriers with Izuna, Sail and Lutina.
  A level-100 fixture then reached the exit and entered Area 2. All
  three companions rendered in the Gigadion arena, and the player could
  move and attack after the load.
* ☑ **Pop-in on first sight** (01-research, "First sight of a pipeline"):
  objects whose pipeline is new are skipped until it compiles in the
  background, so a cutscene seen once can show a character missing. Nova
  is story-heavy. Decided (D8): a draw waits up to 250 ms for its
  pipeline, from a budget, then is skipped as before (fork `a8d5e811`,
  this game's profile only). An empty-cache replay at story step `1010010`
  recorded the first cuts with Lutina and the player visible on entry.
  Empty-cache replays captured Fildia's bridge evacuation. Playing the
  preceding movie from `6030050` gave a 0.77-second fade-in, close to the
  Vita video's 0.70 seconds. Direct loads at `6030060` faded in faster.
  An empty-cache replay at `7210020` captured the Grand Act 2 ruins
  cutscene with both actors visible across the sampled cuts. The wide
  shot matches the Vita storyboard. A copied level-150 save at
  `9040010` gained access to The Promised Time on Very Hard when the
  prerequisite quest 90030 received a Very Hard clear rank. The
  empty-cache 1× Radeon and 2× RTX 4090 replays both entered the
  quest and captured Raven's opening cutscene. The 1× replay reached
  the playable fight. The 4090 then cleared the opening form on Normal
  with a copied Hunter fixture, used all three lifts and defeated Raven
  on the build with the transfer fix. The empty-cache 1× recording
  begins before the finishing hit. Juno and the party render as soon as
  they appear in the sampled cuts of the post-battle ending, including
  the later pedestal sequence. See the matched Vita shots in
  `02-baseline.md`.
* ☑ Rock walls near Steel Wastelands 1's start: the texture-buffer load
  error is gone since fork `026ee57a`. Both mappings draw the same dark,
  stepped layers. A Vita recording shows the same shapes near spawn
  (`02-baseline.md`).

**Exit:** a sweep of all areas and the character creator matches upstream
Vita3K's correct output (or hardware footage) at scale 1 and 2.
The build with fork `20a21cfd` passed the six-area and Cast creator
sweep at 1× and 2×. `02-baseline.md` records the reference comparisons
and the 1× Flame Highlands timing control. The cold-cache post-battle
ending check passed on the same build.

## Phase 5 — PC features (M) ◐

* ☑ Resolution scale. `[display] scale` applies to the field render pass.
  The 480×272 logical target uses 4× MSAA with a 960×544 colour surface.
  Vulkan applies the sample layout and resolution multiplier. Gran Water
  Rig 2 produced 960×544 and 1920×1088 rendered frames at 1× and 2×.
* ◐ 60 fps option if the frame pacing allows it (ss-delta D16's approach,
  overrides per D30 for code that assumes 30). The game is built for it
  (01-research, "Other ports"; the other port runs it): the limiter waits
  `60 / fps` vblanks with `fps` at `*(0x82474314) + 0xcc`, written 30 once
  at `0x8178c5f2`, whose startup also overwrites the physics step
  constant `0x82474334` (0.016) with 1/31. So 60 = `fps` 60 + step 0.016,
  live-switchable from the per-frame task `0x81a7756c`. Then check: the
  vblank callback `0x81a24874` adds 1 whatever the notify count (a late
  host vblank loses game time); the game polls with 200 µs
  `sceKernelDelayThreadCB`, so host sleep precision matters.
  The prototype exposes `[display] frame_rate` in the INI and the Display
  settings menu. The default is 30. Selecting 60 applies the paired clock
  and physics settings after 1.05 initializes them and the runtime verifies
  an eboot module with the camera timing override. Returning to 30
  restores both values. See `02-baseline.md` for the timing runs.
  The matched captain cutscene replay compared the movie lead-in,
  bridge, and exterior transition. Bridge shots and fade durations were
  comparable. The in-engine bridge rendered at about 30 FPS with either
  setting. At 60 FPS the first black hold was 5.56 s shorter, matching
  the difference between lead-in player teardown and bridge render-target
  setup. The exterior hold was 0.80 s shorter, mostly before the exterior
  player initialized. See `02-baseline.md` for the log comparison.
  The sword swing, jump, movement distance and sampled enemy leaps kept
  comparable timing. The camera override allows a one-vblank update at
  60 FPS. Matched 250 ms stick inputs produced the same yaw and pitch at
  60 FPS and restored 30 FPS in Gran Water Rig 2. The Sword and Partizan
  both chained and jump-cancelled after confirmed hits at 30 and 60.
  The grounded Sword opener now compensates for the earlier follow-up
  update at 60 FPS. In the guest-tick 30 → 60 → 30 replay, successful
  400 ms taps started the second swing 28 vblanks after the first at
  both rates. The original Just Attack marker ran at +12 in every
  block, and all three produced Just Attack when the follow-up was
  timed about 443 ms from the first swing. Results at a fixed 450 ms
  tap interval varied with the input poll phase. Matched post-hit
  jump cancels put an upper bound of 760 ms for Sword and 560 ms for
  Partizan, measured from the opening input. The earliest accepted
  input remains unmeasured. Keep 60 FPS experimental, with 30 as the
  default. Stable sign-off still needs the active Phase 7 field session
  and cutscene audio timing checks.
* ☑ **Confirm button**. Settings → Game → Confirm button writes
  `[game] confirm_button` in the INI. Circle is the default and the
  setting applies after restart. The Cross layout swaps the physical
  Circle and Cross bits at Nova's pad conversion load, so their gameplay
  actions swap too. Vita dialogs follow the same choice. An older eboot
  uses Circle for both. In-game prompts keep the original icons.
  SynthSy found the pad conversion in the original game. The 1.05
  recompiler override and verification are recorded in the research
  and baseline notes.
* ☑ **Controls**. `[controls] pstv_mode = true` verified at 30 FPS with an
  SDL virtual gamepad and a physical Xbox Series X controller. L2 moves
  the item cursor, and R2 consumed a healing item on the physical pad.
  F (L3) cycles the map and H (R3) toggles free aim. Both keys are
  configurable, and Right Shift reaches the guest as Select. The keyboard
  replay also covered WASD, IJKL, Q/E, C/X/Z/V, arrows, Return, and U/O.
  Front touch changed the map, opened and closed the main menu, toggled
  free aim, and used a sub-palette healing item. Nova's manual lists
  those four front actions. Rear clicks over the same regions had no
  gameplay effect in the field. Keep `pstv_mode = false` by default for
  the Vita layout and its direct sub-palette access. See the baseline.
* ☑ **Mouse camera**. Nova uses the shared frontend's relative mouse input
  and Settings → Mouse. Tab or middle-click captures the cursor. R3
  switches to the game's free aim with PS TV controls enabled. The
  mouse drives the native camera through the same right-stick input path
  in both views. A Windows 30 → 60 → 30 FPS replay covered both views.
  The owner also confirmed the mouse camera in a hands-on test. See the
  baseline for the measured turns.
* ☐ **Save import/export** is deferred until a decrypted Vita save is
  available. When resumed, check both directions with backups and test
  whether a save made without the English patch loads with it. See "Saves"
  above for the planned test tooling.
  * Slot records: a real Vita keeps every save slot's record (the title,
    subtitle, details, icon and time the Load dialog shows) in one file,
    `sce_sys/sdslot.dat`; Vita3K keeps one `SlotParam_<N>.bin` per slot.
    nishinji's Vita3K-Savedata-Utility (MIT) documents the conversion:
    header `SDSL\0\0\0\0\0\x01` padded to 0x200; byte 0x200+N = 1 if slot N
    is used; slot N's 1 KiB block at 0x400 + N×0x400, holding the 844-byte
    `SceAppUtilSaveDataSlotParam` (Vita3K's struct, size checked) then 180
    zero bytes. The siblings' importers make up an "Imported" record and
    drop the Vita's. Re:NOVA's import reads `sdslot.dat` when the save has
    one (the real records), and export writes one, so a save goes back to
    a Vita. Written in our front end, credited. Only if Phase 2 shows the
    game uses SceAppUtil save slots. Offering it to the siblings is the
    owner's call.
* ◐ Add-ons. **The player's own add-on files are needed** (01-research,
  "Add-ons": unlike Soul Sacrifice Delta, the game and 1.05 don't carry
  the add-on quests' definitions or the add-on items' table rows). The
  installer takes add-on (addcont) dumps as utakata's does, including
  plain decrypted folders (`<id>/<id>.cpk` + `sce_sys/param.sfo`, which
  Vita3K reads as they are). The Windows run opened all 25 archives,
  claimed and saved all seven item sets, and entered Gran Energy Rush
  solo on Normal. Paid side-story and fixed-level DLC challenge entry
  remain open. See `02-baseline.md` for the late-save fixture checks.
* ☑ **INI layout**. Verified the generated defaults, startup from an
  existing INI, and live Controls and Display changes. The settings
  menu preserved the custom bindings, mouse sensitivity, and an existing
  comment through a 30 → 60 → 30 FPS round-trip. See the baseline.

**Exit:** the settings work from the INI, a hardware save loads, and the
game plays at the chosen scale and frame rate.

## Phase 6 — Ad hoc multiplayer (M) ◐

* ☑ Reuse ss-delta's Phase 10 (ad hoc via Vita3K, 127.0.0.N, `--player N`,
  LAN). Re:NOVA's profile enables per-player saves, settings and logs
  and exposes local and LAN settings.
* ☑ Trace the [1.05 call path](01-research.md#ad-hoc-multiplayer-calls-eboot-105)
  on two peers. Windows loopback passed Network Check, bound both game
  sockets to host UDP 3663 (guest port 3658 and virtual port 5), and
  exchanged discovery and game datagrams. The host appeared in the
  guest's refreshed party list.
* ☑ Form a four-player party on Windows loopback. All four bound their
  own UDP 3663 socket, showed the full party and sent and received game
  datagrams with every other peer.
* ☑ Launch a two-player quest on Windows loopback. Both peers entered
  Large Spire Reaching The Heavens on Hard and saw each other move.
* ☑ Launch the same quest with four Windows loopback peers. All four
  reached Area 1, with player 4's movement visible on the other copies.
* ☑ Recheck the early story quest launches. Searching for Comrades passed
  with two and four players and Seeking Gran Crystal passed with two.
  See the [Phase 6 baseline](02-baseline.md#ad-hoc-multiplayer-phase-6-2026-11-30).
* ☑ [Windows host and Android guest](02-baseline.md#windows-and-android-lan-2026-12-13)
  cleared Searching for Comrades over LAN and returned to base together.
* ☐ Test two Windows PCs and four players across two PCs.
* ☐ Recheck the repeated overhead name seen with cloned saves.

**Exit:** a 4-player quest across copies on one PC and across two PCs.

## Phase 7 — Public alpha compatibility sweep (L) ◐

Use disposable copies of known saves. Keep the originals, edited inputs
and in-game resaves separate and private. Record the starting step, edits,
build, language, route and observed result. A seeded menu entry proves
neither that its unlock works nor that the quest can be completed.

* ☑ [Packaged Windows opening](02-baseline.md#windows-installer-and-opening-campaign).
  New Game through training, Steel Wastelands 1, the base, the first
  Bridge briefing and the Multiplayer Room unlock. Reloaded both base saves,
  cleared Searching for Comrades and reloaded The Demon Above Us at level 5.
  Verified Seeking Gran Crystal at the Quest Gate after a further restart.
* ☑ [Reusable edited saves](sweep.md) for the Bridge, final quest,
  postgame and crew tutorial. Keep private inputs out of the repository.
* ◐ Sample middle, late, final and postgame steps. Play consecutive
  objectives without intervening edits at several points. Check real-time
  and prerendered scenes, English and Japanese, and chapter transitions.
* ◐ Enter every major biome, fight representative bosses including a
  Gigantes, and exercise each playable class and weapon category.
  [Level 60 Hunter under RDP](02-baseline.md#public-alpha-sweep-under-windows-rdp)
  reached Nova Interior combat and Gran Water Rig 2. The level 150
  [final quest replay](sweep.md) reached the Gigantes fight with Lutina.
  [Halo Training](sweep.md#class-and-weapon-checks-december-15) exercised
  all four classes and eleven weapon categories. The two-hour test also
  covered Flame Highlands 2 on Hard. Individual Force hits remain open.
* ☑ Exercise crafting, upgrades, facilities, crew and customization.
  [Grand Act I and postgame](sweep.md#grand-act-i) covered the four
  section leaders, lab research, facility development and placement,
  all four class selections and equipment changes. The [Weapon Shop
  run](sweep.md#weapon-shop) covered crafting two Swords, extending
  one with a donor, assigning a Generalist to the Class Counter and
  recreating the character as a Newman Hunter.
* ☑ [Japanese DLC field entry](sweep.md#japanese-reload-and-dlc) with
  Ranger in Ancient City Time Attack and Force in Steel Wasteland Point
  Attack. Paid episode launches remain unverified.
* ◐ Save from edited states, restart, reload and verify quest, inventory
  and character state. Repeat suspected blockers with a natural save
  and compare with Vita3K before assigning a cause. Step `9090090`
  passed a save and reload after incapacitation and return to base.
  Verified the extended and stored Swords after restart and the recreated
  character on Japanese reload. [Crew assignment](sweep.md#crew-assignment-and-recreation)
  persisted across restart without recreation. An empty slot after
  recreation still needs comparison. [Upstream 4626](sweep.md#upstream-crew-comparison-december-15)
  exited loading both edited and natural control saves.
* ☑ [Midgame and late-game multiplayer](sweep.md#windows-and-android-lan)
  between Windows and Android through field entry and combat.
* ☑ [Two hours of active 60 FPS field play](sweep.md#two-hour-field-test-december-1415-2026)
  in Flame Highlands 2 on Hard averaged 59.68 FPS. No logged hitch
  over 100 ms during the loop. Keep 30 FPS as the default.
* ◐ The game audio meter showed no sustained silence during its sample.
  Listen for distortion, brief dropouts and dialogue sync during scenes.
* ◐ [Alpha findings](alpha.md#known-issues-and-gaps). The ZIP64 failures
  occurred in setup. The original Force slowdown did not recur on the
  idle host. The crew difference after recreation remains unattributed
  because the reference failed on both saves. Route translation findings
  to the owner for Arks-Layer.

**Alpha exit:** representative coverage above on NativeCPU, stable Windows
and Android builds, working cross-platform play, no known reproducible
port-side progression blocker or save corruption. Publish known issues
and coverage gaps with the alpha. Full sequential story completion,
exhaustive side quests, rare combinations and wider hardware coverage
continue with post-release playtesting.

## Phase 8 — Release and platforms (M, then L per platform) ◐

The first public release targets **Windows and Android arm64**.

* ☑ [Local candidate and shared dependency checks](02-baseline.md#windows-candidate-and-sibling-regressions).
  Before publishing, make both pinned revisions available from the
  public submodule URLs and verify a recursive checkout.
* ☑ [Windows setup](windows.md) with the kit's `make-setup.py`, offline
  firmware, on-PC compilation, add-on import, language selection (D7),
  upgrade and reinstall checks. Keep `make-dist.py` for private tests.
* ☑ [Android debug APK](android.md). Verified on-device compilation of
  PCSG00351 1.05, English gameplay and save reload after an in-place upgrade.
* ☑ [Signed Android install and upgrade](02-baseline.md#signed-android-install-and-upgrade).
  Thor loaded the same Hunter in Japanese and English across an in-place
  upgrade. Classic ZIP worked after two ZIP64 failures.
* ☑ [Linux x86-64 setup and Steam Deck smoke test](02-baseline.md#linux-on-steam-deck).
* ☑ [macOS Apple Silicon ZIP and M5 smoke test](02-baseline.md#macos-on-apple-silicon).
* ☐ iOS, following ss-delta's platform work.

## After the first public release

* ☑ **RecompLauncher manifest** (D10). Desktop packages include setup
  inputs for the dump, separate update, English patch ZIP and movie CPK.
* ☑ Test Easy Setup and Play in RecompLauncher on Windows and Steam Deck
  with a clean game dump and a separate English patch ZIP.
* ☐ Test an upgrade over an existing installation before submission.

---

## Decisions to record in Phase 0

* **D1 — Approach and toolchain:** the family's (ss-delta D1/D17, utakata
  D4): AOT-recompiled code in the shared fork, shared submodules.
* **D2 — Nothing derived from the dump, firmware, the English patch or
  Arks-Layer's repos is committed or redistributed.** Arks-Layer is
  credited first and foremost in the README and releases; the port's
  licence states it does not cover their work.
* **D3 — Target:** PCSG00351 update 1.05 with the player's own Arks-Layer
  English patch (rePatch) as the supported way to play; v1.0.1
  (`cbb89bb1`) is the reference build for testing. Plain Japanese works
  as a by-product. **Hypothesis to confirm in Phase 2:** the patch is data
  only, so patch updates need no rebuild.
* **D4 — Names:** title **Re:NOVA**, project id and repo `re-nova`,
  executable `re-nova.exe` (owner, 2026-11-24).

## Risk register

| # | Risk | Mitigation |
|---|---|---|
| R1 | Upstream black-screen regression is in our fork's base | First task of Phase 0; bisect 4040–4100 |
| R2 | Memory mapping: this game wants `external-host`, ss-delta `double-buffer` | Per-game profile setting now, real fix in Phase 4 |
| R3 | Nobody on the project reads Japanese | Test with the EN patch; screen-recognition navigation; machine translation for internal notes only |
| R4 | The patch keeps changing (v1.0.1, Discord betas) | Port never depends on patch content; known-hash list is informative only; triage rule |
| R5 | `libsmart` / `libface` (unknown, likely camera) | Phase 2 finds the callers; stub or recompile |
| R6 | Arks-Layer's terms (no redistribution, credit, no contributions by AI) | D2; player supplies the patch; owner handles reports |
| R7 | Shared fork changes break ss-delta or utakata | Additive changes only; both siblings rebuilt and played before every shared push; recompiler code hashes compared (Phase 1 rules) |
| R9 | Our fork lags upstream (base 2026-10-09), e.g. the boot hang upstream fixed | Phase 1 updates `games` from upstream with the sibling checks |
| R10 | Another port exists (Project Nativ based, Arks-derived English, GPL) | Its findings used as facts, checked in our binary and credited; none of its code, and nothing of its localization (D2) |
| R11 | Testing over RDP: the remote display runs at 32 Hz (every game capped at 30–32 fps) and window screenshots can go black | Frame-rate measurements at the PC's monitor only; `frame:` captures when screenshots fail |
| R8 | No late-game saves (forum CMA backups need the uploader's AID) | Own early save, then SuperNova 1.26's CLI for story progress and flags (owner's OK to run it), or `tools/novasave.py` for levels and items |
