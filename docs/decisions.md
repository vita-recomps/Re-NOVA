# Decisions

Irreversible or far-reaching choices, with their reasons. Same format as
ss-delta's and utakata's.

## D1 — Approach and toolchain: the family's (accepted, 2026-11-25)

The game's code is recompiled ahead of time to C++ with the shared
recompiler (vita-recomp-kit) and runs in the shared Vita3K fork (branch
`games`), which supplies the HLE, GXM, the renderer and the shader
translator. The end state is NativeCPU with no JIT, in a single-game
executable built from the fork's `game-frontend` and a `games/re-nova/`
profile. Both are git submodules with relative URLs, as in ss-delta (D17)
and utakata (D4).

**Why:** ss-delta and utakata prove the approach on two PS Vita games, and
everything they built (recompiler, front end, install flow, packaging,
platforms) applies here unchanged.

**Condition (the owner, 2026-11-24):** changes to the shared fork and kit
must not break ss-delta or utakata. The rules are in `03-plan.md`, Phase 1.

## D2 — Nothing from the dump, the firmware or Arks-Layer is committed or redistributed (accepted, 2026-11-25)

As in the siblings: nothing derived from the dump or firmware is
committed. In addition, nothing from Arks-Layer: the English patch, their
translation text, tools, or files from their Discord. Players supply the
patch themselves. Arks-Layer is credited first and foremost in the README,
release notes and anywhere else credits appear, as their repository's
`AGENTS.md` requires of any project that uses their work. This project's
licence covers only its own code and says so. No one working on this
project (including AI tools) writes translated text or opens pull
requests, issues or comments on Arks-Layer's repositories.

## D3 — Target: PCSG00351 update 1.05, played with the player's own English patch (accepted, 2026-11-25)

The supported build is the Japanese release PCSG00351 with update 1.05.
The English patch replaces the update's `NOVA_FileList_Vita_patch.cpk`
(so it works only on 1.05) and is installed by the player, either as a
rePatch folder or as a replaced update file. Reference build for testing:
the "formal 1.0 release" of 2026-11-12, which arks-layer.com distributes
as `Nova EN Patch v1.0.1.zip` (CPK SHA-1
`af1f1669bc8471ce80669baa6cc2f7c67d637d08`).
Without the patch the game runs in Japanese, as a by-product.

**Confirmed in Phase 2:** the patch is data only (no code), so a newer
patch never needs a rebuild of the recompiled modules.

## D4 — Names (accepted, 2026-11-24)

Title **Re:NOVA**; project id and repository `re-nova`; executable
`re-nova.exe`. Chosen by the owner.

## D5 — The fork stays on targeted upstream fixes; the full sync is its own project (accepted, 2026-11-25)

Re:NOVA needs upstream Vita3K's display-queue fix (`fc9fadfc` and the two
commits after it): without it the game hangs on a black screen at boot.
Those three are cherry-picked onto the shared `games` branch. Bringing
the whole fork up to date with upstream is a separate, planned project:
a trial merge (2026-11-25) conflicts in 35 files (renderer, kernel, CPU,
shader translator, GXM, I/O) across 278 upstream and 210 fork commits,
and touches every game on the fork.

**Why:** the owner's choice; the full sync is the riskiest change to the
shared code there is and deserves its own resolution and a check of all
four games, not a corner of Phase 1.

## D6 — Re:NOVA draws with `external-host` until Phase 4 (accepted, 2026-11-25; superseded by D9)

With the front end's `double-buffer` memory mapping the player character
is drawn black (the community's most reported bug, reproduced);
`external-host` draws it right. Re:NOVA's own setting
(`[display] memory_mapping`) defaults to `external-host`; every other game
keeps `double-buffer`. Phase 4 looks for the fix that makes `double-buffer`
right (and checks casts, which the community says `external-host` breaks).

## D7 — The setup downloads the English patch from Arks-Layer (accepted, 2026-11-25; amends D2)

SynthSy of Arks-Layer (the English patch's translator) told the owner on
2026-11-25 that the port may redistribute the patch as long as Arks-Layer
is credited with a link to https://github.com/Arks-Layer/PSNovaTranslations
or https://arks-layer.com/. The owner chose the least redistribution that
still makes installing easy: **the setup downloads the current patch from
arks-layer.com during the install**, shows the credit and the link, and
lets the player give their own copy instead or play without it. Nothing of
Arks-Layer's is committed to this repository or put in a release: D2's
rule for the repository stands. Arks-Layer stays credited first in the
README and release notes.

**Why:** players always get Arks-Layer's latest build (it changes:
v1.0.1 was republished on 2026-11-14), Re:NOVA needn't re-release for a
new patch, and nothing of theirs is hosted by us.

## D8 — A new pipeline is waited for, briefly (2026-11-25)

**Context:** the shared front end compiles a pipeline seen for the first
time in the background and skips its draws meanwhile (ss-delta's
choice). In Nova, a story game whose cutscenes are mostly seen once, that
showed as characters missing until a camera cut (the owner's first
play-through), and as the opening's cold-sleep pods missing for ~2 s
with an empty cache.

**Decision:** Nova's profile sets `pipeline_wait_ms = 250`, the fork's
existing per-game option (vekta-mercenary uses it): a draw waits for its
pipeline, from a budget that refills at a quarter of the time passing, and
is skipped as before once the budget is spent. With an empty cache the
opening waited 120 ms in all, 54 ms at most in one frame, and drew what a
warm cache draws.

**Rejected:** background compilation alone (the pop-in); waiting without
a limit (a load's burst of new pipelines would freeze the picture).
Changing the default for every game: ss-delta and utakata keep theirs.

## D9 — Re:NOVA defaults to `double-buffer` (2026-11-27; supersedes D6)

Immediate surface sync now copies GPU results into guest memory under
`double-buffer`. The Cast composite also uses the correct texture loads
and texture-buffer indices. The creator and representative field tests
at 1× and 2× support using `double-buffer` as the default. The late-area
bloom discrepancy was in shader translation and reproduced across the
two mappings. See `02-baseline.md` for the reference comparisons.

An explicit `[display] memory_mapping` choice in an existing INI takes
precedence over the new default.

## D10 — RecompLauncher integration follows the first public release (accepted, 2026-11-28)

Schedule RecompLauncher integration and `recomplauncher.json` after
Re:NOVA's first public release. The first release uses the standalone
setup planned in Phase 8. Phase 5 settings verification uses
`re-nova.ini`.

The desktop packager copies `assets/recomplauncher.json` to the release
root. Keep the source under `assets/` because the shared workflow stamps
root manifests with `prepare.version`, which the [launcher schema](https://recomplauncher.com/schema/recomplauncher.json)
rejects. The frontend passes dump inputs to setup. Optional translation
files travel through `prepare.env` because only the Python installer
parses the translation flags.

