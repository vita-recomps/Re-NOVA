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
* The fork's `Vita3K.exe` doesn't flush its log when closed: a trace-level
  log ends ~0.3 s into the run. The front-end executables flush on close
  (ss-delta's `close` waits for that), so the hang is easier to study with
  `re-nova.exe` (Phase 1) or by bisecting.
* Side note: the game lists `app0:` before opening its CPKs, which fits the
  community report that a stray, renamed copy of the patch CPK in the
  folder broke the translation (**hypothesis**: it may mount CPKs it finds
  by listing).
