# Public alpha compatibility sweep

Use the 1.05 slot 1 directory from a private test install. Keep a backup
outside the test tree. Each command creates a new directory containing
only the character, system file and two slot descriptors. Never distribute
these files. Close the game before swapping a test slot and keep in-game
resaves separate from the seed. Compare a suspected failure with a
natural save and with Vita3K.

## Replaying the checkpoints

The examples assume a copy of the [level 60 field resave](02-baseline.md#public-alpha-sweep-under-windows-rdp)
at `build/input/field` and the natural level 5 save after Sharon at
`build/input/sharon`. File names are relative to the repository root.

```powershell
python -I tools/sweep-save.py build/input/field build/fixtures/bridge --step 6030060
python -I tools/sweep-save.py build/input/field build/fixtures/final --step 9040010 --hunter-level 150 --energy 5000000 --quest 90030:3:vh --quest 90040:3:vh
python -I tools/sweep-save.py build/input/field build/fixtures/post --step 9090090 --hunter-level 150 --energy 5000000 --quest 90030:3:vh --quest 90040:3:vh --flag 501 --flag 521 --flag 404 --flag 686 --flag 687 --flag 690 --flag 691
python -I tools/sweep-save.py build/input/sharon build/fixtures/crew --step 3000030 --energy 5000000 --hunter-level 60 --flag 685 --flag 687 --flag 688 --flag 689 --flag 226 --quest 20010:4 --quest 20020:4 --quest 20030:4 --quest 20040:4
```

`--quest ID` adds a missing entry and preserves any existing ranks.
`--quest ID:RANK:DIFFICULTY` changes one three-bit rank. Use 0 for
uncleared, 1–4 for C through S and `normal`, `hard`, `vh`, `sh` or `ex`
for the difficulty. Normal is the default. Each `--flag` sets one bit.
The [save layout](01-research.md#save-format-savedata0bin) describes
the fields. A Hunter level edit leaves EXP and equipment untouched.
The tool does not infer a consistent quest history, companions or
facility placement. In particular the final fixture seeds both Very Hard
results so that Normal can be selected. Never count them as earned clears.

## Windows results, December 14, 2026

Vita3K fork `6ac76a0b2`, NativeCPU, 1× Vulkan, experimental 60 FPS,
Arks-Layer v1.1.0, muted. All runs used the isolated Windows setup.

| Input | Observation | Remaining coverage |
| --- | --- | --- |
| Bridge | The evacuation dialogue led into the subtitled movie and back to an in-engine scene. Grand Act II appeared, Sharon called at the base and an in-game save recorded 7010020. | Some dialogue was skipped. Audio sync remains open. |
| Final | Nova Interior offered The Promised Time on three difficulties. On Normal, Lutina joined the Hunter. The corridor led into the opening scene, the Gigantes encounter, Rave Hufte, Rave Geist and the elevated rings. | Stopped in the arena. No clear credited. |
| Post | Loaded the level 150 Hunter with 5,000,000 Gran Energy. Entered the Bridge. | A populated base and all postgame quests remain unverified. |

These three sessions reported zero NativeCPU escapes and zero native-to-JIT calls.
