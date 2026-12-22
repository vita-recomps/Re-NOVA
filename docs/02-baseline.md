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

## Without the English patch (2026-11-25)

The original 1.05 `NOVA_FileList_Vita_patch.cpk` and original movie CPK, as
**decrypted by Vita3K's install** (`extracted/decrypted-1.05/`), same
`re-nova.exe`: boots normally, 30 FPS, no faults.

**Retracted:** a first attempt reported that the Japanese data crashed in
our fork (a bad pointer in the eboot after a lookup of `dropitemicon06`).
That run used the files from `extracted/dump/`, which are the dump's
**encrypted** (PFS) files: the game was reading garbage. Only the
`rePatch/` files and Vita3K's installed copies are plain CPKs.

## Phase 4 rendering sweep (2026-11-26)

* On the Radeon 760M, both `external-host` and `double-buffer` ran at 1×
  and 2× from copies of `build/saves/new-game-nova/` through the four
  training lessons into Steel Wastelands 1. All four renderer captures
  show the player, Lutina, the minimap and the layered rock formations.
  A crop of the wall on the left was pixel-identical between mappings
  at each scale. All four logs report NativeCPU, zero
  escapes, zero native-to-JIT calls and no unhandled texture-buffer loads.
  Captures, logs and save hashes are under `build/phase4/`. The fixture
  and the owner's save retained their SHA-256 hashes.
  The five-second post-capture windows sampled 16–31 FPS with
  `external-host` at 1× and 30–31 FPS in the other three cases. The 2×
  runs started with local shader caches from the matching hub tests.
  The 1× performance difference still needs a repeat measurement.
* Copied saves with story progress `10039` and `1010020` both load at
  the hub by Storage. The `1010020` save supplies repeatable hub views.
  A generic field HUD also matches the hub, so the Wastelands route
  checks the spawn minimap. `build/saves/sweep-hub/` (progress `9090090`,
  Hunter level 60 and six quest unlocks) also loads at the hub and makes
  the later Quest Gate regions accessible for the sweep below.
  [Sega's description of quest selection](https://psnova.sega.jp/system/)
* At 1× and 2×, the hub's foreground terrain crop is pixel-identical
  between the two mappings. The player, Storage terminal and HUD are
  visibly intact in all four runs. The area banner, idle animation and
  effects vary in timing between frames. All four runs sampled 30–31 FPS
  after loading and finished with zero NativeCPU escapes. The local
  comparison sheet is `build/phase4/hub-comparison.jpg`.
* One cold `external-host` 2× run reached the hub at the route timeout.
  The log records two frames taking 7.8 s and 13.4 s with zero new
  pipelines logged for either frame. The warm run reached the field HUD
  22 s after the save dialog. The cause of the cold-run stalls is open.
* `external-host` at 3× and 4× reached the hub at 30–31 FPS after load.
  The 2880×1632 and 3840×2176 renderer captures show the HUD, action
  palette and Storage prompt in the expected places. This covers the hub
  HUD. The local sheet is `build/phase4/hub-ui-scales.jpg`.
* Upstream Vita3K 4432 OpenGL loaded the same copied save and reached a
  Fildia dialogue scene. That run timed out during keyboard-driven
  dialogue. A retry ended before title with an unhandled write to
  `0x10` and a Dynarmic PC of `0x0`. The timed same-hub reference remains
  open.
* The Vita recording shows the same dark, stepped ledges and bands near
  the Steel Wastelands 1 spawn at about 4:58 and 5:08. Public 320×180
  storyboard frames were available (`yt-dlp -f sb0`), so they can verify
  the outline and placement of the rocks. Fine texture comparison needs
  higher-resolution frames. The local comparison sheet is
  `build/phase4/wastelands-comparison.jpg`. [Vita playthrough, Part 2](https://www.youtube.com/watch?v=HBOnVTUE8kM&t=298s)

### Gran Water Rig 2

* The Quest Gate route from `build/saves/sweep-hub/` selects the first
  Gran Water Rig 2 quest and checks the field HUD and spawn minimap. Initial
  retries timed out at the gate because the floating label moved with the
  camera, even though the game had loaded the hub. The route now locates
  the label and makes short camera corrections before walking into the
  gate. Each run loaded a copied save and checked the source hashes.
* The Phase 2 closeout replay ran `to-quest.py --until water_rig` from boot
  on Windows with the copied `sweep-hub` save and the English patch.
  Continue, the hub, the Quest Gate and the Gran Water Rig 2 spawn took
  154 seconds end to end. The field inputs sampled 30–31 FPS on Radeon
  760M Vulkan at 1×. NativeCPU reported zero escapes and zero native-to-JIT
  calls. The isolated test slot was restored and checked by hash.
  Captures and the log are under `build/phase2-gate-smoke/`.
* On Radeon 760M Vulkan at 1×, both mappings reached the spawn and sampled
  30–31 FPS for five seconds. Two static foreground terrain crops were
  pixel-identical between mappings. The captures show the player, minimap,
  HUD and bright weapon effect under both mappings. The pulse of the weapon
  effect varies by frame. Sega's press captures show the area's green haze,
  water and vertical rock formations from another viewpoint. Stock Vita3K
  4432 OpenGL at 1× reached the same spawn and also shows the haze.
  [Sega press captures](https://www.4gamer.net/games/232/G023268/20141031008/)
* At 2×, both mappings reached the spawn at 30–31 FPS. One first visit with
  `external-host` lacked distant haze in both renderer captures. The next
  run with the same mapping and install showed haze through the 20-second
  capture. `double-buffer` showed haze on its first visit. The first
  `external-host` visit logged ten new pipelines at area entry and had no
  compile log for fragment shader `3c78c51d`, which compiled at area entry
  on the `double-buffer` first visit and the `external-host` repeat. The
  runs did not hold the weather constant. The warm runs with
  both mappings in the same 2× install gave pixel-identical foreground
  crops and showed the haze through the 20-second samples. All successful
  runs logged zero NativeCPU escapes and zero native-to-JIT calls.
  The local sheets are `build/phase4/gran-water-rig-1x-comparison.jpg`,
  `build/phase4/gran-water-rig-2x-comparison.jpg` and
  `build/phase4/gran-water-haze-first-vs-repeat.jpg`.
* In a follow-up diagnostic at 2×, the same `external-host` install
  lacked haze again, including after clearing a fragment-shader skip
  trigger. The trace never saw `3c78c51d` submitted. This run cannot
  isolate whether the shader contributes to the effect. A run with the
  RenderDoc layer lost its game window before title and yielded no GPU
  capture. The quest uses weather pattern `201`, with four entries
  including rain and sandstorm. Matching by appearance gives close
  results across mappings (see the follow-up below). A run with an
  independently verified weather preset is still needed to attribute the
  missing shader or haze to the renderer.

### Flame Highlands 2

* The Quest Gate route selected the first Flame Highlands 2 quest on
  Radeon 760M Vulkan with `double-buffer` at 1× and both mappings at 2×.
  The captures show the player, minimap, blue ground lighting and particle
  effects at 30–31 FPS. At 2×, a foreground terrain crop is pixel-identical
  and both mappings show dark silhouettes along the upper background.
  Stock Vita3K 4432 OpenGL at 1× shows these silhouettes at the same spawn,
  along with stronger bloom, speckling and sharp shadows. The local sheet
  is `build/phase4/flame-highlands-2x-comparison.jpg`.
* With base-2 exponentials enabled, RTX 4090 replays at 1× and 2×
  restore the blue bloom and yellow light on the floor. The four sample
  crop means agree between those scales within 0.6 RGB levels. Three
  also agree within 1.3 levels of the stock OpenGL scene. The fourth
  crosses a dark region in the stock image. See
  `build/phase4/flame-highlands-shader-exponentials.jpg`.

### Ancient City 1

* The Quest Gate route selected the first Ancient City 1 quest with
  `double-buffer` at 1× and both mappings at 2× on the Radeon 760M. The
  player, minimap and entrance markers rendered at 30–31 FPS. Distant
  brown haze appeared in the 1× captures and the first 2× captures were
  clear in both Re:NOVA Vulkan and stock Vita3K 4432 OpenGL. A repeat in
  the same `external-host` 2× install showed rain and blue-grey haze in
  all three captures through 20 seconds. The quest uses weather pattern
  `601`, with four entries including rain and sandstorm. These runs
  establish haze at both scales. The follow-up below compares visually
  similar dry views from both mappings.
  Retries covered a gate pillar collision and a camera overshoot. The route
  now searches across the screen for the gate label and aligns before walking.
  The initial test entered solo. The world map also showed Large Spire 1
  and Nova Interior from the same fixture. The local sheet is
  `build/phase4/ancient-city-comparison.jpg`.

### Large Spire 1 and Nova Interior

* Both Quest Gate routes from `sweep-hub` reached their first quest spawns
  on Radeon 760M Vulkan at 1× and 2× with `double-buffer`. Large Spire
  shows the player, tiled courtyard and minimap. Nova Interior shows the
  player, glowing rock channels, entrance markers and minimap. The visual
  comparison shows consistent geometry at both scales and all four runs
  sampled 30–31 FPS. Stock Vita3K 4432 OpenGL reached the same spawns at 1×
  and drew the same geometry, player and HUD. Large Spire has much stronger
  bloom and a broad courtyard shadow in the stock frame. Nova Interior
  has a brighter foreground and stronger highlights in the stock frame.
  Stock 4432 Vulkan closed after loading the hub save, with a null write
  in the log. Retries with synchronous compilation and with
  `external-host` also closed before the gate. Vita footage of Large
  Spire's courtyard shows strong bloom. The long shadow in the stock
  OpenGL image is absent in the nearby Vita view. Re:NOVA's two Vulkan
  mappings gave pixel-identical crops of the left floor, central path
  and top wall in a fresh 1× pair. The weather and encounter state in
  the Vita footage are unverified. In Nova Interior Area 1 the Vita shot
  matches the entrance markers and corridor layout, with brighter rock
  faces than Re:NOVA in the two sampled regions. The local comparison is
  `build/phase4/vita-late-references/late-area-vita-comparison.jpg`.
  [Large Spire on Vita](https://www.dailymotion.com/video/x2i4mop?start=1132)
  [Nova Interior Area 1 on Vita](https://www.dailymotion.com/video/x2ih3pp?start=79)
  The local sheets are `build/phase4/large-spire-comparison.jpg` and
  `build/phase4/nova-interior-comparison.jpg`.

* A fresh 2× stock OpenGL comparison reached the same Nova Interior spawn.
  The runtime reported a 1920×1088 render surface, displayed in the 960×544
  capture. The brightness gap is visible at both 1× and 2×, particularly
  on the right-hand floor. Two rock crops in the 2× Re:NOVA frame average
  27 and 25 on the 8-bit RGB scale. The same crops average 36 and 38 in
  the stock 2× frame. A temporary OpenGL control in the Re:NOVA frontend
  closed before title during early GXM setup. A Vulkan 2× replay with
  high accuracy disabled skipped the shader-interlock path and reached
  the same spawn. Its right floor crop rose from 68 to 77, below the
  stock OpenGL crop's 102, and the left rock crop remained darker. The
  contribution of individual render passes remains open. The comparison
  sheet is `build/phase4/nova-interior-backend-and-scale.jpg`.
* The Qt executable built from Re:NOVA's fork reached the same 2× spawn
  on OpenGL and Vulkan. Its four crop means were 26.9/24.8/31.3/68.5 on
  OpenGL and 25.1/26.1/31.2/72.1 on Vulkan. Re:NOVA Vulkan gave
  27.0/25.0/31.7/68.1. Stock 4432 OpenGL gave 36.0/37.7/49.1/102.1.
  Within these runs the larger difference follows the runtime build.
  Stock 4432 contains upstream changes to OpenGL gamma-correct surface
  writes (`cde9ceb9`) and sampling (`1fa28a29`), including scene-start
  texture reads. Their contribution to this scene is a **hypothesis**.
  See `build/phase4/nova-interior-runtime-controls.jpg`.
* Stock 4432 Vulkan reached Nova Interior Area 1 on the RTX 4090 at 2×
  with `double-buffer`. The window screenshot had 125% desktop scaling,
  so the comparison rescales its overlapping region against renderer
  captures taken at the same spawn. At the first checkpoint, four rock
  and floor crop means were 37.5/39.3/48.0/119.7 for stock Vulkan and
  26.6/25.7/31.1/79.5 for Re:NOVA Vulkan on the same GPU. The brighter
  stock view also has stronger bloom around the entrance markers and
  weapon.
* Nova's quarter-resolution pass uses three USSE exponentials in shader
  `04a265d2`. Stock translates them to `Exp2` (`c23da146`). The fork
  supports that translation as a per-game option. Enabling it changed
  those three instructions from `Exp` to `Exp2` in a fresh cache and
  restored the pronounced bloom in the 4090 Vulkan 2× replay. At the
  first checkpoint the four crop means were 40.1/39.0/49.2/118.0, all
  within 2.6 levels of stock. Later frames have larger differences as
  the light animates, so direct pixel comparisons depend on timing.
  See `build/phase4/nova-interior-shader-exponentials.jpg`.
* The corrected Re:NOVA build also reached Large Spire 1 at 1× and 2×
  on the 4090. The bright courtyard bloom returns and the long stock
  OpenGL shadow is absent, as in the Vita view. The four sample crop
  means agree within 2.1 RGB levels between scales. Three were within
  3.6 levels of the stock 1× capture. The fourth was brighter than the
  stock crop where the long shadow crosses it.
  See `build/phase4/large-spire-shader-exponentials.jpg`.
* A Radeon run started with a copy of the pre-fix shader cache. The
  runtime detected the feature change, rebuilt it, and generated both
  the post-process shader and the pipeline cache under `vk26-exp2`.
  A second run loaded the migrated cache and reached Nova Interior at
  1×. Bloom returned around the entrance markers and weapon, with all
  four sample crops brighter than in the original Radeon 1× replay.
  See `build/phase4/nova-interior-1x-shader-exponentials.jpg`.

### Upstream hub and startup

* Vita3K 4432 OpenGL reached the hub at 1× with the `sweep-hub` fixture.
  Its terrain shows sharp rectangular dark regions and speckling in a
  view where Re:NOVA Vulkan has continuous shading. The first run stopped
  at the Quest Gate camera alignment. A retry with more precise keyboard
  holds reached Gran Water Rig 2, where the stock capture shows haze as
  well as similar sharp shadow boundaries and speckling. The local hub
  comparison is `build/phase4/sweep-hub-upstream-opengl-1x.jpg`.
* At 1×, the patch version label reaches the left edge of the title in
  both Re:NOVA Vulkan and Vita3K 4432 OpenGL. The warm-save Re:NOVA startup
  scan sampled 157 window captures over 31 seconds. It showed the patch's
  introduction on black, followed by the Sega and tri-Ace logos and the
  opening movie. A 155-capture scan with an initially empty test save
  directory showed the same sequence. Neither scan showed a green card.
  The sampling rate leaves the reported brief dialog unresolved.
* The patch version label is baked into `nova_ui_title.aif`, the title
  background atlas supplied by the English patch. Its complete first
  glyph is visible in the decoded atlas. The game crops that glyph at
  the left edge of its title viewport. The original and patched title
  layout, texture list and widget script are byte-identical. Comparing
  Re:NOVA's renderer capture with stock 4432 OpenGL at 1× gave a mean
  absolute difference of 0.0091 RGB levels over the lower-left label
  region. Insetting the label in the patch artwork would address the
  clipping. The private source-to-display comparison is in
  `build/phase4/title-source/source-to-display.png`.

### RTX 4090 Vulkan

* The original Japanese 1.05 game booted to the title and displayed the
  PSO2 bonus dialog in a clean test install. The log confirms RTX 4090
  Vulkan, `double-buffer` and NativeCPU at 960×544. The six-second title
  sample stayed at 30–31 FPS, and shutdown reported zero escapes and zero
  native-to-JIT calls. This covers boot and title rendering. Local captures,
  FPS samples and the log are under `build/phase4/rtx4090-smoke/`.
* A copied `sweep-hub` fixture entered Gran Water Rig 2 on Hard from the
  Japanese Quest Gate. The 1× replay shows the player at spawn and moving
  farther into the field with a weapon swing. The 2×, 3× and 4× spawn
  frames show the field HUD, minimap and action palette in place at
  1920×1088, 2880×1632 and 3840×2176. A separate 2× Ancient City 1 run
  entered brown haze, then showed enemies and a weapon swing beyond the
  entrance markers. The field samples settled at 30–31 FPS. Shutdown logs
  report `double-buffer`, NativeCPU, zero escapes and zero native-to-JIT
  calls.
* Three more 2× runs reached Flame Highlands 2, Large Spire 1 and Nova
  Interior. Frames beyond spawn show the first objective in Flame
  Highlands, enemies on the courtyard steps in Large Spire, and the
  opening rock corridor in Nova Interior. Each has a weapon swing and
  the field HUD. The final samples were 30–31 FPS with zero NativeCPU
  escapes or native-to-JIT calls. The source fixture matched the local
  `sweep-hub` hashes. Local frames and logs are in
  `build/phase4/rtx4090-gameplay/`, with a `checkpoints.jpg` overview.
* The same `sweep-hub` fixture entered Steel Wastelands 1 at 2× through
  the Japanese Quest Gate. The normal-difficulty story quest showed the
  Chain and Gran Burst help panel, then the player moved beyond spawn and
  locked on to a level-3 G Krada. The field tail sampled 30–31 FPS.
  Shutdown logged zero NativeCPU escapes and zero native-to-JIT calls.
  Captures and counters are in `build/phase4/rtx4090-gameplay/steel-2x/`.
* Nova Interior Area 1 on the 4090 rendered Izuna, Sail and Lutina at
  spawn and through the four-enemy Emergency Code. The objective reached
  3/4, then Kisara reported completion and the reward appeared. A replay
  with a copied level-100 fixture also removed the encounter barrier and
  showed all three companions following the player after it lifted.
  The main-corridor retry crossed two encounter barriers with the party,
  then cleared the third Emergency Code. The objectives required four,
  eight and three enemies, respectively. The last capture is still in
  Area 1. The field tail was 30–31 FPS with zero NativeCPU escapes or
  native-to-JIT calls.
  Checkpoints are in `build/phase4/rtx4090-gameplay/interior-party/` and
  `build/phase4/rtx4090-gameplay/interior-corridor/`.
* The follow-up level-100 replay cleared Area 1 again and took the exit.
  A timed jump over the last ledge triggered the fade. The first captured
  playable checkpoint on the far side shows the Gigadion arena and all
  three party HUD entries. Subsequent frames show Izuna, Sail and Lutina
  in the arena and confirm movement and an attack after the load. The
  2× field tail sampled 30–31 FPS with zero NativeCPU escapes or
  native-to-JIT calls. See
  `build/phase4/rtx4090-gameplay/area2-retry/checkpoints.jpg`.

### Graphics report coverage

The character-creation reports describe invisible, incorrectly coloured or
corrupted models in the editor and in the field. The cutscene reports do
not name individual shots. [Vita3K compatibility issue #224](https://github.com/Vita3K/compatibility/issues/224)

| Check | Result so far | Remaining coverage |
| --- | --- | --- |
| Creator and player textures | The corrected Vulkan build rendered the race gallery, base preview and confirmed male Cast on Radeon at 1× and RTX 4090 at 2×. Sega's Vita creator screenshot shows the same armour and grey/orange palette. The player renders in the hub and in all six area types. | Other creator choices were outside this preset check. |
| Hub and HUD | Both mappings render the hub at 1× and 2×. The 4090 compares the field HUD, update notices, Quest Gate, item list and equipment panels at 2×, 3× and 4×. | Continue completed at all three scales. DPI-aware captures show the complete save dialogs at 4×. |
| Field terrain and effects | Current 1× and 2× captures of all six representative area types have stock Vulkan or Vita references. The Nova Interior corridor's rock glow cycles at both scales and in stock Vulkan. Air Dogios's blue-violet rings agree with Vita by visual comparison at 1× and 2×. The 1× Emergency Code beam also agrees. Steel Wastelands combat shows continuous weapon arcs and discrete impact effects at both scales. | See the Steel Wastelands samples below. |
| Cutscenes | Empty-cache replays cover the opening, Fildia's bridge evacuation, the Grand Act 2 ruins and Raven's opening and post-battle ending. The matched Vita shots show the same actors, occlusion and effects, allowing for the different player character. | See the first-view comparisons below. The bridge fade was checked from its movie lead-in. |

The creator comparisons are `build/phase4/creator-vulkan-1x-2x.jpg` and
`build/phase4/creator-cast-vita-1x-2x.jpg`.
[Sega's Vita character creator screenshots](https://psnova.sega.jp/chara/create/)
[Vita race gallery recording](https://www.youtube.com/watch?v=D0RarW9WH4Y&t=138s)

### Phase 4 follow-up

* Matched the spawn and camera between mappings at 1× and 2× for Gran
  Water Rig 2 and Ancient City 1. In visually comparable captures, the
  same-scale foreground terrain crops matched to within 0.001 on the
  8-bit RGB scale. Gran Water Rig's distant crop differed by 1.007 at 1×
  and 0.220 at 2×. Ancient City's clear-looking pairs differed by 0.018 at
  1× and 0.002 at 2× in the distant crop. A different pair with visibly
  different sky and lighting differed by 6.087 at 1×. Changing the rain
  choices in a test copy of the base archive still produced a dry spawn.
  The matching relies on rendered appearance. The active weather IDs and
  the way the game selects the initial weather remain unverified.
  The local sheet is `build/phase4/weather-mapping-comparison.jpg`.
* An unmodified 1× Gran Water Rig pair loaded `eff_map_wea_shine02.axs`
  and its animation under both mappings. After about 20 seconds the
  foreground terrain crop was pixel-identical and the distant crop's
  mean absolute RGB difference was 1.094 on the 8-bit scale. A five-second
  pair had a 3.231-point distant difference, so the samples still vary
  with capture time under the same effect. The trace and captures are in
  `build/phase4/double-buffer-1-gran-water-20261127-070840/` and
  `build/phase4/external-host-1-gran-water-20261126-215004/`.
* The 1× Ancient City solo pair loaded `eff_map_wea_shine06.axs` and its
  animation under both mappings. The foreground crop was pixel-identical
  and the distant crop differed by 0.0013 RGB levels on average at 20
  seconds. See `build/phase4/weather-effects-matched.jpg` for both quests.
* A copied `sweep-hub` save reached Ancient City 1 with Izuna, Sail and
  Lutina selected. The Radeon Vulkan 1× capture shows the player and all
  three companions at spawn. The route continued past the entrance markers
  to the first encounter, with enemies, terrain and the party HUD visible.
  A longer replay advanced to the Sea Dogios encounter with all three
  companions and picked up enemy drops. The replay timed out in that area.
* A solo Nova Interior replay on Radeon Vulkan at 1× moved beyond the
  entrance markers into the rock corridor. A camera turn shows the nearby
  rock faces and glowing channels with the player and HUD in view. That
  route covers the opening passage. The local sheet is
  `build/phase4/double-buffer-1-nova-interior-20261126-204035/interior-route.jpg`.
* A faster startup capture sampled 903 frames in 31 seconds. It caught a
  faint panel in one sample about 12 seconds in, between the patch card and
  Sega logo. The log records `sceSaveDataDialogInit` and a missing slot
  parameter for slot `0xffffffff` around the same point. The panel had no
  readable text. A save-dialog flash is a **hypothesis**. The patch card
  stayed black in this run.
* A separate run reproduced the panel in two consecutive samples. At
  480×272 it grew from 344×200 to 358×208. The previous run grew from
  344×200 to 360×208. Those bounds fit the fixed save-data card's 760×440
  design at half scale during its opening animation. Both logs record a
  `sceSaveDataDialogInit` lookup of slot `0xffffffff` before the Sega logo.
  Stock Vita3K OpenGL also showed the flash between the patch card and
  Sega logo. The small rectangle in both flashes matches the fixed
  save-data card's 160×90 icon at the same animated scale. The evidence
  points to the fixed save-data overlay. The brightness-enhanced local sheet is
  `build/phase4/startup-pc-overlay-comparison.jpg`.
* A diagnostic build confirmed the flash's source. The guest called
  `sceSaveDataDialogInit` in `FIXED` mode (1) with the `LOAD` display type
  (2). The runtime checked slot `0xffffffff`, then built the fixed card
  while the substatus was already `FINISHED` (2). The trace and the
  902-sample startup capture are in `build/phase4/dialog-trace-20261127-070328/`.
* The overlay now skips the completed fixed-load query for the sentinel
  slot. The guest still receives its slot-query result. On the RTX 4090,
  neither the warm-save capture (906 samples) nor the empty-save capture
  (902 samples) showed the opening card. The same scan detects the
  pre-fix card in the diagnostic capture. A copied save reached Nova
  Interior through Continue after the normal Load, confirmation and
  completion dialogs. The test restored the original executable and
  test save and checked their hashes. The local captures are in
  `build/phase4/startup-4090-retry/`.
* Repeated the patched startup at 2× on Radeon with fork `bf7770fc`. The
  987 warm-save and 986 empty-save samples show the introduction on
  black. The scan found neither the known flash nor a green panel. The
  same scan detects the flash in the pre-fix capture. The current clips
  and scan results are under `build/phase4/exit-startup-*`.
* On an empty shader cache, a copied save set to story step `1010010`
  reached the first in-engine scene with Fildia and Lutina, then the hub.
  A second empty-cache run recorded 510 consecutive renderer frames from
  loading into the scene. The player and Lutina are visible on the first
  frame of their first shot, and the player's first close-up has its
  textures. Later checkpoints show all three characters in the dialogue.
  The local opening timeline is
  `build/phase4/cold-opening-20261126-203553/first-view-timeline.jpg`.
* A copied `sweep-hub` save at `6030060` reached Fildia's bridge
  evacuation scene at 1× from an empty shader cache. The 510-frame
  sequence records the opening shot and the first cut to the bridge
  crew. Later checkpoints show the scene progressing, then returning to
  the hub. Shutdown logged zero NativeCPU escapes and native-to-JIT calls.
  A second empty-cache replay captured 2,300 frames through the later
  bridge dialogue. The Vita footage matches the bridge crew, camera and
  red alert lighting. The opening shot's mean brightness rose from 10%
  to 90% of its plateau in roughly 0.35–0.39 seconds in the two Re:NOVA
  direct loads and 0.70 seconds in the Vita video. Starting the copied
  save at `6030050` played the preceding movie and gave a 0.77-second
  interval by frame count. The shorter fade was specific to the direct
  load in these tests. A separate attempt at `1010030` loaded into the
  hub and did not reproduce the early Magnas scene. The comparison is
  `build/phase4/vita-late-references/bridge-open-matches.jpg`.
  [Bridge evacuation on Vita](https://www.dailymotion.com/video/x2hspb9?start=1220)
* A shot-by-shot check of the longer cold bridge replay matches Fildia
  at the opening railing, in front of the yellow crest, and at the door
  in the Vita recording. The railing and doorway cover the same parts
  of her model in both. Her skin, armour and the pulsing red alarm light
  agree in the matched close-ups. This checks the bridge geometry clip
  and Fildia colour reports for the sampled shots. See
  `build/phase4/vita-late-references/exit-bridge-cuts.jpg`.
* A copied save at `7210020` loaded the Grand Act 2 ruins cutscene on
  Radeon Vulkan at 1× with an empty shader cache. The 1,260-frame sample
  shows both actors present across the recorded camera cuts. The Vita
  storyboard at 27:12 shows the same wide shot, bright sky and glowing
  character. The installed INI had no active `memory_mapping` setting
  and the runtime selected the new `double-buffer` default. Shutdown
  logged zero NativeCPU escapes and native-to-JIT calls. The local
  comparison is `build/phase4/vita-late-references/rank-grand-act-wide.jpg`.
  [Grand Act 2 ruins scene on Vita](https://www.youtube.com/watch?v=OtA4Qa6ANv4&t=1632s)

### Ground texture shimmer ablation and fix (2026-11-27)

Tested on Radeon 760M Vulkan from `build/saves/sweep-hub/` in Large Spire 1
(courtyard spawn + camera pan, `build/mip-test/`):

| Case | Far floor `lap2d` | Near floor `lap2d` | Far `grad_x` | Notes |
| --- | --- | --- | --- | --- |
| Baseline (`mipmaps = false`) | 41.62 | 41.73 | 7.91 | Heavy aliasing/speckle on stone tiles and stairs |
| `mipmaps = true` (`mip_count == 1` only) | 41.62 | 41.73 | 7.91 | Identical to baseline: terrain textures have 2–5 mips |
| Complete partial mip chains only | 40.39 | 41.49 | 7.21 | `-2.0` LOD bias still forces undersampling |
| Partial mips + 16× AF (`bias = -2.0`) | 39.52 | 30.23 | 10.17 | Near floor cleaner; far floor still speckled |
| Partial mips + clamped `bias >= 0`, no AF | 18.02 | 14.62 | 2.37 | Shimmer gone, but oblique ground blurs heavily |
| **Partial mips + 16× AF + `bias >= 0` + trilinear** | **32.41** | **30.23** | **7.46** | **Aliasing/shimmer removed while keeping floor sharp; HUD HP bar diff 0.19** |

Final `re-nova.exe` verification (with `mipmaps` omitted from INI to confirm
the new `true` default, NativeCPU, 0 escapes, 0 native-to-JIT calls, 0
critical log lines):
* Large Spire 1 at 1×: `lap2d` 32.44 far / 30.23 near, 30–31 FPS.
* Large Spire 1 at 2× (1920×1088): clean courtyard floor and HUD.
* Gran Water Rig 2 at 1× and Hub at 1×: smooth receding ground with sharp
  detail, 30–31 FPS.
* Sibling regression checks (isolated junction file systems, NativeCPU, 0
  native-to-JIT calls, 0 critical log lines): `ss-delta.exe` from Stage
  Select into its first quest (`generated mipmaps: off`, 32.4 FPS under RDP,
  default `ss-delta.ini` byte-identical) and `shinobido2.exe` from boot
  through the hub into the first mission field (`generated mipmaps: on`,
  30.2 FPS).

### Current-build checks against stock Vulkan

The Radeon captures use fork `bf7770fc` with its generated-mipmap and
`double-buffer` defaults. Stock Vita3K 4432 Vulkan ran the copied quest
fixture on the RTX 4090 at 2×. The stock window was captured with DPI
awareness and measures 1200×680. `tools/compare-frames.py` measures the
same regions after resizing both viewports to 960×544.

| View | Re:NOVA scale | Mean absolute differences from the stock capture in RGB levels |
| --- | --- | --- |
| Hub | 1×, 2× | Near ground 2.96 and 2.62, rock 2.56 and 1.22. The HP crop differs by 12.52 in the 1× sample and 1.82 at 2×. Inspection shows the same displayed values and bar layout, with crisper text and scan lines in the native 1× capture. |
| Ancient City 1 entrance | 1×, 2× | Near ground 2.98 and 1.51, platform 10.35 and 8.47, distant wall 8.93 and 8.23. Both render the entrance markers and rain streaks. |
| Gran Water Rig 2 entrance | 1×, 2× | After matching the displayed haze, near ground 2.52 and 1.39, water 4.62 and 3.24, distant haze 4.78 and 1.49. |
| Flame Highlands 2 entrance | 1×, 2× | Against stock Vulkan with high accuracy, lit floor 5.09 and 3.94, blue floor 3.20 and 2.21. The area crossed by the dark patch in stock OpenGL differs by 3.46 and 2.96. |
| Large Spire 1 courtyard | 1×, 2× | Against stock Vulkan with high accuracy, centre path 8.63 and 7.22, left floor 4.94 and 3.16, right floor 4.93 and 3.21. The mean brightness of each crop differs by at most 2.01 RGB levels. |
| Nova Interior Area 1 entrance | 1×, 2× | Against stock Vulkan with high accuracy, right rock 4.05 and 4.56, near floor 5.52 and 4.33, centre marker 6.89 and 4.32 in the first Re:NOVA frame and settled stock frame. The left rock varies with the phase of its glowing veins. |

The 2× Radeon runs sampled 29–31 FPS in Ancient City and 30–31 FPS in
Gran Water Rig with zero NativeCPU escapes and native-to-JIT calls.
The comparison sheets and region metrics are in `build/phase4/exit-*.png`
and `build/phase4/exit-*.json`.

Stock Vulkan and both current Re:NOVA scales show the same continuous
lighting at the Flame Highlands entrance. The dark patch in the stock
OpenGL reference was absent in the stock Vulkan control at the same
spawn. See `build/phase4/exit-flame-shadow-check.jpg`.

Both Large Spire scales show the bright courtyard without the long
shadow seen in stock OpenGL. The shadow is also absent in the new
stock Vulkan capture and the nearby Vita view. See
`build/phase4/exit-spire-stock-2x.png`.

The current Nova Interior replays sampled 30–31 FPS at both scales and
shut down with zero NativeCPU escapes and native-to-JIT calls. The
entrance markers, foreground geometry and bloom are visible in both
current captures and stock. The left rock target differs from stock by
about 19 RGB levels in the first pair and by 3.60 at 1× and 3.12 at 2×
when comparing both late captures. The animated orange veins appear in
different positions across samples. The late pairs show larger
differences in the floor and marker crops. See
`build/phase4/exit-interior-stock-1x.png` and
`build/phase4/exit-interior-stock-2x.png`.

The 4090 replayed the opening Nova Interior corridor at 1× and 2×
with the current build and at 2× in stock Vulkan with high accuracy.
The isolated Re:NOVA INI had generated mipmaps disabled.
Matched sword-swing frames show the same continuous green blade, glow
and shadow silhouette. The orange vein on the right rock brightens
and dims repeatedly in all three capture series. Its mean red values
range from 7.4 to 59.9 at 1×, 7.4 to 58.4 at 2× and 13.5 to 54.7
in the stock samples. See `build/phase4/exit-effects-corridor-comparison.jpg`.

#### Gran Water Rig haze control

The English patch and the retail 1.05 update supply byte-identical
`weather_property.csv` and `weather_sky.csv` tables. The read-traced 2×
Re:NOVA replay loaded the weather tables and showed the same brighter
haze as the first stock Vulkan capture. The mean haze RGB level was
95.59 versus 95.43, and the mean absolute difference
was 1.49 RGB levels. The haze difference was still only 1.91 six seconds
later. The trace recorded no separate named weather effect in this
window.

A second stock 2× run enabled high accuracy and showed a dimmer haze.
It matched the 1× Re:NOVA capture with means of 73.76 and 73.98 and a
mean absolute difference of 4.78 RGB levels. The two stock captures
differed by 23.38 in the same crop, similar to the original 23.50–24.80
mismatch. Both observed haze levels occur in both runtimes. The stock
captures do not expose the active weather IDs, so this test does not
isolate the high-accuracy setting from weather variation. See
`build/phase4/exit-rig-matched-*.png` for the labelled crop pairs.

A 1× replay of the current build on the same RTX 4090 and Japanese retail
fixture as stock also reproduced the brighter haze. It differed from
stock by 2.30 RGB levels in the near terrain, 4.08 over the water and
2.57 in the distant haze. The read trace recorded the weather table and
no separate named effect in this window. The game ran with generated
mipmaps and shut down with zero NativeCPU escapes or native-to-JIT
calls. See `build/phase4/exit-rig-same-host-regular.png`.

#### Steel Wastelands and HUD checks

The current build reached Steel Wastelands 1 through the Quest Gate at
1× and 2× on the RTX 4090. Both runs show the same spawn framing and HUD
and shut down with zero NativeCPU escapes or native-to-JIT calls. The
current local 2× story replay timed out in the fourth training exercise.

Stock Vulkan 2× reached the same spot in rain. The current Re:NOVA 1×
capture has clear air and the first 2× capture has orange dust. The
two near-floor crops differ from stock by 4.95 and 3.83 RGB levels at
1× and by 8.22 and 9.25 at 2×. The floor geometry and the player's
ground shadow agree in these samples. The distant view was checked
separately against a second stock run.

Stock Vulkan 2× with high accuracy and a new Re:NOVA 2× run both showed
the distant rock formations through lighter haze. The 1× clear view
and 2× repeat differ from the settled stock frame by 2.47 and 8.19
RGB levels in the distant crop. The mean brightness in that crop is
within 2.07 RGB levels at both scales. The 2× ledge crop differs by
4.15 RGB levels. The high-accuracy stock capture has a different
foreground light pattern. See `build/phase4/exit-steel-clear-1x.png`
and `build/phase4/exit-steel-clear-2x.png`.

In the earlier RTX 4090 Gran Water Rig 2 captures, the HUD lines up at
2×, 3× and 4× after normalizing to Vita resolution. Relative to 2×,
mean absolute RGB differences at 3× and 4× were 1.81 and 0.90 for HP,
1.25 and 0.70 for action buttons, and 0.70 and 0.48 for the top item slot.
See `build/phase4/exit-hud-*.png` for the measured regions.

The current RTX 4090 2×, 3× and 4× replays also captured the update
notice, Quest Gate help and map, hub menu, inventory, equipment menu
and weapon palette. All the in-game captures have the requested
render dimensions. After normalization to 960×544, the selected panel
crops differ by at most 1.39 RGB levels from 2×. The current item,
weapon values, selector and labels line up in the corresponding views.
The isolated UI tests had generated mipmaps disabled. Continue
completed at all three scales. The first window captures of the
system save dialogs measured 768×435. A DPI-aware 4× repeat captured
the full 960×544 dialogs, including the No, Yes and OK buttons. The
overlap with the earlier 2×, 3× and 4× captures differs by at most
0.02 RGB levels, confirming the crop was in the screenshot.
See `build/phase4/exit-ui-scale-comparison.jpg`,
`build/phase4/exit-equipment-scale-comparison.jpg` and
`build/phase4/exit-save-dialog-dpi-verified-4x.jpg`.

#### Final cutscene entry

Three empty-cache replays on the current build tested copied saves at
`9040060`, the final in-engine scene listed in the event table, and
`9040040`, its movie lead-in. At `9040060` the copied save was tested
with and without the table's `SF_Quest90040_Clear` flag. The lead-in
fixture had that flag and Normal rank A for quest 90040. All three loads
went to Storage in the hub. The record of the lead-in attempt is under
`build/phase4/exit-cold-final-lead-in-*`.

Two further fixtures exposed only Fulfilling the Mission and The
Planet's Future on the Nova Interior Quest Gate tab. A rank on
quest 90040 and the chapter unlock flags were insufficient to show it.
The prelude fixture also set `MP09_040_010` with its completion flag
clear. Continue still went to the hub.

The level-100 copied save with Tarnada reached The Planet's Future
through the Quest Gate with Izuna, Sail and Lutina. It advanced past
the first 13-enemy encounter and reached Air Dogios at level 82. The
fixture unlocked quest 90030 but the game still offered Very Hard.
The player was incapacitated in the Air Dogios encounter. The combat
record shows the party models, orange and white attack trails, and
the blue Emergency Code beam. The 1× test had generated mipmaps
disabled and logged zero NativeCPU escapes or native-to-JIT calls.
The quest and combat captures are in
`build/phase4/exit-planet-future-radeon-*`.

The Vita playthrough shows Juno on the lower level of the exploration
base at 9:07. At 11:23 the Quest Gate confirms Promise of Time on Very
Hard, under Nova Interior. This identifies the conversation and quest
selection to check with a fixture that has cleared The Planet's Future.
[Final quest entry on Vita](https://www.dailymotion.com/video/x2ii1v5?start=547)

The retail 1.05 `region08.quest_difficulty.csv` lists quest 90030 in
the `pass_quest` field for quest 90040 on Very Hard. Changing just
the 90030 Very Hard rank from absent to A in the level-150 copied
save made The Promised Time appear at the Nova Interior Quest Gate.
The existing story step `9040010` and the other flags stayed the same.

Cold-cache replays at 1× on Radeon and 2× on the RTX 4090 entered
The Promised Time and crossed the corridor into Raven's opening
cutscene. The matching shots show the player, party and Juno, with
gold highlights in the same places. The 1× controller reached the
first playable fight and targeted Rave Hufte and Gran Device before
its deadline. The 2× controller captured the opening scene and arena
entry. Both runs shut down with zero NativeCPU escapes and
native-to-JIT calls.
See `build/phase4/exit-final-vh-quest-radeon-20261127-153425/` and
`build/phase4/exit-final-raven-opening-matched.jpg` for six matched
shots across the two scales.

A separate 2× cold load at `9040060` still returned to the hub with
both Very Hard ranks and `SF_Quest90040_Clear` set. This fixture
loaded successfully and displayed the hub's update notice.

Adding only the 90040 Very Hard rank to the first fixture also exposed
Normal and Hard at the Gate. On Normal at 1×, the 4090 passed the
first form, then reached the taller ring platforms and the level-29
Raven target. Its controller timed out during that phase.
See `build/phase4/exit-final-normal-4090/`.

The 4090 replayed that route on the build with fork `20a21cfd`.
The party disabled the lower flank targets and reached the stationary
level-29 Raven target above them. At the center disk, interacting
changed the active ring from blue to orange. The replay ended at
the arena deadline with zero NativeCPU escapes and native-to-JIT
calls.
See `build/phase4/exit-final-normal-transfer-finish-4090/` and
`build/phase4/vita-late-references/raven-forms/aya60-battle-detail.jpg`.
[Final battle and ending on Vita](https://www.youtube.com/watch?v=8VVhpYRP-CY&t=89s)

A separate Ranger fixture reached the fight and displayed the selected
rifle. The rifle stayed idle during the fire attempts. The same
controller moved the character left at 2,897 HP throughout that movement
and captured both unarmed and spear attacks after changing slots.
That run reached the upper-ring phase and shut down with zero NativeCPU
escapes and native-to-JIT calls. The controls and weapon selections are
in `build/phase4/exit-transfer-ranger-equipped-4090/`.

The Vita playthrough shows the lifts at the center and right of the arena
and the third lift to Raven's pedestal. A level-150 Hunter fixture with
Tarnada took that route on the 4090 at 1×. The player landed a 279-damage
hit on the last target, followed by the white fade into the ending. The
final strike is in `build/phase4/exit-transfer-vita-route-4090/last-strike-result.png`.
[Final lifts and strike on Vita](https://www.dailymotion.com/video/x2ii7b3?start=105)

A second cold-cache 4090 run on fork `20a21cfd` used a copy of the same
Hunter fixture at 1× with `double-buffer` and default generated mipmaps.
The timed inputs missed the third lift. A live correction moved onto the
visible blue lift cue and interacted, then the player defeated Raven with
the recorder already running. The captures follow the awakening, the
orb strike, the golden sequence and the later pedestal scene. The replay
reached the ending movie and credits, then closed with zero NativeCPU
escapes and native-to-JIT calls. The test restored and hash-checked its
original save, executable, settings and cache. The extended recording
has a gap late in the epilogue before the ending movie.

Compared frames immediately after representative cuts with Vita footage.
Juno and the party were present at the cuts to the first group shot, the
reverse angle under the red orb and the later group shots around the
pedestal and among the falling rocks. The awakening and pedestal fades
show the model as soon as the scene becomes visible. The party blocking
and Juno's glow agree in those shots. The footage uses a different player
character and cuts from the orb strike to the loading screen before the
later pedestal scene. The intermediate golden sequence was inspected on
Re:NOVA. The local comparisons are `first-view-vita-comparison.jpg` and
`continuation/late-first-view-vita-comparison.jpg` under
`build/phase4/exit-transfer-ending-capture-4090/`.
[Vita awakening and orb scene](https://www.dailymotion.com/video/x2ii7b3?start=143)
· [Vita pedestal scene](https://www.dailymotion.com/video/x2ii7b3?start=232)

The 4090 replay with a level-150 fixture and the default renderer
settings passed Air Dogios. The objective asks the party to survive
the timed encounter. The game displayed the enemy's drops before the
party crossed the adjacent ledge. The controller reached its time limit
while surveying the corridor to the next room. The Vita playthrough
shows a dark passage followed by a glowing barrier after the same
encounter. [Air Dogios and the route forward on Vita](https://www.dailymotion.com/video/x2ih3pp?start=1670)

At 00:47 on the Air Dogios survival timer, the current 1× replay
and Vita footage show the same blue-violet circular effect around
the shield, with continuous rings and a translucent centre. The
first encounter also shows the blue Emergency Code sweep at the
same screen height on Re:NOVA and Vita. Stock Vulkan reached the
same first fight with the same crew and captured the attack emblem
during an earlier phase of its animation. The local comparisons are
`build/phase4/exit-air-dogios-vita-effect.png` and
`build/phase4/exit-first-emergency-code.png`.

The 2× RTX 4090 replay with generated mipmaps on survived Air Dogios
again. At 00:45, a close camera shows part of the translucent
blue-violet rings with the shield filling most of the background.
The edge of the effect and the tint are visible at 1920×1088. The
next 2× run captured the full rings at frame 230. Their continuous
blue-violet outlines and translucent centre match the 1× and Vita
samples from a different camera angle and point in the encounter.
The first run ended with zero NativeCPU escapes and native-to-JIT
calls. The controller explored
the ledges after the fight and timed out before the next encounter.
Denser Vita footage shows the player jumping up by the chest,
then turning into a dark passage before fighting the next enemies.
Aligning the minimap outlines shows the Vita player moved east before
turning south. The 2× controller reached the south side of that turn
while still west of the passage.
On the next replay, a 300 ms forward jump followed by 1.1 seconds of
forward movement climbed the ledge. The timer expired before the
party continued east along it.
See `build/phase4/exit-planet-future-4090-150-2x/00000.png`,
`build/phase4/planet-future-vita-map-dense.jpg` and
`build/phase4/exit-air-dogios-2x-effects.jpg`.

#### Late bridge colour and fade at 30 FPS

The 1× Radeon replay from `6030050` with the default renderer settings
captured 6,537 frames through Fildia's last bridge shots and the start
of the exterior movie. Both fades match the Vita timing to within
0.07 seconds in the sampled region. Measured from 90% to 10% luma,
the fade to black took 0.37 seconds in Re:NOVA and 0.40 on Vita.
The movie's 10% to 90% fade-in took 1.33 and 1.40 seconds.

Fildia's torso briefly turns blue in the final bridge close-up.
Fifty-five of 101 Re:NOVA samples passed the blue threshold in a
torso crop. None of the 102 matched Vita samples did. One paired
crop averages RGB 48/102/151 in Re:NOVA and 225/181/96 on Vita.
The surrounding white flash and gold frames occur in both replays.
See `build/phase4/exit-captain-colour-pairs.jpg` for the comparison.
Two RTX 4090 cold-cache controls entered at `6030060` with the
Japanese retail data. All 150 sampled frames around the last close-up
stay below the blue threshold in each control, with generated mipmaps
on and off. The gold and white-flash crops match between those controls.
The base CPK supplies the `MP06_030_060` scene files. The retail 1.05
and English patch CPKs have no entries with that scene prefix.
An empty-cache Radeon replay used the same executable, English
fixture and `6030050` lead-in with generated mipmaps disabled.
The tint reproduced in 72 of 101 samples matched by the bridge
camera and actor pose. The blue field has a sharp horizontal edge
across Fildia's face in some frames. The Radeon issue occurs with
either mipmap setting in this route. Both GPUs report shader
interlock and double-buffer mapping.
The 4090 also replayed the full `6030050` movie lead-in from an empty
cache at 1×, with generated mipmaps on, shader interlock and
double-buffer mapping. The 101-frame window matched to the Radeon
close-up by camera and actor pose stays below the blue threshold in
every frame. The 4090 used retail Japanese data for both entry points.

The Radeon also reproduced the tint in a cold-cache 1× direct replay
from `6030060` with generated mipmaps on. Eighty-one of 150 samples
around the matched close-up passed the blue threshold. The preceding
movie is therefore unnecessary to reproduce the tint on this setup.
A RenderDoc-instrumented repeat still showed the tint and horizontal
bands. The triggered GPU capture landed on a clear frame between
distorted frames. The affected render pass remains unverified.
The same Radeon direct replay with ordered framebuffer reads disabled
used high-accuracy colour-surface copies for framebuffer fetch. The
tint still appeared in 86 of 150 matched samples. It can occur on
both the shader interlock and copy paths.

The Radeon direct replay also reproduced the tint with the retail
Japanese 1.05 patch and movie archives. It appeared in 84 of 150
matched samples with the default renderer settings. Both Radeon data
sets reproduce the problem, and both RTX 4090 entry points draw the
gold effect with retail data. The retail test restored the original
archives, settings, shader cache and copied save.

The Radeon direct replay with `external-host` mapping and otherwise
default settings renders gold. All 150 matched samples stayed below
the blue threshold. The matched camera and actor crops differed from
the 4090 reference by a median of 0.52 grey levels across six anchor
frames. The tested Radeon only reproduced the tint with
`double-buffer`.

A replay with a 64 KiB window for unsized uniform uploads still
showed blue in 86 of 150 matched frames. Its surface trace records a
960×544 framebuffer readback and a guest transfer from `0x60fe0080`
to `0x64910040` during the effect. The renderer next uploads a texture
from the transfer destination. The asynchronous transfer could still
be writing those rows when the upload reads them. Fork `20a21cfd` waits
for the readback and transfer to finish before the next renderer
command reads guest memory. With `double-buffer` and this change,
zero of 150 sampled Radeon frames around the matched close-up at
each scale passed the blue threshold. Both 1× and 2× replays exited
with zero NativeCPU escapes and native-to-JIT calls.

The same candidate passed a Radeon 1× Cast creator replay under
`double-buffer` with generated mipmaps disabled in the test INI.
The confirmed male Cast retained the dark armour and orange lights
of the earlier reference. The creator reached class confirmation and
exited with zero NativeCPU escapes and native-to-JIT calls.
See `build/phase4/exit-cast-transfer-order.png`.

See `build/phase4/exit-captain-radeon-mips-ab.jpg`,
`build/phase4/exit-captain-mip-controls.jpg`,
`build/phase4/exit-captain-lead-in-4090/` and
`build/phase4/exit-captain-direct-radeon-20261127-144248/matched-bridge.jpg`.
[Bridge climax on Vita](https://www.dailymotion.com/video/x2hspb9?start=1337)

#### Field regressions after the transfer fix

The Radeon 1× sweep with `20a21cfd`, `double-buffer` and default
mipmaps captured Gran Water Rig 2, Ancient City 1, Flame Highlands 2,
Large Spire 1 and Nova Interior Area 1. Each of those runs shut down
with zero NativeCPU escapes and native-to-JIT calls. Gran Water Rig,
Ancient City, Large Spire and Nova Interior settled at 30–31 FPS.
The 1× Flame Highlands sample settled at 21–22 FPS. Repeating the same
route with the build before the transfer fix measured 20–22 FPS.

At Gran Water Rig, the selected foreground, water and haze crops
differ from stock Vulkan by 2.49, 4.27 and 2.30 RGB levels. The Flame
Highlands light and floor crops range from 3.20 to 6.57. The selected
Large Spire floor crop differs by 4.04 levels. Ancient City had a
yellow haze over the far wall during the new sample, and Nova
Interior's orange rock glow was at a different point in its cycle.
The geometry, terrain markings and HUD align with the stock samples.

The 2× Radeon runs reached Nova Interior, Large Spire and Ancient
City. The 4090 reached Flame Highlands and Gran Water Rig at 2×
and Steel Wastelands at both scales. All seven of those samples settled at
30–31 FPS and exited with zero NativeCPU escapes and native-to-JIT
calls. The Flame Highlands floor crops at 2× differ by 2.01–3.93 RGB
levels from stock. The Gran Water Rig 2× foreground crop differs by
1.29 levels. Steel Wastelands rain agrees with stock Vulkan's rain
sample at both scales. The distant haze differs by 1.13 RGB levels
at 1× and 0.89 at 2×.
See `build/phase4/transfer-ordered-comparisons/`.

The same executable reached the confirmed male Cast preset from an
empty save at 1× and 2× on the 4090. Both captures show the grey
armour and orange lines in Sega's Vita creator reference. Both
ran with default generated mipmaps and shut down with zero
NativeCPU escapes and native-to-JIT calls. See
`build/phase4/exit-transfer-creator-1x-4090/` and
`build/phase4/exit-transfer-creator-2x-4090/`.
[Sega's Vita creator reference](https://psnova.sega.jp/chara/create/)

#### Shared-fork integration (2026-11-28)

Vita3K `games` merge `cf59ae49` preserves the transfer fix `20a21cfd`
and incorporates the current shared tip `0b97f2f9`. Both sibling
executables rebuilt and played from isolated copies of their saves.
Soul Sacrifice Delta reached the title and entered First Quest through
Stage Select (55–57 FPS in the field). Shinobido 2 loaded the Day 1
hub and entered its first mission (30–31 FPS). Both ran on NativeCPU
with zero native-to-JIT calls and zero critical log entries. Shinobido 2
had zero escapes. Soul Sacrifice Delta reported the same two firmware
escape sites as the pre-merge smoke run. The generated `ss-delta.ini`
was byte-identical to the one generated by a build of `0b97f2f9`.

#### Steel Wastelands combat effects

The other port's report identifies Steel Wastelands fights, with
particle strips joining separate effects into orange panels and
yellow-white wedges. Re:NOVA replayed the first Steel Wastelands fight
from a copied save on Radeon at 1× and 2× with fork `20a21cfd`.
Each run recorded two sequences of 185 frames under `double-buffer`
with default generated mipmaps. The attacks show smooth pale-green
sword arcs and blue circular effects at both scales. At 2× the first
fight also shows the gold impact sparks and damage numbers. The Vita
recording of Steel Wastelands at 05:16–05:20 shows discrete gold and
blue impact effects. The compared views have different camera angles,
characters and weather. Both runs shut down with zero NativeCPU
escapes and native-to-JIT calls. See `build/phase4/desert-vita-dense.jpg`
and the contact sheets under `build/phase4/desert-combat-transfer-*`.
[Vita fight](https://www.dailymotion.com/video/x2dsf39?start=316)
· [Other port's report](https://github.com/aggc01/phantasy-star-nova-recomp/blob/psnova/docs/psnova/picture-faults.md#orange-striped-panels-yellow-white-wedges-and-beams-2026-11-20-fixed-in-game_hostexe-1103)

#### Lutina's opening close-ups

An empty-cache Radeon 1× replay of `1010010` on fork `bf7770fc`
captured 1,461 frames, including the wreck exterior and conversation.
Lutina and the player are both visible on the first frame of the cut
from the wreck exterior into the conversation (frame 444). Four
shots were matched to stock Vulkan 2× using the same copied fixture
and to the Vita playthrough between 48.75 and 62.50 seconds.
Lutina's hair, costume and skin colours agree visually across the
three sources, including their soft highlights. Stock still has the
player hair corruption described in 01-research. The player in the
hardware footage uses a different preset. See
`build/phase4/exit-lutina-three-way.jpg`.
[Crash site on Vita](https://www.dailymotion.com/video/x2dsf39?start=48)

## Phase 5 — Frame-rate prototype (2026-11-28)

The Nova profile on fork `cf59ae49` exposes an experimental 60 FPS
setting. Tests used Radeon 760M Vulkan, the active Windows console
display, `double-buffer`, and default generated mipmaps. The two 1×
runs used copies of `sweep-hub`. Each measured three windows from the
same quest spawn, starting with the INI key absent, switching to 60 in
Display settings, then switching back to 30.

| Quest | Initial 30 mode | 60 mode | Restored 30 mode | Median / p95 at 60 |
| --- | ---: | ---: | ---: | ---: |
| Gran Water Rig 2 | 30.4 FPS | 59.6 FPS | 30.5 FPS | 16.69 / 18.25 ms |
| Flame Highlands 2 | 30.4 FPS | 59.8 FPS | 30.4 FPS | 16.67 / 17.42 ms |

The log confirms a physics step of `0.016` at 60 and `1/31` after
returning to 30. Both quests accepted movement after the switch and
exited with zero escapes and native-to-JIT calls. Flame Highlands held
30–31 FPS in the initial 30 mode, compared with 20–22 FPS in the Phase 4
controls. A separate build started during the final restored-30 window
for Flame Highlands, after the initial 30 and 60 windows had finished.

With 60 selected in the INI from startup, Gran Water Rig 2 at 2× averaged
59.6 FPS (16.68 ms median, 18.81 ms p95) and exited with zero escapes and
native-to-JIT calls. Frame captures from the two scales were 960×544 and
1920×1088. The field's GXM scene uses a 480×272 logical target with 4×
MSAA and a 960×544 colour surface with downscaling disabled. Vulkan
accounts for that sample layout and applies the selected resolution scale
to both the colour and depth surfaces.

The 60 FPS replay of `phase4-fildia-lead-in` reached the exterior movie
and exited with zero escapes and native-to-JIT calls. Four matched cuts
span about 39 seconds in both this replay and the Phase 4 30 FPS control.
In the same centre crop, the final fade to black measured about 0.46 s
at 60 and 0.41 s at 30. The exterior movie faded in over about 1.49 s in
both recordings. The black interval between the fades measured 1.88 s
at 60 and 2.80 s in the earlier control. The cause of that difference is
unverified. The 60 FPS capture sampled the rendered image at 8 Hz.

#### Matched captain cutscene replay

The same Windows 1.05 build replayed a fresh copy of the `6030050`
movie lead-in at each frame-rate setting, with the same 1× Vulkan
settings. Both runs reached the exterior movie. The bridge scene
rendered at about 30 FPS in both runs. The lead-in and exterior movies
rendered at about 30 FPS with 30 selected and 60 FPS with 60 selected.

| Visual timing | 30 FPS setting | 60 FPS setting |
| --- | ---: | ---: |
| Black screen after the lead-in movie | 15.88 s | 10.32 s |
| Fade in to the bridge | 0.72 s | 0.70 s |
| Final bridge fade to black | 0.41 s | 0.41 s |
| Black screen before the exterior movie | 2.78 s | 1.98 s |
| Fade in to the exterior movie | 1.50 s | 1.48 s |

The four matched interior shots lined up within 0.15 seconds after
aligning the first bridge shot. The matching exterior movie shot appeared
0.83 seconds earlier with 60 selected. The difference corresponds to the
shorter black-screen hold. The cause of the hold differences is unverified.

The timings use centre-crop luminance from 8–20 Hz screenshot samples.
Black was a mean luminance of 1 or lower on a 0–255 scale. Both runs
exited with zero NativeCPU escapes and native-to-JIT calls. Captures,
luminance samples, renderer frame times, and logs are in
`build/phase5/captain-30-vs-60-30/` and `build/phase5/captain-30-vs-60-60/`.

Correlating the screenshot timestamps with runtime logs bounds the first
hold. The lead-in's SceAvPlayer lifetime was 34.70 s at 30 FPS and
34.53 s at 60 FPS. From its unload to the first bridge render-target
creation, the game took 11.34 s at 30 and 5.77 s at 60. That 5.57 s
difference accounts for the measured 5.56 s difference in black-screen
time. For the second hold, the first black sample preceded exterior
SceAvPlayer initialization by about 2.04 s at 30 and 1.27 s at 60.
The remaining black samples extended about 0.7 s past initialization
at both rates. The guest code responsible for the delays and audio
timing remain unverified.

### Gameplay animation timing

At the Gran Water Rig 2 spawn, a copied `sweep-hub` save replayed the
same 100 ms Square and Cross inputs at 30, 60 and restored 30 FPS. The
60 FPS renderer window averaged 60.0 FPS during the action captures.
The capture sampled the rendered image at about 30 Hz. The sword
measurement follows two blade positions during the drawn-weapon swing.
The jump measurement starts at input and ends at the return toward the
ready stance after landing.

| Measurement | Initial 30 | 60 | Restored 30 |
| --- | ---: | ---: | ---: |
| Sword swing landmarks, 2 trials per mode | 0.46–0.47 s | 0.46–0.50 s | 0.46–0.47 s |
| Jump to recovery, 3 / 3 / 2 trials | 0.76–0.86 s | 0.77–0.78 s | 0.79–0.80 s |

The first sword input in each mode starts with the weapon sheathed, so
the table uses the next two. The last restored-30 jump had a capture
stall and was excluded. The timings support parity for these sampled
actions. NativeCPU logged zero escapes and
native-to-JIT calls. Captures are under `build/phase5/gameplay-speed/`.

### Movement, camera, and input windows

Separate 30 and 60 FPS launches reached the same Gran Water Rig 2 spawn
on copies of `sweep-hub`. A 1.50 s forward input moved the minimap outline
by 10.90 and 10.77 pixels after settling. A 250 ms right-stick input at
30% deflection moved a matched rock feature by 40 and 94 screen pixels
respectively. A second feature moved 30 and 70 pixels. The camera turn
was about 2.3× larger at 60 FPS in this test. The input timestamps were
recorded by the capture driver. With two repeats per block in one
30 → 60 → 30 session, matched features shifted 32–48 pixels in the
30 FPS blocks and 74–92 pixels at 60. These runs preceded the camera
timing fix below.

With the sword drawn and no enemy in reach, a second Square tap after
0.375 s chained at 60 FPS. At 30 FPS the first swing finished alone.
At 0.25 s neither run chained. Both chained at 0.50, 0.625, 0.75, 0.875
and 1.00 s. A Cross tap after 0.25 s cancelled into a jump at 30 FPS.
At 60 FPS the swing continued. Both runs jumped at 0.375 s and each
later tested delay. These are sampled delays, with about 42 ms between
captures. In the 30 → 60 → 30 repeat, the 0.375 s Square input chained
in 0/3, 1/3 and 0/2 readable attempts. The 0.25 s jump cancel worked in
2/3, 3/3 and 2/2 readable attempts. A nearby rock obscured the last
restored-30 attempt for each action. The repeat gives different outcomes
at the same rates, so the observations do not establish a fixed shift
in either window. The tests cover an empty swing with this sword and
leave hit-confirmed cancels and other weapons open. The runs exited without
NativeCPU escapes or native-to-JIT calls. See `build/phase5/clean-30/`
`build/phase5/clean-60/`, and `build/phase5/timing-boundaries/`.

### Camera timing after the fix

The 1.05 camera updates use elapsed vblanks for both angular acceleration
and displacement. They used to clamp the elapsed time to at least two
vblanks even when the frame limiter waited for one. The eboot override
lowers the camera minimum to one vblank at 60 FPS and uses the stock
minimum of two at 30. Selecting 60 FPS requires a verified eboot module
with this override. An older module stayed at 30 FPS and logged the
reason when launched with a 60 FPS request.

At the Gran Water Rig 2 spawn on a copy of `sweep-hub`, the driver
replayed right-stick pulses in a single 30 → 60 → 30 session. The
measured rates were 30.00, 59.94, and 30.00 FPS. The guest frame clock
read two, one, and two vblanks respectively. The turn angles below were
read from the field camera object after each pulse settled. Each row is
two 250 ms pulses at 30% deflection per rate.

| Right-stick input | Initial 30 | 60 | Restored 30 |
| --- | ---: | ---: | ---: |
| Horizontal + | 2.11–2.46° | 2.46° | 2.46° |
| Horizontal − | 2.95–3.44° | 3.44° | 3.44° |
| Vertical + | 1.16–1.35° | 1.35° | 1.35° |
| Vertical − | 1.62–1.89° | 1.89° | 1.89° |

The 60 FPS angles matched the restored 30 FPS angles in all eight
250 ms trials to 0.01°. The 400 ms pulses at 50% deflection differed by
at most 1.20° across rates. All pulses were within 0.6 ms of the requested
duration. The run exited with zero NativeCPU escapes and native-to-JIT
calls. Captures and guest reads are under `build/phase5/camera-fixed/`.

Before publishing Vita3K `f062d6f1`, both sibling executables were rebuilt
and run one at a time with copied saves. ss-delta reached the title,
Stage Select and a quest. Shinobido 2 loaded the hub and entered the
first mission. Field samples averaged 55.3 and 30.4 FPS respectively.
Both ran on NativeCPU with zero critical errors. ss-delta used the same
`libult` escape sites as the preceding fork build, and its generated
default INI was byte-identical. Logs are under
`build/sibling-check/fps-checkpoint/`.

### Sword and Partizan combo and jump-cancel timing

Re:NOVA `200a2df` replayed the Sword and Partizan from fresh copies of
`sweep-hub` in Gran Water Rig 2, on Hard with the player alone. Whiff
trials stayed near the spawn. Hit trials used the level-38 enemies in
the first encounter. Each attempt used an 80 ms normal attack tap
followed by an 80 ms attack or jump tap at the scheduled delay. The
driver recorded input times and sampled the rendered frames at 24 Hz.
Across the primary trial groups, measured rates were 29.96–30.00 and
59.32–59.99 FPS. The largest measured difference between the scheduled
and submitted follow-up delays was 2.51 ms.

For a confirmed hit, the opening attack showed a damage number or impact
flash before the follow-up input. A combo had a distinct second swing
and the timed chains also showed the blue confirmation flash. A jump
cancel had visible airtime during the opening attack's recovery. Trials
where the first attack missed, the player staggered, or the follow-up
was obscured were excluded from the confirmed-hit comparison.

| Weapon and opening attack | Matched observations at 30 and 60 FPS |
| --- | --- |
| Sword whiff | No second attack at 200 or 250 ms. Timed chain at 550 ms. Jump cancel failed at 200 ms and worked at 250 and 375 ms. The 375 ms combo is covered by the repeat below. |
| Sword hit | Timed chains at 560, 660, and 760 ms. A 760 ms jump input cancelled recovery after contact. |
| Partizan whiff | Timed chains at 375 and 550 ms. Jump cancel already worked at the earliest tested delay of 200 ms. |
| Partizan hit | Timed chains at 560 and 660 ms. A 560 ms jump input cancelled recovery after contact. |

In a same-spawn 60 → 30 → 60 replay of the Sword whiff, a 350 ms
follow-up produced no second swing in three tries at each tested rate.
At 375 ms, the three blocks produced 1/6, 0/6 and 3/6 second swings.
At 400 ms, the first two blocks produced 3/3 at 60 FPS and 0/3 at 30 FPS.
The early continuations used the ordinary follow-up swing.

An independent 30 → 60 → 30 session measured 30.00, 59.94 and 30.00 FPS
and reproduced the earlier Sword input window. The 400 ms follow-up
chained in 1/3, 3/3 and 1/3 attempts respectively. Across the two
switching sessions, that delay chained in **6/6 at 60 FPS and 2/9 at
30 FPS**. At 425 ms all three blocks of the independent session chained
in 3/3 tries. At 450 ms the timed blue flash was visible in 3/3 attempts
at 60 FPS. The five 30 FPS attempts used the ordinary follow-up swing.
At 550 ms both rates produced the timed chain in the primary trials.

The observed hit timings cover successful continuations after contact.
The earliest hit-confirmed cancel and the end of each window remain
unmeasured. All three sessions exited with zero NativeCPU escapes and
zero native-to-JIT calls. Captures and input timestamps are under
`build/phase5/combat-windows-30/`, `build/phase5/combat-windows-60/`, and
`build/phase5/combat-edge-repeat/`.

#### First Sword timing prototype

The first eboot override moved the grounded Sword opener's attack release
and Just Attack marker one guest vblank later at 60 FPS. The original 30 FPS
timing is the reference. The reruns used the same solo quest and 80 ms
attack taps as above, switching rates live from the Display menu.

In the longer rerun, 400 ms follow-ups chained in 4/8 attempts in the
initial 30 FPS block and 3/6 in the clean part of the 60 FPS block.
Repeated Sword swings moved the character into range of the first enemy
encounter, so those later trials were excluded and the replay was
repeated with fewer swings from a fresh copy of the save.

The shorter replay stayed clear of enemies. The three blocks measured
30.00, 59.82 and 29.93 FPS. The largest input delay error was 2.12 ms.

| Follow-up delay | Initial 30 FPS | 60 FPS | Restored 30 FPS |
| --- | ---: | ---: | ---: |
| 375 ms | 0/1 | 0/1 | 0/1 |
| 387.5 ms | 1/1 | 0/1 | 0/1 |
| 400 ms | 1/4 | 3/4 | 1/4 |
| 412.5 ms | 1/1 | 1/1 | 0/1 |
| 425 ms | 1/1 | 1/1 | 1/1 |
| 450 ms | 1/1 | 1/1 | 1/1 |
| 550 ms | 1/1 | 1/1 | 1/1 |

Across the clean trials in both reruns, 400 ms follow-ups chained in
6/16 attempts at 30 FPS and 6/10 at 60 FPS. That delay falls in the
transition region at both rates. These samples leave the exact acceptance
rate at the boundary unresolved. At 450 ms the shorter replay showed the
Just Attack flash in both 30 FPS blocks and an ordinary chain at 60 FPS.
At 550 ms all three blocks showed the flash. Both reruns closed with zero
NativeCPU escapes and native-to-JIT calls. Captures and input timestamps
are under `build/phase5/sword-edge-fixed/` and
`build/phase5/sword-edge-verify/`.

#### Guest-tick Sword replay

A diagnostic replay logged the first Sword action, guest Square reads,
and the Just Attack marker callback. In the first prototype, every
successful 400 ms follow-up started the second swing 28 guest vblanks
after the first at both rates. The marker callback ran 12 vblanks after
the first swing in typical 30 FPS trials and 13 at 60 FPS. Removing the
marker adjustment keeps the one-frame attack-lock correction and lets
the game schedule its original marker.

The revised `sword_combo_release` build ran a 30 → 60 → 30 replay on a
fresh copy of the same solo quest. The three blocks averaged 30.00,
59.80 and 29.54 FPS. The fixed-delay trials used 80 ms taps at several
phases of the guest controller poll. The largest error in the submitted
tap intervals was 0.61 ms.

| Follow-up | Initial 30 FPS | 60 FPS | Restored 30 FPS |
| --- | ---: | ---: | ---: |
| 400 ms between taps, second swing | 2/3 | 3/3 | 2/3 |
| 450 ms between taps, Just Attack | 2/3 | 3/3 | 1/3 |
| About 425 ms from the first swing, Just Attack | 0/1 | 0/1 | 1/1 |
| About 443 ms from the first swing, Just Attack | 1/1 | 1/1 | 1/1 |
| 550 ms between taps, Just Attack | 1/1 | 1/1 | 1/1 |

Every successful 400 ms trial started the second swing 28 guest vblanks
after the first. The Just Attack marker callback ran at +12 in every
block. All 450 ms trials chained. Their actual interval from the first
swing to the follow-up submission varied with the input poll phase.
The restored 30 FPS control at 425 ms showed Just Attack in a trial
with a 271 ms rendering hitch before the opener. The 443 ms control
showed Just Attack in all three blocks. The replay closed with zero
NativeCPU escapes and native-to-JIT calls.

The capture is in `build/phase5/sword-edge-release-retry/` and the
guest events in `build/phase5/sword-tick-trace-build/release-retry.txt`.
The production eboot was regenerated and rebuilt without the probes.

### Enemy attack timing

Separate 30 and 60 FPS launches loaded copies of `sweep-hub` and entered
Steel Wastelands 1 through the Quest Gate. In the first G-Krahda encounter,
two comparable leaps went from visible takeoff to damage in about
0.31–0.38 s at 30 FPS and 0.31 s at 60 FPS. The capture sampled at 16 Hz.
The party-free approach and two idle recording windows produced 11 HP
decreases at 30 and 10 at 60 over about 38 seconds of recorded gameplay.
The timing of individual hits varied as the enemies moved. Both runs
exited with zero NativeCPU escapes and native-to-JIT calls. Captures are
under `build/phase5/battle-30/` and `build/phase5/battle-60/`.

### Comparison with the other port's timing reports

The field input probes read the guest's vblank counter at `0x8249d100`
over about 57 seconds per mode. It advanced at 59.98 Hz in the initial
30 FPS block, 59.97 Hz in the 60 FPS block, and 59.31 Hz in the restored
30 FPS block. The 60 FPS block included a 1.09-second rendering hitch
during capture, while the guest clock kept its expected average rate.
The sustained Windows polling penalty described by the other port would
prevent the steady 16.7 ms frame times measured in the earlier 60 FPS
field samples. The guest callback still increments once per invocation,
so this check covers the tested runs. The Phase 5 bridge replay above
also checks the reported fast captain-scene fade.
[Other port's timing notes](https://github.com/aggc01/phantasy-star-nova-recomp/blob/psnova/docs/psnova/frame-rate.md)

The other port's long-session report places its slowdown after about
2 h 25 min in the save list and a load of a Force Lv6 save into the
Steel Giants mission.
It also records a separate slowdown in open planet fields. Its fresh
ten-minute field probe ran above 20 FPS. The original run used 4× on an
RTX 5060 Ti and the cause remains unresolved in the report.
[Long-session investigation](https://github.com/aggc01/phantasy-star-nova-recomp/blob/psnova/docs/psnova/fps-investigation-2026-11-22.md)

#### Aged save-list replay

Re:NOVA ran the 60 FPS prototype in one process for 2 h 25 min in the
save list, then loaded a copy of `sweep-hub` and entered Steel Wastelands 1
at 1× on Radeon 760M. The save dialog averaged 29.58 FPS. After loading,
the field spawn averaged 59.75 FPS over two minutes, and the first
G-Krahda encounter averaged 59.90 FPS over five minutes. The respective
95th-percentile frame times were 18.68 and 18.76 ms. The slowest 10-second
field window averaged 57.47 FPS and every sampled field frame was under
100 ms. The field capture showed incoming damage from the encounter.
The game shut down with zero NativeCPU escapes and native-to-JIT calls.
This replay used a different save, render scale and GPU from the original
report. Its logs are under `build/phase5/aged-field-60/`.

### Circle and Cross confirm

On Windows with update 1.05 and a copy of `sweep-hub`, Circle and Cross
each opened Nova's title options and the opposite button backed out.
Each layout opened the Vita Load dialog, cancelled it, reopened it,
selected the save slot, confirmed the load, and reached the hub.
Both sessions exited with zero NativeCPU escapes and native-to-JIT calls.

The first launch used the Circle default. Settings → Game → Confirm
button saved `confirm_button = cross` and displayed the restart
notice. The second launch read the persisted choice and used Cross
in both menus. A separate startup with the preceding eboot module and
Cross still selected logged the fallback to Circle.

The reruns and screenshots are under `build/phase5/confirm-circle-final/`,
`build/phase5/confirm-cross-final/`, and
`build/phase5/confirm-old-module-final/`.

The rebuilt sibling frontends passed their NativeCPU smoke checks.
ss-delta reached Stage Select and entered a quest. Shinobido 2 reached
the hub and entered its first mission. ss-delta kept its existing
`libult` escape sites and its default INI was byte-identical. The logs
and captures are under `build/sibling-check/confirm-startup/`.

### PS TV controller and keyboard

The Windows 1.05 build loaded a copy of `sweep-hub` and entered Gran
Water Rig 2 at 30 FPS with `[controls] pstv_mode = true`. The test used
the frontend's SDL virtual gamepad and held Windows keyboard events.
A diagnostic build recorded the guest's controller reads.

| Input | Verified response |
| --- | --- |
| L2 or U | Nova read `0x0100` in `sceCtrlReadBufferPositive2`. The cursor advanced in the item palette. |
| R2 or O | Nova read `0x0200` in `sceCtrlReadBufferPositive2`. R2 highlighted the selected item. O consumed one healing item when the player was wounded. |
| L3 | Nova read `0x0002`. Repeated presses cycled the area map between expanded, hidden, and minimap views. |
| R3 | Nova read `0x0004`. Two presses turned the over-the-shoulder aim and orange reticle on and off. |
| WASD and IJKL | All eight keys drove the expected left- or right-stick axis. Movement and camera motion were visible. |
| Q/E, Z/X/C/V, arrows, Return | The expected shoulder, face, directional, and Start bits reached both pad reads. The field captures showed the attack, jump, and weapon palette. |

The basic `sceCtrlPeekBufferPositive` read returned the standard
shoulder and face inputs. Nova received L2, R2, L3, and R3 through
`sceCtrlReadBufferPositive2`. Front touch on the minimap also changed
the map. The base keyboard layout offers L2/R2 on U/O.

The Steel Wastelands 1 follow-up recorded the R2 press during a hit
and the O press after recovery. The O capture shows the healing
animation and the item count dropping from 10 to 9. A completed use
initiated by the virtual controller's R2 remains unverified. Both
runs exited with zero NativeCPU escapes and native-to-JIT calls.
Captures and logs are under `build/phase5/pstv-controls-30/` and
`build/phase5/pstv-steel-heal-final/`.

The keyboard follow-up used the Windows 1.05 build in Steel Wastelands 1
with PS TV controls enabled. F and the configured alternate G both
produced the L3 bit and cycled the map. H toggled free aim with no `r3`
entry in the existing INI. The Controls page rebound R3 to B and wrote
`r3 = B` to `[keyboard]`. B drove the new binding immediately. Windows
Right Shift produced and released Select (`0x0001`) in both pad reads.
Left Shift left Select clear.

In a separate Steel Wastelands 1 run, a physical Xbox Series X
controller's RT reached `sceCtrlReadBufferPositive2` as R2 (`0x0200`).
The healing item count dropped from 10 to 9 and HP rose from 1,640 to
1,688. The player confirmed the heal. Keyboard and physical-controller
captures are under `build/phase5/physical-controller-and-ini/` and
`build/phase5/physical-controller-heal-final/`.

### Mouse camera

The shared frontend turns captured mouse motion into Nova's right-stick
input. At default in-game camera sensitivity, the field camera ignores
the first quarter of stick travel and caps rotation at 200°/s horizontally
and 110°/s vertically. Nova's free aim uses its own lower turning speed.

On Windows, the 1.05 build entered Gran Water Rig 2 Hard from a copy of
`sweep-hub` with PS TV controls enabled. The test sent relative mouse
counts into the shared frontend and used an SDL virtual controller to
toggle R3. Each 30 → 60 → 30 FPS block included normal camera and free
aim. The orange reticle identified free aim in the captures. The test
found the active camera object afresh for each view and measured its
yaw and pitch in the game.

The table uses the median of four sweeps per direction at each rate.
Right sweeps sent 240 counts and down sweeps sent 160 counts, both in
20 packets over roughly 380 ms.

| Camera | Sweep | Initial 30 FPS | 60 FPS | Restored 30 FPS |
| --- | --- | ---: | ---: | ---: |
| Normal | Right | 10.82° | 11.45° | 10.92° |
| Normal | Down | 6.90° | 7.66° | 7.51° |
| R3 free aim | Right | 4.00° | 4.11° | 4.11° |
| R3 free aim | Down | 2.66° | 2.75° | 2.59° |

Left, up, and diagonal inputs moved the expected axes in all three
blocks, and idle checks showed no drift. Across the four cardinal
directions, the largest change in a median sweep from either 30 FPS
block to 60 FPS was 0.77° in normal view and 0.23° in free aim.
Isolated 20-count nudges varied more in proportion to their size.
The runtime exited with zero NativeCPU escapes and native-to-JIT calls.
The generated INI enabled the mouse camera by default. Captures and logs
are under `build/phase5/mouse-aim-verified/`. The owner also reported that
the mouse camera worked well in a hands-on Windows test.

### INI settings round-trip

The Windows production executable generated `re-nova.ini` with
`--write-ini`. The checked defaults included 1× scale, 30 FPS,
double-buffer memory mapping, Circle confirm, PS TV controls off, F and
H for L3 and R3, Right Shift for Select, and the mouse camera on.

The same executable booted from a shorter existing INI with relative
`vita_fs`, Cross confirm, PS TV mode, a second L3 key, and custom mouse
sensitivity. The Controls page wrote `r3 = B`, and Display switched
from 30 to 60 and back to 30 FPS. Both selections appeared in the game
log and persisted to the INI. The three live changes preserved the
other settings and the existing comment. The test install's original
INI was restored after closing the game. The generated file and the
round-trip captures are under `build/phase5/keyboard-check-bin/` and
`build/phase5/ini-roundtrip-final/`.

### Front and rear touch (2026-11-30)

The bundled Vita manual's Basic Controls section lists four front
actions. In Gran Energy Rush at 30 FPS with PS TV mode off, front
touch at (100, 510) opened and closed the main menu. Touch at
(478, 405) toggled the orange free-aim reticle and shoulder view on
and off. Touch at (929, 190) used the healing item in the sub-palette.
Its count dropped from 10 to 9, and HP rose from 1,665 to 1,687 under
attack. These positions use the 960×544 game view. The earlier
minimap test covers the fourth action.

With mouse capture released, right clicks over the menu, aim, item
and minimap regions produced no corresponding action. A left click
on the same item slot used another heal, taking the count from 9 to 8.
The manual lists no rear-panel gameplay action. The game's shared
touch routine can select either Vita port at `0x81a2508e`, so the
negative test is limited to the documented field controls.
Keep PS TV mode off by default. It remains available for the
verified button mappings. Captures are under `build/phase5-signoff/`.

### English patch notice (2026-11-30)

Settings → Game → Mods (rePatch) displays the build and source of the
archive selected at launch. Re:NOVA checks the file size after the
frontend applies rePatch so the notice uses its actual read override.
On the rebuilt Windows executable the menu and log both identified
Arks-Layer 1.0 (v1.0.1 download) from rePatch. Turning mods off left the
current launch's notice in place until restart. The next launch
reported Japanese from the installed game in both the menu and log.
See `patch-repatch-menu.png`, `patch-toggle-pending.png` and
`patch-disabled-menu.png` under `build/phase5-signoff/`.

### Installed add-ons (2026-11-30)

The Windows NativeCPU build loaded a copy of
`build/saves/phase4-final-after-quest` at 30 FPS with all 25 owner-dumped
add-ons installed. The runtime opened all 18 quest and all seven item
archives. At Storage → Receive DLC, the save claimed the Edge, Reimi,
Lenneth, Vashyron, Zephyr, Reanbell and Riela sets. Each showed as
received after its grant, and occupied Item Pack slots rose from 12
to 24. Nova saved the inventory to the copied slot after returning
from Gran Energy Rush. The saved inventory also counted 24 items.

Gran Energy Rush (`DQST000000000001`) started solo on Normal. The
Steel Wastelands 4 field spawned level-25 enemies and ran the
timed objective. The same session returned to base and shut down
with zero NativeCPU escapes or native-to-JIT calls.

The local finale fixture had story progress `9040060` and lacked
`SF_GameEnd`. A separate copy advanced to `9090090` with the game-clear
flag and exposed more extra quests. A further copy added the challenge
quest IDs and relevant story flags, Hunter level 150, and the Super
Hard and Extra Hard flags. It still exposed the same six entries on
the Additional Quests tab, which the English patch labels Steel
Wastelands 4. The Japanese archive showed the same six entries on the
same fixture. The visible Steel Wasteland Time Attack comes from update
quest `201910`. The four installed DLC challenge quests and the paid
side-story episodes were unavailable in the tested fixtures.

Sega lists the free Makia prologue as the prerequisite for either
paid episode 1. A naturally progressed save with a paid episode and
a DLC challenge visible is needed for the remaining entry checks.
[Sega's add-on quest list](https://psnova.sega.jp/dlc/quest/)

Evidence is under `build/phase5-signoff/`.

## Ad hoc multiplayer (Phase 6, 2026-11-30)

The late-story `sweep-hub` fixture only offered the Bridge at the ship
entrance. A copy seeded at step `1010081` played Fildia's first Bridge
briefing, the following Lutina scene and the tutorials. The in-game
Multiplayer Room tutorial appeared, and the save at step `1020040`
offered Multiplayer Room at the ship entrance and the Bridge doorway.
The test checkpoint is under `build/phase6/room-unlocked/`.

Two Windows NativeCPU copies at 30 FPS used Vita users `00` and `01`
and addresses `127.0.0.1` and `127.0.0.2`. Both Network Check dialogs
started the NetCtl discovery loop, both received 80-byte advertisements
from the other copy, and both bound host UDP 3663. On refresh, Peer2's
list showed Nova. Traces show the 24-byte request and 76-byte response
on the game socket, then packets in both directions after joining.
Both games reached the same room with Nova and Peer2 in the party HUD.
The local logs, port listings and captures are under
`build/phase6/loopback/captures/`.

After the two-player check, four Windows copies used addresses
`127.0.0.1` through `127.0.0.4` with all four game sockets bound to UDP
3663. The three guests discovered and joined Nova's party. Each copy
showed the other three characters in its party HUD. A sample of all
four logs in the room showed sends and receives between every pair.

The first four-player Searching for Comrades attempt ended at the
Quest Gate. The host reported that other players were waiting at the
final retry. The saved guest screens show the state before that retry.
Earlier two-player attempts at Searching for Comrades and Seeking Gran
Crystal also ended at the gate. Their saved guest screens predate the
host's Start Quest input. UDP 3663 traffic continued in these sessions.
These captures establish that the party remained connected. The retest
below captures the guest's state after Start Quest.

Large Spire Reaching The Heavens on Hard launched with two players from
a copied save at step `9090090`. Both players entered the Quest Gate
before the host pressed Start Quest. The guest then received the quest
details and selected Depart. Both loaded Large Spire 1, Area 1. Moving
each player independently was visible in the other player's window.
Both logs reported zero NativeCPU escapes and zero native-to-JIT calls.
See `coop/late-start.jpg`, `coop/late-play.jpg`,
`coop/late-host-motion.jpg` and `coop/late-two-p1.log` /
`coop/late-two-p2.log` under the captures folder.

A retest on the same NativeCPU build launched both earlier quests on
Normal with two players. Searching for Comrades used the original
`room-unlocked` checkpoint with a distinct name on the guest's copy.
The host confirmed the difficulty and waited for the Party Members /
Start Quest menu to settle with the guest already at the Quest Gate.
The guest received Depart and both players loaded the quest. The guest
also saw the host move in the field. For Seeking Gran Crystal, the only
other change to the checkpoint was the story step `2040010`. The guest
entered the gate after the host pressed Start Quest, received Depart,
and both players loaded into the field. See `coop/stall-early-area.jpg`,
`coop/stall-early-approach.jpg` and `coop/stall-crystal-area.jpg`.
The edited `2040010` fixture from the earlier experiment also launched
Seeking Gran Crystal with the host pressing Start Quest about half a
second after confirming the difficulty. See `coop/stall-seeded-area.jpg`.

The original Searching for Comrades checkpoint also launched on Normal
with four players after the host spent about 8½ minutes at the Quest
Gate. All three guests received Depart after Start Quest. The host
continued to display “Other players are not ready yet” while the first
two guests had already confirmed and the fourth player was still
waiting for input. After the last Depart, all four entered Steel
Wastelands 1 and the other peers saw player 4 walk away from spawn.
See `coop/stall-four-aging-start.jpg`, `coop/stall-four-last-ready.jpg`,
`coop/stall-four-comrades-area.jpg`, and `coop/stall-four-comrades-motion.jpg`.
The earlier stall had no confirmed reproduction in these retests,
which used the same executable as the archived attempts.

Large Spire Reaching The Heavens launched on Hard with all four loopback peers using
copies of the late-story checkpoint. Each guest received the quest
details and confirmed Depart. All four reached Area 1, and all three
other windows showed player 4 walking away from the spawn point. Party
HUD entries had distinct names. In the host's field view, all three
remote avatars carried the same overhead name, `Peer4`. Retest that
label with independently created characters before attributing it to the
port. See `coop/four-depart.jpg`, `coop/four-late-instance.jpg`, and
`coop/four-late-motion.jpg` under the captures folder. The field trace
shows traffic in both directions for every pair on UDP 3663
(`coop/late-four-field-packets.txt`). All four logs reported zero
NativeCPU escapes and zero native-to-JIT calls.

For the first two-PC test, use the same 1.05 NativeCPU build at 30 FPS
and a copy of the `1020040` checkpoint on each PC. The local fixture is
under `build/phase6/room-unlocked/`. Use one player 1 process per
machine with `[multiplayer] network = lan` and `adapter = auto` on the
same LAN. Set `[debug] net_trace = true` on both copies to record discovery
and game traffic. Refresh the guest's list, join Nova and repeat
Searching for Comrades on Normal with both players at the Quest Gate.
Check for the guest's Depart prompt after Start Quest, entry into Steel
Wastelands 1 on each PC and visible player movement in both directions.
Keep both `vita3k.log` files.

## Windows and Android LAN (2026-12-13)

The Windows host and Thor Android arm64 guest ran PCSG00351 1.05 on
NativeCPU at 30 FPS with separate copies of the room-unlocked save.
The guest's character was renamed Thor. USB carried setup and test
input. The games used LAN discovery without configured peers.

The first host picked a virtual interface because its commented-out
adapter setting resolved to index zero. With `adapter = auto` active by
default (Vita3K `e31d3e24`), the host selected Wi-Fi and appeared in the
guest's list. The guest ran the first debug APK, before the default
changed. Both players entered the Quest Gate, the host started Searching
for Comrades on Normal and the guest confirmed Depart.

Both entered Steel Wastelands. Player movement replicated both ways,
combat chains appeared on both screens and the guest waited at the last
area until the host arrived. Both cleared the quest, advanced to The
Demon Above Us and received rank B (175/300), 75 Gran Energy, 540 EXP,
two Dendritic Materials and five Gran Pieces. Both saved and returned to
Delta Valiant Exploration Base with the party intact. Neither log
reported a native escape or a native-to-JIT call.

The Thor used Turnip T23 and a staged filesystem with the optional
English patch. The on-device build generated nine modules in 25.4 minutes
including compilation and installation. This run did not exercise the
initial file picker or the translation download.

An in-place upgrade of the debug package from version code 1 to 2
added the same adapter default as the Windows host and a 25-minute
setup estimate. SHA-256 hashes matched for all nine compiled modules,
the build record and four save files. Normal launcher startup skipped
recompilation and Continue loaded Thor at the base with the post-quest
Bridge summons. The full LAN run preceded the Android upgrade.

## Windows installer and opening campaign

Tested December 13–14, 2026.

The Windows ZIP was built from the Re:NOVA frontend at Vita3K
`f6d5c4e2` and the kit at `028b62d`. Its setup includes the compiler
and embedded Python. The ZIP passed the payload checks and a CRC read
of every entry. The setup window opened with Japanese selected. Its
download control passed the UI check. The actual installs used the
bundled interpreter and setup CLI.

* An isolated first build used the encrypted PCSG00351 ZIP with its
  licence and update, local firmware PUPs and the local English patch.
  The importer recognized 1.05 after decryption and generated all nine
  native modules (39,704 functions in eboot, no fallback functions).
  Setup took about 27 minutes on this PC. A base-only 1.00 dump and an
  update-only folder both failed before firmware download.
* Unpacking the new ZIP over that earlier trial, running the updater
  and repeating the original import each kept the nine DLLs, INI and
  four copied save files byte-identical. The native manifests matched.
  Local patch and movie selection worked. Japanese mode disabled
  rePatch and loaded the copied character at the base with Japanese UI.
* The packaged downloader found the v1.1.0 patch and cutscenes on
  Arks-Layer's page. The log identified the new patch at launch. A
  fresh Hunter completed character creation, saved, played the subtitled
  opening, cleared all four training lessons and finished the first
  field quest at rank B (174/300), reaching level 3. Some scenes were
  skipped. The game used NativeCPU and reported zero escapes and zero
  native-to-JIT calls over 34,125,626,297 native instructions.
* Installing 25 plain add-ons after the first quest preserved the same
  14 files. After restart the game opened all 25 archives and loaded
  the new character at the base. The first Bridge briefing and tutorials
  unlocked the Multiplayer Room through normal play. The saved unlock
  reloaded on the next launch.
* The first solo attempt at Searching for Comrades ended in an
  incapacitation and return to base. Adding Lutina through Party Members
  and retrying cleared the quest on Normal at rank A (229/300, 792 EXP).
  The character reached level 5 and saved at The Demon Above Us.
  After a restart with all 25 add-ons, the Bridge briefing directed
  the character to Sharon at the lab. She unlocked Seeking of Gran
  Crystals. A further restart confirmed it was selectable under the
  shorter English name Seeking Gran Crystal in Steel Wastelands 1.
  The quest and briefing sessions logged 18,634,248,526 and
  7,069,603,887 native instructions respectively, both with zero
  escapes and zero native-to-JIT calls.

The English patch still shows Japanese text under the English headings
of the 1.02, 1.03 and 1.05 update notices. This matches the earlier
translation finding in the Vita3K comparison. The Windows session had
no audio output device. Audio sync and dropout checks remain open.
The short 60 FPS attempt was stopped and 30 FPS with VSync restored.
It does not count toward the two-hour active field test.

## Public alpha sweep under Windows RDP

December 14, 2026. Rebuilt the Windows frontend at Vita3K `6ac76a0b2`
with the RDP change from `fba2b0e09`. Used the installed 1.05 modules
and Arks-Layer v1.1.0 in a separate test folder at 1× Vulkan. The
runtime logged Immediate presentation with VSync on in an RDP session
and applied the 60 FPS patch. The release default remains 30 FPS.

* Copied the Phase 6 edited level 60 Hunter at step `9090090`. This
  fixture extends the room unlock save with quest IDs 10020 and 20010
  at rank 4, 20510 and 20520 at rank 0. Its intended flag edits used
  the old offset (see the [save correction](01-research.md#save-format-savedata0bin)).
  It does not test the original unlock sequence.
* Quest Gate → Quests → eight right tab changes → Nova Interior →
  Fulfilling the Mission. Entered solo, moved, attacked and triggered
  the four-enemy encounter. Incapacitation before the Gigantes returned
  the Hunter to base after confirmation. Boss and clear remain open.
* Across three input sequences, 22 irregular window-title samples
  ranged from 56 to 60 FPS (arithmetic mean 59.27). This clears the old
  32 FPS ceiling in active gameplay. It measures the game locally,
  not frames delivered to the remote client. The session logged
  3,997,340,259 native instructions, zero escapes and zero native-to-JIT
  calls. Audio was muted. Long-run stability and audio remain open.
* A manual save retained the story step, Hunter level and EXP, the
  inventory record bytes and all 15 original quest IDs and ranks.
  The game added eight quest records.
* After restarting, the level 60 Hunter loaded at the base with
  1,688 HP. Quest Gate → Quests → three right tab changes → Gran Water
  Rig 2 → Legs Creeping the Water Rig. Entered solo, moved and attacked.
  The 19 movement and attack samples ranged from 56 to 60 FPS (mean
  59.47). Loading is excluded from both samples. This run logged
  2,341,527,583 native instructions, zero escapes and zero native-to-JIT
  calls. The original level 5 campaign slot still matched its backup.

## Signed Android install and upgrade

On December 15, 2026, Thor had the debug app but no release install.
Both local arm64 APKs passed signature verification with the same signer
and were non-debuggable. The release package is
`io.github.vitarecomps.renova`. The debug installation stayed separate.

* Installed version code 1, selected the Japanese game and update 1.05
  through the system picker, downloaded firmware in setup and used the
  system Vulkan driver. Two ZIP64 variants failed with an invalid header.
  A classic ZIP with the same game and update worked. This isolates a
  workaround without establishing the underlying cause.
* The on-device build took 25.3 minutes (377.9 seconds generating code,
  1,138.4 compiling and 0.1 installing). The title showed 1.05 with no
  rePatch folder. Copied a natural level 5 Hunter into the empty save
  directory over USB. Continue reached the base with Japanese menus.
* Installed code 2 (`0.1.0-alpha.1`) over code 1. All four save hashes,
  the INI and build record hashes stayed unchanged. The nine native
  modules retained their inode numbers, sizes and modification times.
  Android denied direct reads of the module contents.
* Invoked the launcher's add-on action and selected a local English ZIP
  in the picker. The runtime identified the first set as August 2024.
  Repeated with Arks-Layer v1.1.0 and cold-started the app. Both loaded
  the same Hunter at the base with English menus, 307 HP and 337 Gran
  Energy. No rebuild was needed. Runtime `6ac76a0b2` logged NativeCPU
  and two rePatch files. The six hashes and nine module metadata records
  still matched on exit. The LAN tests used a debug APK.

## Android English downloads

On an AYN Thor, a separate QA installation started with neither translation
archive. Android registered both launcher shortcuts. In **English
translation**, each option downloaded and installed its archive from
Arks-Layer. The installed English patch v1.1.0 and movie archive matched
the reference hashes in [hashes.md](hashes.md).

**Play** reused the nine existing native modules. The runtime opened both
archives from rePatch, played the opening movie and reached the English
patch title screen for game update 1.05. The New Game story movie displayed
English subtitles.

## Windows candidate and sibling regressions

December 15, 2026. Rebuilt the Windows games-only frontends from
Vita3K `6ac76a0b2` and packaged Re:NOVA with kit `028b62d`. The Windows
ZIP passed the package check. Both the ZIP and signed APK passed CRC
checks and reported the pinned runtime in the launch log.

* **Windows upgrade.** Extracted the candidate over a disposable copy
  of the earlier install, including its installed build record. Continue
  loaded the Hunter at the base with 307 HP and Arks-Layer v1.1.0.
  No recompilation. All four save files, the INI and nine module DLLs
  retained their SHA-256 hashes through shutdown.
* **Missing build record.** The first copy omitted `re-nova/build.json`.
  Setup regenerated all nine modules from the installation and returned
  to the game. Continue reached the base. Only the nine DLL hashes
  changed among the same 14 files. Both runs reported NativeCPU, zero
  escapes and zero native-to-JIT calls.
* **Kit.** Regenerated ten SS Delta and seven utakata modules with the
  projects' load bases and overrides. All 17 code hashes matched the
  existing generated reports. The Dynarmic comparisons for the seven
  non-firmware game modules reported zero failing instruction or function
  tests (25,534 instruction tests and 943 function tests). The runner
  skipped 10,223 of 60,352 function iterations. Treat those as untested.
* **SS Delta US.** Reached the 1.30 title menu, then used Stage Select
  on the copied configuration to enter First Quest. The default INI
  matched the reference byte for byte. The field run logged 9,474
  escapes at the same two addresses as the prior release run, with zero
  JIT instructions.
* **Utakata US.** The EU fixture lacked its executable. On the US
  installation, loaded the day-one hub and entered the first mission
  through the board. Zero escapes. Both sibling field runs used isolated
  file systems and copied saves, with NativeCPU, no critical errors and
  no native-to-JIT calls.

## Feature parity checks (1.05, 30 FPS)

### Prompts and languages

Twenty Windows launches covered Japanese and English v1.1.0, Circle and
Cross confirm, and PlayStation, Xbox, Nintendo, Keyboard and Auto labels.
Each run loaded the same post-quest save, opened the base menu, dismissed
the Extra Hard tutorial, entered the Quest Gate and reached the field.
The title, menu, tutorial, gate and field captures were reviewed for each
combination. All runs logged zero native-to-JIT calls and zero escapes.

| Confirm setting | Gate cancel, PlayStation | Xbox | Nintendo | Keyboard |
|---|---|---|---|---|
| Circle | Cross | A | B | X |
| Cross | Circle | B | A | C |

Auto used keyboard labels in the sweep and switched to controller prompts
with virtual gamepad input in a separate run. The Ring Field tutorial
also changed prompts live. Illustrations outside the matched atlases can
still contain baked-in symbols. On an Android test install, the launcher
and App info showed the Nova icon. Handheld mode with English v1.0.1
loaded a copied save and redrew 24 common and 12 field symbols at 1×.
The handheld test preceded the final Windows protection change.

The settings overlay displayed Japanese, Simplified Chinese, Russian
and Brazilian Portuguese. The desktop setup language switch covered
eleven languages. The cheat settings have localized titles and help.

### Local settings and saves

* In Steel Wastelands, the Hunter stayed at 307 HP under repeated attacks
  with player protection. Disabling it let damage accumulate immediately.
  Hit reactions remain. The separate HP refill restored player health
  after damage, though the HUD could still show the last hit.
* Three G-Krahda changed from 211 HP to one and back to 211 on toggling
  one-hit kills. A separate encounter awarded loot. Training Agrios went
  from 106,425 HP to one, and Halo Training completed with an S rank.
  Other boss types, scripted phases and separate parts are unverified.
* An action in training took GP from 100 to 74, stayed at 100 with refill
  enabled and cost 26 again when disabled. Six existing healing stacks
  reached ten. After Monomate use the inventory held ten even when the
  palette still showed nine.
* Gran Energy changed from 337 to 100,000,000 at base on a Hunter copy.
  A second character saved after training and reloaded with cheats off.
  The new balance persisted, GP spending resumed and Agrios had 106,425 HP.
  A ZIP of that save round-tripped all four files through the Windows CLI,
  and the automatic backup matched the prior Hunter save byte for byte.
* A LAN launch with all six options requested logged the guard. HP fell,
  the enemies kept 211 HP and the original seven Monomates and 337 Gran
  Energy remained. No other player connected during this negative test.

### Shared runtime regressions

Rebuilt both Windows sibling frontends after the live flag refresh.
SS Delta US reached the 1.30 title menu and, via Stage Select, First Quest.
The default INI matched the previous binary byte for byte. The field run
logged 8,478 escapes at the two known addresses and zero JIT instructions.
Shinobido 2 US loaded the day-one hub and first mission, with zero escapes.
Earlier starts stalled before rendering. An SDL dummy audio run and a
subsequent final run with the normal backend reached gameplay. Neither
sibling made native-to-JIT calls. No shared recompiler kit changes.

### Windows trophy viewer

On a copied PCSG00351 profile, the Windows Vulkan build opened Settings
with F1. Two left shoulder presses reached Trophies. The viewer showed
0 of 47 unlocked, grade counts, artwork, Japanese trophy text and concealed
entries. Right switched to an empty unlocked list. The window capture
showed only part of the overlay. Earned timestamps and Android remain
untested.

## Linux on Steam Deck

The local Linux-only archive from the Steam Runtime sniper SDK passed
the seven release CTests, the bundled compiler smoke test and the 100
project tests with the extracted executable. The Deck verified its SHA-256.
The packaged setup window displayed the translation options with Japanese
selected. A fresh command-line install with a combined NoNpDrm ZIP, update
1.05, offline firmware and six compiler jobs took 32 min 39 s. It built all
nine native libraries. The installed folder occupied about 5 GiB.

In Desktop Mode, the windowed Vulkan build ran on RADV VANGOGH with
NativeCPU, Japanese, muted audio and the default 30 FPS cap. A copied,
edited save loaded through Continue, played an ending movie and reached
the postgame base. Injected movement and camera input worked. A 900-frame
sample there averaged 29.90 FPS (95th percentile 33.41 ms, worst 102.77 ms).
Shutdown logged zero native-to-JIT calls and zero escapes.

With the original rePatch files moved aside, reopening setup with
`./re-nova.x86_64 --install` and selecting **Download patch + movies**
then **Build** fetched Arks-Layer v1.1.0 and the movie archive without
selecting the dump again. Only `repatch` changed in the INI. All nine
native libraries and the build manifest retained their SHA-256 hashes.
The next launch read both replacement archives and displayed the English
title and translated bonus dialog.

These runs did not test physical controls, Gaming Mode, audio, combat
performance or an in-place Linux upgrade.

## macOS on Apple Silicon

On a MacBook Air M5 with macOS 27.0.1, the extracted Apple Silicon ZIP
passed strict signature verification, the compiler smoke test and 100
project tests. All seven release CTests and 39 kit tests passed. The app
included MoltenVK and ten icon representations. macOS reported the Re:NOVA
icon for the running app.

The original 45-second JIT capture crashed during movie playback after
writing every required module. Nova now opts into a normal SDL quit after
all requested files have stayed stable for one second on macOS. A fresh
install exited capture normally after 8.8 seconds and built all nine
native libraries. Command-line setup with a combined ZIP, offline firmware,
English patch and movie download and seven jobs took 7 min 51 s.

Launching the app via macOS used NativeCPU and Arks-Layer v1.1.0. The
opening ran and a copied level 5 Hunter save loaded. A windowed, muted
movement and camera test at the base averaged 29.89 FPS over 900 frames
(95th percentile 33.34 ms, worst 134.21 ms). Shutdown logged zero
native-to-JIT calls and zero escapes. No unhandled access was logged in
the revised capture or gameplay run. Audio, combat, physical controllers,
upgrades and older macOS versions remain untested.

## RecompLauncher desktop check (2026-12-22)

RecompLauncher 0.95.0-beta.2 imported local, untracked Windows x64 and
Linux x86-64 builds through **Bring Your Recomps**. The test used the
v0.2.0 desktop archives with the new manifest and installer extension
from `6c8f938` staged in each extracted package.

On Windows and Steam Deck Desktop Mode, Easy Setup compiled a clean
1.05 dump and installed the separately selected Arks-Layer v1.0.1 ZIP.
The installed patch CPK matched the archive member by SHA-256 on both
systems. **Play** opened the native game and showed the English bonus
dialog at roughly 30 FPS. Both games closed cleanly. A second Windows
launch skipped setup. Catalog downloads, upgrades, a separate movie
CPK and Steam Gaming Mode remain untested.
