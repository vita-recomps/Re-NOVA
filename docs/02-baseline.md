# 02 — Baseline

How the game runs before any of our work: upstream Vita3K and our fork's
generic `Vita3K.exe`, with the English patch v1.0.1 unless noted.

## Setup (2026-11-25)

* Upstream Vita3K portable in `extracted/vita3k/`: v0.2.1 build 4152
  (`38bce160`), the copy ss-delta uses, with its own `fs/` and firmware
  3.74 (both PUPs). Config: Vulkan, `disable-surface-sync: false`,
  `memory-mapping: double-buffer` (default), system language English,
  volume 0.
* The game: installed from the dump zip (app + 1.05 merged into
  `ux0/app/PCSG00351`; the zip's `rePatch/` is ignored by Vita3K, so these
  runs use the **original Japanese 1.05 data**).
* Our fork: the generic `Vita3K.exe` (v0.2.1 4348-`c43094b3`, built
  2026-11-23 for utakata), copied to `build/fork-p0/` with its own
  `config.yml` (as above, plus `high-accuracy: true`), `pref-path` on the
  same `fs/`.
* The PC had **no default audio output** during these runs (Windows lists
  the sound devices, but none is the default endpoint): SDL and Cubeb both
  fail to open one.

## First boots (2026-11-25), Japanese 1.05 data

| Run | Result |
|---|---|
| Upstream 4152, Vulkan, SDL audio (validation layers on, then off) | **Host crash** 12 s in: `EXCEPTION_ACCESS_VIOLATION`, read of 0x0, right after `libngs` (HLE) loads. Reproduced 2×. |
| Upstream 4152, Vulkan, Cubeb audio | Same crash. Cubeb can't open a context either. |
| Fork 4348, Vulkan, SDL audio | Passes `libngs` ("no audio device: the game runs without sound"), then **hangs**: black screen, window title stuck on "Please wait, loading...", the process idle (0.2 s CPU in 5 s), 1.2–1.3 GB. Reproduced 3×. |
| Fork 4348, `ngs-enable: false` | Same hang. |

* **The upstream crash is the missing audio device**, not the game: our
  fork falls back to a silent audio adapter when none opens (fork commit
  `92e719f4`, 2026-10-19), upstream has no fallback and dereferences the
  missing one when NGS starts. Upstream needs a run with an audio output
  before it says anything about the game.
* **The fork's hang** comes about 1.5 s into the game, after: the five
  bundled modules and the firmware modules load (`libfiber`,
  `libsystemgesture`, `libngs` HLE, …); render targets 1024×576 and
  960×544 (plus 120×68) are created; the game lists `app0:` four times and
  opens `NOVA_FileList_Vita_patch.cpk`, `_movie.cpk` and
  `NOVA_FileList_Vita.cpk`; the first shaders compile. Then nothing.
  Turning NGS off doesn't change it, so audio isn't the cause. This
  matches the community's "black screen after the splash" on upstream
  builds 4100–4190 (build 4040 works), and our fork's upstream base is in
  that range. **Hypothesis** until bisected.
* **With an audio device** (at the PC's own monitor, not over RDP),
  upstream 4152 no longer crashes and **hangs the same way** as the fork.
  So the hang is upstream's, not our fork's.
* **Bisected on upstream's published builds** (2026-11-25, Vulkan,
  Japanese 1.05 data, 40 s after launch; "works" = the window title shows
  an FPS count): 4152, 4221, 4256, 4263 hang; 4269, 4272, 4292 and 4432
  (today's) reach the "PHANTASY STAR NEW PROJECT" splash at 30 FPS.
  Builds 4264–4268 weren't published. Between 4263 (`f34f11ee`) and 4269
  (`9409e2ec`) upstream has six commits, none in our fork: three on GXM's
  display queue (`fc9fadfc` follow the firmware's display queue limits,
  `bb2e1fb1` serialize additions, `8b2f8520` reject additions after
  terminate), two on the CPU's stop requests (`29685a0d`, `8c676196`) and
  one on showing GXM waits (`9409e2ec`). `fc9fadfc` uses the game's
  `displayQueueMaxPendingCount` as the queue's capacity and stops waiting
  for an empty queue after an addition when the count is one; its message
  says it fixes another game's launch hang. **Hypothesis:** it is Nova's
  fix too.
* **Confirmed in our fork:** `re-nova.exe` (Phase 1's front end, built
  early) with `fc9fadfc` and the two display-queue commits after it
  (`bb2e1fb1`, `8b2f8520`) cherry-picked boots to the opening at 30 FPS.
  So `fc9fadfc` (or the three together) is the fix.

## `re-nova.exe` with the display-queue fix (2026-11-25)

Fork `d483f896` + the `re-nova` profile + the three GXM commits (local
branch `re-nova`), JIT only (no recompiled modules yet), Vulkan, scale 1,
the front end's defaults (`double-buffer`, surface sync `exact`, high
accuracy). English patch 1.0 ("v1.0.1") and the English cutscene CPK
copied over the installed files.

* Boot: logos, the opening movie (MP4 through `libscemp4`/AvPlayer, plays
  correctly), the in-engine intro, all at 30 FPS. **Start** skips the
  opening movie; **Select** skips the New Game story movie (Start doesn't).
* Title screen in English, "English Patch v1.0.1" at the bottom left,
  "ver. 1.05" at the bottom right. **Circle** confirms, **Cross** closes
  dialogs.
* At the title the game reports PSO2 save data ("PSO2 Save Bonus Award":
  the PSO2 Crew join the Cold Sleep Chamber), and at New Game a demo save
  ("Import save data?", answered No). Neither exists in this file system.
  **Hypothesis:** Vita3K answers the game's check for another title's save
  as found. Harmless (the bonus is a reward), to look at in Phase 2.
* The New Game story movie has the English hard subtitles of the cutscene
  CPK.
* **Character creator:** menus in English; the premade characters on the
  race screen and the base characters render correctly. **After a base
  character is confirmed, the player character is drawn as a black
  silhouette** (only the eyes lit): the community's most-reported bug,
  reproduced. With `RENOVA_MEMORY_MAPPING=external-host` (a debug switch in
  the profile) the same step draws it **correctly**. The community says
  casts then break on Vulkan: not checked yet. → Phase 4.
* The game probes its add-ons by name at boot: `addcont0:DQST…01`–`65`,
  `DITM…01`–`181`, `DCSS…20`–`52`, `DBCO…01`–`33` (none installed).
* Warnings worth noting: `sceAppUtilSaveDataSlotSearch` is a stub (the game
  uses SceAppUtil save slots); NGS's equalizer module is unimplemented in
  Vita3K (the fork has `ngs.effects` for this, as vekta-mercenary uses);
  the screenshot functions are unimplemented.
* The fork's `Vita3K.exe` doesn't flush its log when closed: a trace-level
  log ends ~0.3 s into the run. The front-end executables flush on close
  (ss-delta's `close` waits for that), so the hang is easier to study with
  `re-nova.exe` (Phase 1) or by bisecting.
* Side note: the game lists `app0:` before opening its CPKs, which fits the
  community report that a stray, renamed copy of the patch CPK in the
  folder broke the translation (**hypothesis**: it may mount CPKs it finds
  by listing).

## To the first quest (2026-11-25)

`re-nova.exe` as above, English patch, `RENOVA_MEMORY_MAPPING=external-host`
(so the player is drawn), JIT only.

* Character creator through: race, class, base character, voice (the
  close-up renders correctly), **name**. The front end draws no keyboard
  on desktop: typed text reaches the game's keyboard dialog while it is
  open (`libime`, HLE). The test driver can't type (no `text:` step), so
  the owner typed the name ("Nova") and pressed Enter; accepted.
* "Start the Game" → the game's "will be saved, continue?" (Yes/No,
  default No) → Vita3K's system save dialog (**Cross** confirms there,
  as the system setting says) → "Saving complete", the slot shown as
  `Nova/ハンター Lv1/0:03` (the system dialog's text isn't translated).
  Files: `savedata0.bin` (569,108 bytes), `system.bin` (384),
  `SlotParam_0.bin` and `SlotParam_255.bin` (844 each). A copy is in
  `build/saves/new-game-nova/`.
* A story movie (English hard subtitles; Select skips it), an in-engine
  scene (English dialogue, the player textured), loading, the training
  room, a translated tutorial panel ("Moving and Camera Usage"), then
  **"The following quest has begun: Movement Basics"**: the player walks
  and attacks under control, HUD in English. **30 FPS throughout** (19
  samples while walking and attacking: 30–31).
* Through all of this, `libult`, `libsmart` and `libface` never load.

## Without the English patch: the original Japanese data crashes in our fork

The original 1.05 `NOVA_FileList_Vita_patch.cpk` and the original movie
CPK put back, same `re-nova.exe`: the screen stays **black** (30 FPS, the
game running). 0.4 s into the game it looks up `dropitemicon06.axs` and
`.aai` by a bare name (`stat_file`: "Cannot find device"), then a thread
reads through a bad pointer in the eboot (`PC 0x81af351c`, `LR
0x81af0fcb`, `r1 = r2 = 0x0deadbee`) and keeps faulting: 11,521 invalid
reads and 3 host access violations, **identical in three runs**, and the
same without the save. **Upstream 4432 with the same data showed the
splash at 40 s and never made that lookup.** The English patch's data
doesn't take this path at all. So our fork (base 2026-10-09 plus the three
display-queue commits) differs from current upstream somewhere the
Japanese data reaches. → Phase 1 (bring the fork up to date with
upstream, then retest); the English patch is the supported way to play
(D3), so it doesn't block the port.
