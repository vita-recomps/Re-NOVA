# 01 — Research

Binary facts, with how each was established. Community reports and
anything not checked against the binary or Vita3K are marked
**hypothesis**. Background gathered before Phase 0 (the English patch, the
translation repository, saves, community knowledge) is in `03-plan.md`,
"What we know before starting".

## The dump

PCSG00351 (ファンタシースター ノヴァ), NoNpDrm. Three layers:

* `app/PCSG00351/`: 1.00 (`APP_VER` 01.00). `NOVA_FileList_Vita.cpk`
  (2.83 GB, the game's data), `NOVA_FileList_Vita_movie.cpk` (395 MB,
  movies), the eboot and five bundled modules in `sce_module/`: `libc`,
  `libfios2`, `libult` (as in ss-delta), plus `libsmart` and `libface`
  (neither sibling has them).
* `patch/PCSG00351/`: update 1.05 (`APP_VER` 01.05), the same files
  rebuilt, and `NOVA_FileList_Vita_patch.cpk` (155 MB).
* `rePatch/PCSG00351/`: the English patch of 2024 and the English
  cutscene CPK.

Hashes: `hashes.md`.

**The dump's files are encrypted** (PFS, NoNpDrm): only `rePatch/` holds
plain files. Vita3K decrypts the app and update on install; the original
1.05 `NOVA_FileList_Vita_patch.cpk` and movie CPK, decrypted, are kept in
`extracted/decrypted-1.05/` (the installed copies are replaced by the
English ones).

The archives are CRI CPKs (`tools/lscpk.py` lists and extracts them). The
game's own have masked tables (CRI's standard XOR mask) and
CRILAYLA-packed files; the English patch's tables are unmasked.

## Modules loaded (`re-nova.exe --dump-elfs 45`, 2026-11-25)

In the first 45 s (logos, opening movie, intro), with ELFs dumped
(decrypted, relocated) to `extracted/elf/`:

* the game's: `eboot` (module name `NovaMRom`, at `0x81000000`), `libc`,
  `libfios2`. **`libult`, `libsmart` and `libface` didn't load**: later, or
  only for some feature (camera?), or never (Phase 2);
* firmware, LLE: `bootimage`, `sysmodule`, `libSceFt2`, `libpvf`,
  `libsystemgesture`, `libscemp4` and `libsceavplayer` (the movies);
* firmware, HLE in Vita3K: `libngs` (sound, as in utakata), `libfiber`,
  `libnet`, `libnetctl`, `np_common`, `np_manager`, `np_trophy`,
  `libSceScreenShot`.
* **`libscemp4` loads at a different address each time a movie starts**
  (`0x80876000` and `0x80877000` in the same run; the two dumps differ).
  Modules are recompiled for their load address (ss-delta D8), so it needs
  a fixed load base or a relocatable build (Phase 3).

Hashes: `hashes.md`.

## Add-ons

### What was released (research 2026-11-25)

Sources: the official site's add-on pages (psnova.sega.jp `/dlc/quest/`,
`/dlc/pw/`, `/dlc/`, still online), 4Gamer's news of each release, PR
TIMES, bumped.org's PSO blog, Famitsu. 27 PlayStation Store products,
all released 2014-11-27 to 2015-03-26; none after.

* **18 add-on quests** (each a download; every player in a multiplayer
  quest needs it):
  * 6 story quests, ¥600 each: the Makia side story in two arcs,
    Sunshout (サンシャウト編) episodes 1–3 and Garnet (ガーネット編)
    episodes 1–3 (2015-01-22, 02-26, 03-26). They follow the free
    prologue quest that update 1.02 added (運命の殿方).
  * 8 extra quests: 6 at ¥400 (Gran Energy Rush, EXP Fever, Memory
    Fragment Recovery, Super Rappy Time, Memory Fragment Gathering, EXP
    Festival), 2 free (Hard: Lord of Flame, Wave Defense).
  * 4 free challenge quests (Time Attack and Point Attack, two each,
    fixed level 100 or 150).
  * Each batch needed the update of its time (1.01, 1.02, 1.03, 1.05).
* **7 free item sets** (collaborations; claimed in game at the
  storeroom's "receive DLC"): End of Eternity / Resonance of Fate ×3
  (Vashyron, Zephyr, Reanbell: a costume and twin machine guns each), Star
  Ocean 4 ×2 (Edge: armor and sword; Reimi: protector and ribbon),
  Valkyrie Profile (Lenneth: garb, sword, hairstyle), Valkyria Chronicles
  3 (Riela: dress and horn).
* **EXP Boost ×3** (¥300) and a **PS Vita theme** (¥300; not game content).
* Not add-ons: a first-print product code (two costume recipes and an
  EXP boost recipe) and about 11 passwords for Cold Sleep crew members,
  entered in game (enabled by updates 1.01/1.02).
* No content IDs were found. The translators' "28 DLC files, 8 of them
  story" doesn't match this list exactly (6 story episodes): 27 products
  plus the first-print code would make 28 (**hypothesis**).

### What the game checks for

At boot the game probes `addcont0:` for files named `DQST` 1–65,
`DITM` 1–181, `DCSS` 20–52 and `DBCO` 1–33 (2026-11-25): many more slots
than were released.

### What the game carries, and what only the add-on files have

Listed with `tools/lscpk.py` (2026-11-25):

* **An add-on quest file is a data archive.** `DQST000000000028.cpk` (the
  translators' copy of one add-on quest, from #jp-nova) holds 29 files:
  the quest's definitions (`DLC.quest_registry_q550210.csv`, field,
  stage, gate, incident and emergency registries, difficulty), quest
  tables (`QRGN/QTBE/QTCD/QTEQ/QTGT/QTSK00028.csv`), enemy and object
  placements for `region01_field_01`/`06`, and its text
  (`msg_201500`–`201507.rmd`, `msg_230530.rmd`). No models, textures or
  maps: those come from the game.
* **The game doesn't carry the add-on quests' definitions.** Neither the
  base archive (87,268 files) nor update 1.05 (8,133 files) has
  `q550210` or `QRGN00028` or that text. The quest families in the game
  are its own (base `01`–`30xxxx`, 1.05's free quests `10`–`41xxxx`).
* **The game doesn't carry the add-on items either.** Update 1.05's
  `item_dlclist.csv` lists 30 item grants under add-on keys: `DLC_SU_01/02`
  and `DLC_GA_01/02` (costumes and character parts: the Sunshout and
  Garnet arcs' rewards, **hypothesis**) and `DLC_Itm_001`–`009` (9 item
  sets: costumes with weapons, accessories or hairstyles; the 7 collab
  sets plus 2, **hypothesis**). **None of the 30 items is in the item
  tables** of the base game or 1.05 (costume indices 337–345 and the
  1000-range costumes, weapons and parts are absent).
* **Update 1.05 does carry some add-on assets**: voice and sound banks with
  scripts (`DLC_CM_*.acb/.awb/.lua`), event objects and scenes for the
  story add-ons (`ev_dlc_*_memory_card_*`, `*_transponder_*`), and the
  item grant list.
* **The English patch carries the add-ons' translated text** (all 9
  message files of `DQST…28`; 23,577 message files against the official
  1.05's 5,158) but no quest definitions or item rows.


### The add-on files (the owner's plain dumps, 2026-11-25)

25 add-ons in `rom/addcont_plain/PCSG00351/<id>/<id>.cpk`, each with a
`sce_sys/param.sfo` (its title) and no licence files: decrypted copies.
Every released quest and item set is there; the EXP Boost and the theme
aren't. Titles from each `param.sfo`:

| File | Product | Size | Files |
|---|---|---|---|
| `DITM000000000043` | SO4: Edge set (SRF Armor, SRF Blade) | 1,880,344 | 20 |
| `DITM000000000044` | SO4: Reimi set (SRF Protector, Reimi ribbon) | 1,814,800 | 19 |
| `DITM000000000045` | VP: Lenneth set (Valkyrie garb, sword, hairstyle) | 1,915,216 | 27 |
| `DITM000000000046` | EoE: Vashyron set (jacket, twin machine guns) | 1,808,704 | 25 |
| `DITM000000000047` | EoE: Zephyr set (jacket, twin machine guns) | 1,859,904 | 25 |
| `DITM000000000048` | EoE: Reanbell set (coat, twin machine guns) | 1,693,928 | 14 |
| `DITM000000000049` | Valkyria Chronicles 3: Riela set (dress, horn) | 1,788,176 | 19 |
| `DQST000000000001` | Gran Energy Rush (extra, ¥400) | 47,360 | 17 |
| `DQST000000000002` | Hard: Lord of Flame (extra, free) | 55,568 | 19 |
| `DQST000000000003` | Wave Defense (extra, free) | 59,664 | 19 |
| `DQST000000000005` | Garnet ep. 1 (story) | 6,894,872 | 148 |
| `DQST000000000006` | Garnet ep. 2 (story) | 5,494,072 | 152 |
| `DQST000000000007` | Garnet ep. 3 (story) | 10,548,808 | 186 |
| `DQST000000000008` | Sunshout ep. 1 (story) | 6,792,688 | 175 |
| `DQST000000000009` | Sunshout ep. 2 (story) | 7,759,672 | 216 |
| `DQST000000000010` | Sunshout ep. 3 (story) | 8,523,408 | 195 |
| `DQST000000000018` | EXP Fever (extra, ¥400) | 59,672 | 20 |
| `DQST000000000020` | Memory Fragment Recovery (extra, ¥400) | 57,624 | 20 |
| `DQST000000000021` | Super Rappy Time (extra, ¥400) | 55,576 | 20 |
| `DQST000000000022` | EXP Festival (extra, ¥400) | 55,560 | 18 |
| `DQST000000000023` | Memory Fragment Gathering (extra, ¥400) | 51,464 | 18 |
| `DQST000000000024` | Time Attack: Flame Highlands (challenge, free) | 80,240 | 31 |
| `DQST000000000025` | Point Attack: Great Spire (challenge, free) | 74,080 | 29 |
| `DQST000000000027` | Time Attack: Ancient City (challenge, free) | 78,184 | 30 |
| `DQST000000000028` | Point Attack: Steel Wasteland (challenge, free) | 74,080 | 29 |

* **Quest ids:** `DQST` 1–3, 18, 20–23 are the extra quests; 5–7 Garnet and
  8–10 Sunshout (the story episodes; their item rewards are
  `item_dlclist.csv`'s `DLC_GA_*` and `DLC_SU_*`); 24, 25, 27, 28 the
  challenge quests. 4, 11–17, 19, 26 and 29–65 were never released.
  `DITM` 43–49 are the seven collab sets (1–42 and 50–181 unreleased).
  `DCSS` and `DBCO` had no releases among these (the EXP Boost may be
  one of them: **hypothesis**).
* **Item sets carry models and textures**: e.g. `DITM…43` has a costume body
  model and its three textures (`pl_bd_8104_*`), the weapon model
  (`wp_nv_01_20_01_01.axs`), icons, item table rows and text (1.7–1.9 MB).
* **Story episodes carry voice and sound banks** (`DLC_SU_01_01`–`03`,
  `.acb/.awb`), event scripts (`.lua`), 21 data tables and 142 text files
  (5–10 MB). Extra and challenge quests are data and text only (47–80 KB).
* The translators' `DQST000000000028.cpk` from #jp-nova is this same quest
  (`q550210`) with translated text.
* **In Vita3K** (installed as plain folders in `ux0/addcont/PCSG00351/`,
  `re-nova.exe`, 2026-11-25): the game finds all 25 (its boot probes drop
  from 312 missing to 287) and opens each archive at boot; a save loads
  normally with them. Receiving the items (the storeroom's "receive DLC")
  and playing the quests need a save further into the game: not tested yet.

**Conclusion:** unlike Soul Sacrifice Delta (whose update 1.30 holds its
add-ons' content, so ss-delta only records them as owned, D14), Phantasy
Star Nova needs the add-on files themselves. Players supply their own
add-on dumps; Re:NOVA installs them (Phase 5). The table above maps each file to its
product.

## Saves

A new game writes (Vita3K, 2026-11-25) to `ux0:user/00/savedata/PCSG00351/`:
`savedata0.bin` (569,108 bytes: the file SuperNova edits), `system.bin`
(384), and Vita3K's slot records `SlotParam_0.bin` and `SlotParam_255.bin`
(844 each: the game uses SceAppUtil save slots, 0 and 255). The game's
own "will be saved" prompt is followed by the system save dialog.

## Debug features (first look, 2026-11-25)

Looking for a way into any area or story point quickly, as Soul Sacrifice
Delta's `BootSequence` gives (`tools/strrefs.py`, `tools/callers.py`:
string references by MOVW/MOVT pairs and literals, and who calls or holds
a function, without a full inventory).

* **Compiled-in debug code:** a scene class named "DebugLobby" ("Debug
  Lobby Scene Layer"; vtable around `0x823f64c4`, constructor
  `0x8132e5e6`, a large menu builder `0x81331380` with six "DebugLobby"
  references), a "Develop Menu Scene Layer" next to the main menu's scene
  code (`0x81913e64`, held in a vtable at `0x8241acd8`), a "Cutscene Menu
  Layer" (constructor `0x813651f0`, called from six places: probably the
  game's own theater, not debug), engine render-debug toggles ("Debug
  Disp", "Mipmap Debug", "FreezeCamera Debug", …), and in the data
  `test.*` quest tables, `route_debug_battle.csv`, `debug_ul_model.axs`
  and 61 `debug_event_script_*.lua` (test cutscenes).
* **The one place that creates DebugLobby** (`0x810fa010`) is a case of a
  scene state machine (`0x810f7ff8`): it requires four bytes of a global
  object (pointer at `0x82493f0c`), `+0x201`–`+0x204`, all non-zero, and a
  check (`0x810f7696`: `[*0x82493dec + 0x48]`, then a state `== 3`) to
  return 0. **But** those four bytes are part of a block the game saves
  (`+0x1f9`–`+0x205`, copied to the save at `0x3E1F8`) whose initializer
  sets them to 1, and at the title screen they are `01 01 01 01` with the
  check returning 0 (read with `memdump`). Both conditions already hold in
  a normal session, so this case must simply not run at the title: it
  belongs to a later moment, and "DebugLobby" may be a leftover name for a
  scene the released game uses (possibly the hub).
* **Retail entry points remain unverified.** The Develop Menu routine at
  `0x81913e64` is called at `0x819143e8` from the six-state dispatcher at
  `0x8191408e`, which reads the scene state at object offset `+0x20`.
  Keep the story-point saves and Quest Gate routes for Phase 7. A runtime
  probe of either menu can wait until those routes leave a coverage gap.
* **A confirmed way to jump around instead:** `event_boot_parameter.csv`
  (base and 1.05) is the whole story as a chain of numbered steps (each a
  movie, cutscene, event script, quest, tutorial message or chapter card,
  naming the next step), and `event_boot_stage.csv` the flags set at the
  start and end of step ranges (the add-on arcs included). SuperNova's
  `set … progress` takes these step numbers, and it sets flags and opens
  quests: a save editor route to any point of the story (with the risk
  its README states: flags out of order can skip or break scenes).

## Save format (`savedata0.bin`)

From SuperNova 1.26's save library, first decompiled with the owner's
permission, then confirmed from the source and `docs/SAVE_FORMAT.md` its
developer (SynthSy, of Arks-Layer) sent the owner on 2026-11-25; checked
against our own new-game save. The developer's own caution: their editor
is "something i wouldn't base shit on", so these stay **hypotheses**
until our tools confirm them in game. Facts only; nothing of SuperNova's
code is in this project. Little-endian throughout.

| Offset | Size | What |
|---|---|---|
| `0x00` | 4 | a word whose low 20 bits are 569,116 (the 1.00 file size) in both versions' saves; SuperNova checks it to recognise a save |
| `0x04` | 4 | unknown; the game doesn't check it |
| `0x08` | 20 | character name, UTF-16, up to 10 characters |
| `0x20` | 4 | play time, seconds |
| `0x30` | 200 × 44 | inventory records, followed by two little-endian u16 values at `0x2290` (capacity, occupied count) |
| `0x2294` | 5000 × 44 | storage record area, followed by the same pair at `0x37DF4`. The tested save showed 2,000 usable slots and one occupied slot. |
| `0x3B43C` (242,748) | 4 | **story progress**: a step number of `event_boot_parameter.csv` (0 at character creation) |
| `0x3B448` (242,760) | 4 × 8 | class level and EXP: Hunter, Ranger, Force, Buster |
| `0x3B4E4` | 168 each | skill boards |
| `0x3B6DC` | | learned skills; a log of them at `0x88FE4` |
| `0x3C03C` | | learned Gran Arts |
| `0x3C5DC` | | palette actions |
| `0x3FF54` (261,972) | 300 × 8 | **quests made available**: quest id (u32), then clear ranks as 3 bits per difficulty (Normal, Hard, Very Hard, Super Hard, Extra Hard; 1–4 = C–S) |
| `0x408B4` (264,372) | 4 | the quest list's count |
| `0x408B8` (264,376) | 64 × 8 | Promise Orders: id (i32) and 4 status bytes (byte 1 > 0: completed) |
| `0x4442C` (279,596) | 4 | Gran Energy (soft cap 100,000,000) |
| `0x3B23C` | 4,096 bits | **story event flags** in 1.05, bit `i % 8` of byte `i // 8` using the numeric key from `event_flag.csv`. The table ends immediately before story progress. |

* File size: 569,108 bytes for 1.05 (ours), 569,116 for 1.00. No checksum,
  no compression, no encryption at the game's level.
* Story progress reads as chapter, part, step: 2020015 is chapter 2, part
  020, step 015; a quest's difficulty needs a minimum (`pass_progress`,
  column 16 of `*.quest_difficulty.csv`).
* December 14 sweep correction. Across the four Grand Act I resaves,
  story bits 236–239 appeared on entering Cold Sleep, 240 after
  defrosting, 242–243 and 1506 after the Bridge, and 271–274 and 516
  after lab research. These track the event table at `0x3B23C`.
  The earlier 42-word candidate at `0x8AC34` stayed byte-identical.
  Its relationship to the setter at `0x814236C6` and the words at
  `0x8ABB4` remains a **hypothesis**. Do not use it to seed story flags.
  The story opens a quest by adding it with results 0
  (`0x817A40B8`).
* With the story step, the available quests and the event flags in one
  file, a test save for any point of the story is a matter of writing
  those three (plus levels to survive there): `tools/` can do it from the
  game's own tables, without SuperNova, when Phase 7 needs it.

## Inventory (Phase 2, 2026-11-25)

The 1.05 eboot (`NovaMRom`, at `0x81000000`, code to `0x8246c000`), read
with the kit's `velf.py`, `imix.py` and `inventory.py` (NIDs from
vita-headers `e66ebe90`; outputs in `generated/inventory/`):

* **40,181 exception-table entries**: 39,704 code functions (39,269
  Thumb, 435 ARM), 476 import stubs. 6.58 million instructions decoded,
  98.85% Thumb; 9,601 NEON; 1,658 jump tables (none jumping out of its
  function); 65,867 indirect branches (65,000 register calls: C++ virtual
  calls); 23,298 address-taken functions. One function has 50 unreached
  bytes; 97 orphan code roots.
* **Imports: 33 libraries, 500 functions, all named.** No camera or face
  library (SceCamera, libface/libsmart's exports): with neither module
  loading through the first quest, they are bundled leftovers.
  Notable: SceNgs (34), SceAvPlayer (13), SceCommonDialog (22), SceIme
  (3), SceAppUtil (10), SceNet/SceNetCtl (ad hoc), SceTouch +
  SceSystemGesture, SceJpegUser, SceScreenShot, SceNpTrophy.
* **ARM-mode relocations:** the eboot has `R_ARM_MOVW_ABS_NC` /
  `R_ARM_MOVT_ABS` (types 43/44) in ARM code, which neither sibling has.
  The recompiler refused them; the kit now decodes their immediates at
  run time as it does the Thumb forms (`arm_mov_imm16`).

### Where things are (eboot 1.05)

| What | Where |
|---|---|
| GXM init: `displayQueueMaxPendingCount = 2`, display callback `0x81aa9413`, callback data 0x18 bytes | `0x81a24ab4` (the value upstream's `fc9fadfc` started honouring: the boot hang) |
| Display callback: `sceDisplaySetFrameBuf`, **one** `sceDisplayWaitVblankStart` per frame | `0x81aa9412` |
| Vblank thread: registers a vblank callback, loops on `sceDisplayWaitVblankStartCB` until a quit flag (`0x8249d110`) | `0x81a2480c` |
| Frame limiter: when the caller supplies zero vblanks, waits `60 / rate` using the value at `*(0x82474314) + 0xcc`. Startup writes 30 and sets the physics step at `0x82474334` to `1/31`. The Phase 5 prototype tests 60 with a step of `0.016`. | Limiter `0x81a24692`, startup store `0x8178c5f4` |
| Camera input updates clamp the elapsed vblanks to 2–6 before applying acceleration and integrating yaw and pitch. The Phase 5 eboot override lowers the minimum to one vblank while the limiter is set to 60. | Minimum constants at `0x811152cc`, `0x816c55cc`, and `0x8188389a` |
| The grounded Sword opener (`AttackSwordLand01`) sets the attack-lock end at native action frame 32 and the Just Attack marker start at frame 18. Stock traces showed the lock clearing 26 vblanks into the action at both rates. The next attack update could consume a held follow-up one vblank after that at 60 FPS and two at 30 FPS. The 60 FPS override adds one native action frame to the lock end. The first prototype also moved the marker, which delayed its callback by one vblank at 60 FPS, so the final override uses the original marker timing. | Lock end at `0x81c5d97e`. Marker start copied at `0x81cfae36` and read for scheduling at `0x81cfafb2`. |
| Field render pass: 480×272 logical target with 4× MSAA, a 960×544 colour surface and colour downscaling disabled. Vulkan doubles each dimension for the sample layout and applies the resolution multiplier. | Gran Water Rig 2, 1× and 2× scene traces (`02-baseline.md`) |
| Display queue add | `0x81aa9392` |
| Pad read (`sceCtrlReadBufferPositive2`); peek | `0x81592100`; `0x81b1ca18` |
| **Pad conversion** to the game's internal, Xbox-style buttons, one place for menus and combat alike: each Vita button is tested (`ands r1, r4, #mask`) and its internal bit set: Cross `0x4000` → A `0x1000` (test at `0x81b1cb80`), Circle `0x2000` → B `0x2000`, the confirm button (test at `0x81b1cb94`), Square `0x8000` → X `0x4000`, Triangle `0x1000` → Y `0x8000` | `0x81b1cb00`–`0x81b1cbd0` (found by SynthSy's `button_swap.py`, checked here) |
| The Cross layout exchanges the two physical bits in the pad mask before Nova converts it. The profile sets the same enter-button assignment for Vita common dialogs after verifying the native module. | Pad mask load at `0x81b1cade`. AOT feature `confirm_button`. |
| Touch and gestures | `0x81a24fa8`–`0x81a2565e` |
| Sound: NGS system update, its audio-out port | `0x819f7ec6`, `0x819f7e5c` |
| Movies: `sceAvPlayerInit`, its audio port | `0x81367016`, `0x813675da` |
| Saves: `sceAppUtilSaveData*` (slot search, mount, save, remove) | `0x81423cdc`–`0x81425422` |
| Add-on probes (`addcont0:` `stat_file`) | at boot (02-baseline) |

### Ad hoc multiplayer calls (eboot 1.05)

Verified against the import inventory and disassembly of the relocated 1.05
eboot (`docs/hashes.md`). Addresses are Thumb instruction addresses.

| Game path | Wrappers and import call sites |
|---|---|
| Initialize networking and register for ad hoc events | Session initializer `0x81b17c8e` calls the refcounted NET wrapper `0x81a25664`. It loads `SCE_SYSMODULE_NET` at `0x81a25684`, then calls `sceNetInit` at `0x81a256ae` with a 128 KiB buffer and `sceNetCtlInit` at `0x81a256b6`. The session registers its callback with `sceNetCtlAdhocRegisterCallback` at `0x81b17ca6`. |
| Connect through the Network Check dialog | Caller `0x81976fe0` enters `0x81b181aa`, which calls `sceNetCheckDialogInit` at `0x81b18232` with mode 1 (`SCE_NETCHECK_DIALOG_MODE_ADHOC_CONN`). The game calls `sceCommonDialogUpdate` at `0x81b18694` and `sceNetCheckDialogGetStatus` at `0x81b186b6`. |
| Read the result and local address | Caller `0x81976efa` enters `0x81b17eaa`. It checks `sceNetCheckDialogGetResult` at `0x81b17f74` and reads the local IPv4 address via `sceNetCtlAdhocGetInAddr` at `0x81b17f86`. The abort and term calls are at `0x81b17f4c` and `0x81b180be`. |
| Open the game socket | Caller `0x81977002` passes virtual port 5 to `0x81b18366`. The wrapper calls `sceNetSocket` at `0x81b183a6` with `AF_INET` and `SCE_NET_SOCK_DGRAM_P2P`, then binds the local address at `0x81b1840c` with guest port 3658 and virtual port 5. |
| Enumerate peers | Wrapper `0x81b18452` counts and fills the peer list through `sceNetCtlAdhocGetPeerList` at `0x81b18482` and `0x81b184ae`. Callers at `0x81977b0a` and `0x81977b48` read the count and copy the peer IPv4 addresses. |
| Send and receive game traffic | Packet pump `0x8197b960` calls the send and receive routines at `0x8197ba82` and `0x8197ba8a`. The import calls are `sceNetSendto` at `0x81ffd96e` and `sceNetRecvfrom` at `0x81ffd3ee`. The receive uses `SCE_NET_MSG_DONTWAIT`. |
| Tear down the session | The full cleanup path unregisters the ad hoc callback at `0x81b17d80`, shuts down and closes the socket at `0x81b17db2` and `0x81b17db8`, and calls `sceNetCtlAdhocDisconnect` at `0x81b17dd2`. The refcounted NET release calls `sceNetCtlTerm` and `sceNetTerm` at `0x81a2571e` and `0x81a25722` before unloading the module. |

The eboot imports no `sceNetCtlAdhocConnect` or direct AdhocMatching/RUDP
entry points. Vita3K's `SceCommonDialog` handler already wakes the
`SceNetCtl` discovery worker for mode 1, and its `SceNet` P2P socket owns
the guest-to-host port mapping. Nova's profile opts into `--player N`
and uses ss-delta's loopback and LAN setup. The shared runtime logs P2P
datagrams with `VITA3K_NET_TRACE=1`.

## Recompiler coverage (Phase 3, 2026-11-25)

| Module | Functions recompiled | Left to the fallback CPU |
|---|---|---|
| eboot | 39,700 | 4 (2 instructions: one `hint`, one `mcrr`) |
| libc | 1,552 | 0 |
| libfios2 | 576 | 0 |
| fw sysmodule, libSceFt2, libpvf, libsystemgesture, libscemp4, libsceavplayer | 19, 772, 101, 29, 274, 305 | 0 (libpvf's `stc`/`svc` are data, as in utakata) |

eboot code hash `3a14d6ab72184506`.

**Kit changes this game needed** (both checked against the siblings:
ss-delta's and utakata's eboot and libc generate byte-identical code with
and without them):

* ARM-mode `movw`/`movt` relocations (types 43/44): decoded at run time
  like the Thumb forms (kit `eb1a5a6`).
* **Linker veneers.** The eboot reaches libc's `memcmp`, `memcpy`,
  `strlen`, `memmove`, `strcmp` and libstdc++'s `_Atomic_fetch_add/sub_4`
  through islands of 10-byte Thumb veneers (`movw ip; movt ip; bx ip` →
  the ARM import stub; one island at `0x81b1db3e`–`0x81b1dd98`, inside an
  exception-table range). They aren't functions, so every call went
  through the fallback CPU and escaped at the stub: 541,073 native→JIT
  calls in 30 s to the title (`SSD_AOT_TRACE`), still 100.0% of
  instructions native. A call to such a veneer now calls the import
  directly (kit `dff8964`).
* **NEON fixed point and `vuzp`; data words in ARM code.** Four eboot
  functions were left to the fallback CPU, which a native-only run can't
  have: `0x819f5600` converts with `vcvt.s32.f32 q, q, #15` and
  `0x819fbe1e` de-interleaves with `vuzp.32` (sound mixing, **hypothesis**
  from the arithmetic); `0x822ab534` and `0x822db34c` are ARM functions
  whose linear decode runs into data (a literal word; Thumb code after
  the ARM function), read as conditional `svc`. The kit now translates
  both NEON forms, and an ARM-mode conditional `svc` is a trap rather
  than a reason to skip the function (kit `73e78fd`). The eboot
  recompiles whole: 39,704 functions, none left to the fallback CPU.

### Native code in the game (2026-11-25)

`re-nova.exe`, the 9 modules from `build/recomp/`, JIT kept as the
fallback: every module placed where its native code expects (`libscemp4`
too, though it loads at a new address each movie: the fork places it at
its recompiled base), each verified against guest memory; the title at 30
FPS; 8.1 billion native instructions against 1.68 million on the JIT
(100.0%) before the veneer fix.

After it: 0 escapes, 0 native→JIT calls, 0 JIT instructions inside the
modules (75 s to the title). Comparison suites against dynarmic: eboot
8,839 instruction tests and 333 function tests, libc 3,025 and 118,
libfios2 2,196 and 47, **0 failing**. Differential run (`SSD_AOT_DIFF`,
90 s to the title): 30,748 calls checked, **0 mismatching**.

Native code only (`jit = false`) before the NEON fix: the title and its
menu, then the game stopped after Continue, at `0x819F5600` and
`0x822AB534` ("no native code"): the functions above.

After it (2026-11-25, `jit = false`, the 1.05 eboot whole): title →
Continue → load (system dialog) → the story movie → the opening
cutscenes → the training room: the movement quest cleared ("QUEST CLEAR"),
then "Attacking": a Krahda fought and defeated with normal attacks and a
Photon Art, the player hit back (HP 251 → 227). 30–31 FPS throughout (the
game's own cap, as in Vita3K). Log: 0 critical lines; the 407 errors are
all probes for files that don't exist (add-on IDs not installed, empty
save slots `SlotParam_<n>.bin`). Counters at close: 59,876 native entries,
0 escapes, 6.05 billion native instructions, no JIT at all.

Seen on the way: the "Attacking as a Hunter/Ranger" help page 3/3 ends
in a stray `[b` after "by attacking normally." **Hypothesis**: the
patch's text, not our rendering; to compare in Vita3K before it goes to
the owner (who reports translation issues). The help text isn't stored as text:
`msg_<id>.rmd` files carry a `FontConverterDll_1.0.1.3_rc6` header, the
translators' messages converted to glyph data ahead of time, so a stray
tag would sit in that data.

Further, native only (`tools/to-quest.py` and the driver, ~24 min): the
four training quests (movement, attack, guard against a timer, four
enemies), the chapter card, the scripted fight without photons, then the
first field quest, "Steel Wastelands 1": lock-on combat, six Darkers
defeated, a level up, drops. 15.6 billion native instructions, 0 escapes,
0 critical lines. New in the log, to compare in Vita3K (**hypotheses**
until then): the shader translator's "Unhandled load using texture buffer
with sb mode 0 and lod mode 0" (rock walls near the field's start look
like loose blocks: may be the same), and one `sceKernelWaitThreadEnd` on
an unknown thread ID. Not yet reached: the quest's clear and the return.

The owner then played on (native only) through several of that quest's
areas; at an area change the game went black at 1 FPS, idle. Thread
`Aska` had stopped at `0x81AD4620`, "no native code": case 25 of an ARM
jump table (`cmp r1, #0x36; bhi default; ldr pc, [pc, r1, lsl #2]` at
`0x81ad43c0`, a setter that stores one field per case), its only use in
12.1 billion instructions. The inventory resolved the table but the
translator emitted the load as an indirect jump, so no case inside the
function had native code; the JIT had hidden it. Kit `471b706`: the
eboot's 14 ARM tables (all this form, all cases inside their function)
are switches. The eboot's other unresolved indirect jumps (21 `bx ip`)
sit in dead padding after function returns.

### The owner's playthrough to the hub (2026-11-25)

Native only, after `471b706`: the rest of Steel Wastelands 1, the final
cutscene and the hub, saved there (`build/saves/hub-lv3/`, Lv. 3, 0:14).
10.3 billion native instructions, 0 escapes, 0 critical lines.

* **The update notices at the hub are the patch's text.** Entering the
  hub shows one notice per update. In upstream Vita3K 4432 (OpenGL) as in
  ours: 1.01's is English, 1.02's to 1.05's have English titles and
  Japanese bodies. Confirmed in Vita3K: for the owner to report to
  Arks-Layer.
* **Upstream 4432 on Vulkan crashes entering the hub** on this PC: a
  null write in `amdvlk64.dll` (AMD's driver) while compiling a new
  pipeline (log kept as `build/upstream-4432-vulkan-hub-crash.log`).
  Ours passes the same point; upstream comparisons past the hub use
  OpenGL here.
* **First sight of a pipeline.** In the final cutscene a character was
  missing (hair only) until the camera cut, then drawn. The front end
  compiles new pipelines in the background and skips their draws
  meanwhile (ss-delta's decision). Reproduced on the opening: with the
  cache emptied, the cold-sleep pods rising up the shaft are missing for
  about 2 s, drawn from the start with the cache warm (same inputs, same
  timing, `build/shots/cold-sheet.png` against `warm-sheet.png`). The
  cutscene itself wasn't replayed (no save before it): the same cause is
  a **hypothesis** for it, a strong one.

### The player under double-buffer (2026-11-25)

At the hub, with `double-buffer` the player's hair is black with red
and green specks and the armour's orange lights are out; with
`external-host` both are right. In the creator (baseline) the confirmed
base character was a silhouette.

* The game reads back seven colour surfaces it renders (`SSD_SYNC_TRACE`):
  `0x62280040` and `0x62380040` (512×512), `0x62480040` (128×128),
  `0x62490040` and `0x62390040` (256×256), `0x61883cc0` (128×64),
  `0x6022d520` (64×32), all RGBA8. `0x62280040` is the player's
  composited texture atlas (armour, skin). Dumped from guest memory at the
  hub (`memdump`): under `external-host` the 128×64 and 64×32 surfaces and
  a band of the atlas hold dense data that looks like compressed texture
  blocks; under `double-buffer` they hold the old contents, grey stripes
  with sparse red and green: the hair's specks. Those regions are sampled
  as compressed textures, which the renderer reads from guest memory, not
  from the surface cache. **Hypothesis**: the game encodes them on the GPU.
* The cause, in the fork's surface cache: under `double-buffer` a
  surface reaches guest memory in two steps (image → the GPU's buffer →
  guest memory). The end of a scene does both; the **immediate** sync, for
  a surface rendered earlier and read now, did only the first. Under
  `external-host` the GPU's buffer is guest memory, so the first step was
  enough. Fork `bae0df8c` adds the second step to the immediate sync.
  After it, all seven surfaces are byte-identical between the mappings,
  the hub's player and the creator's base character draw right.
* Not this: unsized uniform buffers (`VITA3K_UNSIZED_WINDOW=64` changed
  nothing).
* **Casts** are drawn flat black once confirmed in the creator under both
  mappings: a separate bug (Phase 4's next item).

### The Cast composite (2026-11-26)

When a Cast's base character is confirmed in the creator, the game
composites its textures on the GPU (frames 3200 and 3204): render targets
`0x627d0040` and `0x630d0040` (1024×1024, RGBA8) drawn by fragment shader
`8ba7b5d2…`, `0x62bd0040` by `43074213…`, two 512×512 ones; each is then
copied out with `sceGxmTransferCopy` as `RAW128` (`0x657eaa60`,
`0x6528aa60`, `0x65d4aa60`, `0x65eaaa20`), and the model samples those.

* The 1024×1024 targets were solid opaque black: the composite drew
  nothing. Shader `8ba7b5d2` blends ten DXT1 textures (nine sRGB) with
  tints from its 896-byte uniform buffer. One texture is sampled directly;
  the other eight through the **texture buffer** (the shader loads a
  texture's 16-byte descriptor into registers and samples with it), with
  no LOD argument. The translator handled only LOD-replace samples there
  and dropped the rest ("Unhandled load using texture buffer with sb mode
  0 and lod mode 0", the same error seen in Steel Wastelands 1). Fork
  `026ee57a` translates every LOD mode; the body is now shaded grey with
  its orange lines, as in the preview.
* Checked, not the cause: the texture-buffer indices (entries 1–5 and 7–9,
  byte offsets 20…148, mapped to the units of the same number) and the
  translator's 4 bytes added to loads without moe expand (without them,
  in this shader only, the arms gain orange panels the preview doesn't
  have, so the 4 bytes are right here).
* Then the legs and hip plates came out green and cyan. The translator
  took a buffer word's offset / 4 as the texture's resource index, but the
  GXP has a table for this (`texture_buffer_dependent_sampler`: per word,
  `{resource << 2 | word, buffer word}`). Here word 4 holds `sTex_0`, 8
  `sTex_7`, 12 `sTex_5`, 16 `sTex_1`, 20 `sTex_8`, 28 `sTex_9`, 32 `sTex_6`,
  36 `sTex_2`; `sTex_4` is sampled directly, `sTex_3` through an iterator.
  Read through the table, the shader's nine UV transforms (uniform pairs
  from `sa0` up, 8 registers each) pair one to one with its nine textures
  (`sTex_0`–`sTex_2` take transforms 0–2, `sTex_4`–`sTex_9` 3–8), which the
  old rule broke (`sTex_4` twice, `sTex_0` and `sTex_6` never). Fork
  `e2630a8a` reads the table; the confirmed Cast matches the preview.
  The units' textures, decoded roughly: 0, 4, 7 green masks; 1, 5, 8 RGB
  region masks; 2, 6, 9 grey shading; 3 a 1024×1024 region map.
* Test notes: over RDP the remote display runs at 32 Hz, which caps every
  game at 30–32 FPS (ss-delta's Phase 1 exe as well), and window
  screenshots can come back black for a while (likely the RDP window
  minimized); the `frame:` capture keeps working.

### Quest weather in the rendering sweep (2026-11-26)

The quest registry selects a weather pattern. The Gran Water Rig 2 quest
`55210` uses pattern `201`, and the Ancient City 1 quest `80100` uses
`601`. The base game's `param_quest_weather.csv` and `weather_random.csv`
have four choices for each pattern. `param_weather.csv` assigns rain and
sandstorm effects to two choices in each group. A copied save, matching
spawn and matching camera can therefore give different weather across
launches. The warm Ancient City 2× repeat shows rain and blue-grey haze.
The exact active weather IDs in the comparison captures are unverified.
The 1.05 patch archive replaces `weather_property.csv` and
`weather_sky.csv`, while `weather_random.csv` is in the base archive.
Rewriting the two patterns' choices in a disposable base archive still
produced a dry Ancient City spawn. The source of the initial weather
remains open. The two mappings' closest dry captures at 1× and 2× match
in foreground and distant terrain (`02-baseline.md`).

Read tracing confirms both tables are loaded at boot. In an unmodified
Ancient City 1 run, the game read `eff_map_wea_shine06.axs` and its
animation at area entry, then read the rain pair exactly 320 seconds
later. The region-6 weather rows map these effects to the clear and rain
types. Comparable external-host runs did not load either effect in
their sampled windows. Gran Water Rig loaded the equivalent clear
effect `eff_map_wea_shine02.axs` in one `external-host` run and the rain
pair in a `double-buffer` repeat. A test archive with all candidates
set to rain and `300,20` shortened to `005,01` still loaded the sandstorm
assets and did not load the rain assets during a 20-second Ancient City
sample. The effect reads distinguish these presets when they occur.
Selecting the initial preset deterministically remains open.

Unmodified replays have since logged the clear effect under both
mappings for each quest. Gran Water Rig loaded `shine02`, and Ancient
City loaded `shine06`. At 1× the Gran Water Rig pair has identical near
terrain and a 1.094-point mean RGB difference in the distant crop at
the 20-second checkpoint. The file-read trace identifies the common
effect. The render comparison still depends on camera and capture time.

## Other ports (2026-11-26)

[aggc01/phantasy-star-nova-recomp](https://github.com/aggc01/phantasy-star-nova-recomp)
(GPL-2.0+, a fork of Project Nativ, Nova work since 2026-11-18): ARM to C
with Clang into one executable, built on the player's PC; Sony's own
libraries (libgxm, libc, AvPlayer…) recompiled and run, with the
kernel, GPU and dialogs reimplemented. Same 1.05 eboot as ours (ELF
SHA-256 `abb45e17…`, checked). Its English is its own overlay **derived
from Arks-Layer's translation** and committed as text: nothing of its
localization (text, redrawn UI art, re-subtitled movies) may come here
(D2). Its docs mention a third Nova port on Nativ, built on 1.00.

Facts from its notes worth checking for our Phase 5 (**hypotheses** here
until checked against our binary and in our runs; two spot-checked):

* **60 fps** (its `docs/psnova/60fps-sites.md`, `frame-rate.md`): the
  frame limiter `0x81a24692` waits `60 / fps` vblanks, `fps` at
  `*(0x82474314) + 0xcc`, called once a frame from `0x81a7756c`; the only
  store of 30 is `movs r1, #0x1e` at `0x8178c5f2` (checked), in a startup
  routine that also writes 1/31 over the step constant `0x82474334`
  (default 0.016, checked) that physics steps derive a count from. Game
  time comes from counted vblanks, so 60 = `fps` 60 + step 0.016. Risks it
  names: the vblank callback `0x81a24874` adds 1 whatever the notify count
  (a late host vblank thread loses time); a cutscene fade (captain scene)
  ran twice as fast at 60.
* **Pacing on Windows**: the game polls with `sceKernelDelayThreadCB(200
  µs)`; coarse host timers cost its main thread up to 19–30 ms a frame
  there. To compare with Vita3K's timers when 60 fps is tried.
* **Places it found picture faults** (its renderer, possibly not ours):
  the player's shadow edges (line primitives), Lutina/Fildia close-up
  colours (sRGB), Fildia on the bridge (near geometry; depth clip), particle
  strips (instancing), missing party in the ruins, dark bands in fields, a
  long-session slowdown in planet fields. A checklist for our sweep.
* It reads the GXP's texture-buffer table the same way fork `e2630a8a`
  does (`{resource << 2 | word, SA index}`), for precomputed
  states; its shader translator refuses a sampler loaded into a temp
  register (the texture-buffer form) and draws such draws in software.

### Ground texture shimmer in motion (2026-11-27)

A temporary sampler trace in `sync_texture` from boot through the hub into
Large Spire 1 logged 195 unique texture/sampler bindings (161 non-surface
textures ≥ 64×64). Unlike Shinobido 2 (where repeating textures either
shipped with `true_mip == 1` or full 8–11 level chains), Phantasy Star
Nova's environment textures combine three factors that cause heavy ground
shimmering during camera movement:

* **Missing and truncated mipmap chains.** Most large repeating swizzled
  UBC1 environment textures ship with only 1–5 mip levels in guest memory
  (verified against adjacent texture allocation strides in VRAM, e.g.
  `0x62570A80` and `0x6263B480` are 1024×1024 UBC1 with `true_mip = 2`,
  occupying exactly `0xA0000` bytes = mip 0 + mip 1, stopping at 512×512;
  `0x626DB480` and `0x6279D9C0` are 512×512 with `true_mip = 3`; the hub's
  `0x62966200` 1024×2048 has `true_mip = 4` and `0x62B64C00`/`0x62C0F400`
  1024×1024 have `true_mip = 5`). Because `VKTextureCache::configure_texture`
  only generated mips for `mip_count == 1`, simply enabling `[display]
  mipmaps = true` left almost all terrain textures untouched.
* **Aggressive negative LOD bias.** The game calls `sceGxmTextureSetLodBias`
  with raw values `15` (`-2.0`), `23` (`-1.0`) and `24` (`-0.875`) on its
  environment textures (plus `mip_filter = 0` on several), pushing sampling
  1–2 mip levels sharper than Nyquist even after full mip chains are built.
* **No anisotropic filtering.** The single-game front end left
  `anisotropic_filtering = 1`, so clamping negative LOD bias to `0.0`
  without anisotropic filtering blurred oblique floors.

All five environment fragment shaders inspected (`0b7e0cd1`, `89cba5e1`,
`e171f832`, `21267fa2`, `cde1e91a`) sample via `OpImageSampleImplicitLod`.
The fix (`smooth_mip_sampling` in fork `bf7770fc`, opted into by `re-nova` with
`[display] mipmaps = true` by default) completes partial mip chains
(`uploaded_mip_count < bit_width(min(w, h))`, preserving the game's
uploaded mips and blitting the missing tail), clamps negative `mipLodBias`
to `0.0`, uses trilinear mip filtering when minification is linear, and
enables up to 16× anisotropic filtering (clamped to device limits). Setting
`[display] mipmaps = false` restores Vita-like behaviour.



## Nova prompt textures and live state (1.05)

Both prompt pages are swizzled BC2 (GXM UBC2, 0x86000000), with top-left
coordinates and no vertical flip. FNV-1a hashes cover level zero only.

| Page | Size | Base | 1.05 | English v1.1.0 |
|---|---|---|---|---|
| Common | 1024 × 1024 | 79ad628316155c54 | 3952dbcdde2eb1a0 | 0fafbbe6919f5a93 |
| Field | 1024 × 512 | 844e325816d752f7 | 75db464c8b40f770 | 75db464c8b40f770 |

Run `tools/button-atlases.py --help` for local regeneration. Only coordinates,
hashes and format metadata belong in the generated include. Unmatched pages
retain the original art.

On the copied Hunter save, follow the pointer at `0x82493fbc`, then
dereference +0x3278 and +0x3c to reach the player. The apparent copy
through `0x82493dcc` was empty after a fresh launch. Player offsets +0x1b0
and +0x1b4 held maximum and current HP (307/307, then 307/243). The status
display held a separate copy of the maximum at +0x714.
The GP pair at +0x1b8 was followed by values in hundredths. The loaded
save at `*0x82493eac` matched the file header, quest count and Gran Energy
at +0x4442c (337). These are update-specific observations.

### Local player and inventory checks (1.05)

* The player and companions use type 0x8241768c. The player occupies the
  manager slot at +0x3278. Additional slots have a 12-byte stride and
  reference objects of type 0x824170c0 with the actor pointer at +0x3c.
  G-Krahda used 0x82417448 and training Agrios used 0x823de1c4. The
  one-hit setting accepts these two types only. It tracks original health
  by slot, actor, slot identifier and maximum HP for live deactivation.
* The stat setter at 0x81375318 receives the actor in r0, the clamped
  value in r2 and the destination in r3 at 0x8137531e. Both the absolute
  and additive HP paths pass actor +0x1b4. The player protection override
  compares that destination and actor with the local profile's validated
  address in the upper 30 bits of the context word. Bit 1 enables the
  check and bit 0 retains the confirm layout. Forcing individual observed
  dodge flags did not stop incoming damage.
* Item pack records start at +0x30, stride 44. Capacity and used count
  are at +0x2290. The item menu on a disposable save identified type 3,
  category 1, IDs 1–6 as Monomate, Dimate, Trimate, Sol, Moon and Star
  Atomizer in that order. Monomate use reduced the u16 at record +14
  from seven to six. Item pack and storage are separate.
