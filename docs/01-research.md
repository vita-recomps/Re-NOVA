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

All three CPKs are CRI CPKs with an unencrypted `@UTF` table of contents
(header `CPK `, then `@UTF` at 0x10), seen in the patch and DLC files.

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

The game checks for its add-ons by file name in `addcont0:`: `DQST` 1–65
(quests; the English patch's old DLC file was `DQST000000000028.cpk`),
`DITM` 1–181 (items), `DCSS` 20–52, `DBCO` 1–33 (`stat_file` probes at
boot, 2026-11-25).

## Saves

A new game writes (Vita3K, 2026-11-25) to `ux0:user/00/savedata/PCSG00351/`:
`savedata0.bin` (569,108 bytes: the file SuperNova edits), `system.bin`
(384), and Vita3K's slot records `SlotParam_0.bin` and `SlotParam_255.bin`
(844 each: the game uses SceAppUtil save slots, 0 and 255). The game's
own "will be saved" prompt is followed by the system save dialog.

## Inventory (Phase 2)

Not started.
