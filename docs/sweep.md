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
python -I tools/sweep-save.py build/input/sharon build/fixtures/crew --step 3000010 --energy 5000000 --hunter-level 60 --quest 20010:4 --quest 20020:4 --quest 20030:4 --quest 20040:4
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
The first postgame and LAN runs used the superseded flag offset.
Their field observations stand, but they do not establish which flags
unlocked content. The commands here use the corrected story table.

### Grand Act I

Start at 3000010 and let the game initialize Grand Act I. At 3000030
walk into the ship doorway and wait for the destination menu. Choose
Cold Sleep Chamber and follow the tutorial to 3000042. At the counter,
defrost all four section leaders and confirm the automatic save.
The game awarded five Scape Dolls. Save at 3000045 and take the door to
the Bridge. The next briefing returned the Hunter to base at 3200010.
Talk to Sharon and spend 5,000 Gran Energy on research at the lab.
The Pile and Buster tutorial played, the Pile was awarded and the save
retained 4,995,000 Gran Energy. Crew Assignment was still disabled.
No further edits were made between the chapter card and this save.

## Windows and Android LAN

Use the field resave for the host and a separate named guest save from
the earlier LAN clear. Both must have unlocked the Multiplayer Room.
Match the following edits on the two copies. For the guest also add
`--quest 20010:4 --quest 20510 --quest 20520` if missing.

| Test | Options | Result at 30 FPS |
| --- | --- | --- |
| Middle | `--step 3200010 --quest 35010 --quest 40010 --flag 524 --flag 404 --flag 687 --energy 5000000` | Both level 60 characters entered Vindication of New Weapons on Normal, saw the Ring Field tutorial and moved and attacked in Steel Wastelands. |
| Late | `--step 9090090 --flag 524 --flag 523 --flag 501 --hunter-level 150 --quest 90030:3:vh --quest 90040:3:vh` | Both level 150 characters entered Large Spire Reaching the Heavens on Hard. Both targeted the same level 55 enemy and the guest saw the host's attack. |

The Windows host used Arks-Layer v1.1.0 and the Android debug guest
used v1.0.1. Both players entered the Quest Gate, the host chose Start
Quest and the guest confirmed Depart. Stop at field combat for these
checks. The [earlier LAN test](02-baseline.md#windows-and-android-lan-2026-12-13)
covered a quest clear.
Neither Windows run reported escapes or native-to-JIT calls. All four
guest save files matched the original backup after restoration.
Gran Energy Rush was unavailable to this group. Only the host had
add-ons installed. This did not test a party with matching DLC.
