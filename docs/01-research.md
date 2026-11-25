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

**Conclusion:** unlike Soul Sacrifice Delta (whose update 1.30 holds its
add-ons' content, so ss-delta only records them as owned, D14), Phantasy
Star Nova needs the add-on files themselves. Players supply their own
add-on dumps; Re:NOVA installs them (Phase 5). Which `DQST`/`DITM` number
is which product needs the actual files.

## Saves

A new game writes (Vita3K, 2026-11-25) to `ux0:user/00/savedata/PCSG00351/`:
`savedata0.bin` (569,108 bytes: the file SuperNova edits), `system.bin`
(384), and Vita3K's slot records `SlotParam_0.bin` and `SlotParam_255.bin`
(844 each: the game uses SceAppUtil save slots, 0 and 255). The game's
own "will be saved" prompt is followed by the system save dialog.

## Inventory (Phase 2)

Not started.
