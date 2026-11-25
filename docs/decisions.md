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

**Hypothesis to confirm in Phase 2:** the patch is data only (no code), so
a newer patch never needs a rebuild of the recompiled modules.

## D4 — Names (accepted, 2026-11-24)

Title **Re:NOVA**; project id and repository `re-nova`; executable
`re-nova.exe`. Chosen by the owner.
