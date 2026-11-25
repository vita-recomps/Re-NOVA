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

## Inventory (Phase 2)

Not started.
