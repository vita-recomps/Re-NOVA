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

### Ending and facilities

Copy the in-game save after research to `build/input/research`. The
following separate seed starts after the last battle. It sets the final
quest clear bit without marking the ending scripts complete.

```powershell
python -I tools/sweep-save.py build/input/research build/fixtures/ending --step 9090090 --hunter-level 150 --energy 5000000 --quest 90030:3:vh --quest 90040:3:vh --quest 35010:4 --quest 35020:4 --quest 40010:4 --quest 70030 --quest 75100 --quest 90020 --flag 501 --flag 521 --flag 404 --flag 686 --flag 687 --flag 690 --flag 691 --flag 685 --flag 688 --flag 689 --flag 400 --flag 401 --flag 402 --flag 403 --flag 407 --flag 410 --flag 411 --flag 412 --flag 244 --flag 245 --flag 246 --flag 247 --flag 241 --flag 1330 --flag 1331 --flag 1332
```

The ending sequence reached the credits, epilogue and postgame welcome
panel. Some scenes were skipped. An in-game save at the base retained
9090090 and had cleared bit 521. This run began separately from the
Raven combat test.

After talking to Sharon, the lab offered facility development and
placement. Developed a level 1 Class Counter and Search Team HQ for
500 Gran Energy each. Placed and moved the Class Counter on the middle
level (5/100 cost). The HQ remained in storage. At the counter the
Hunter switched to Ranger, Force and Buster. Equipped the Pile in slot
one and saved with 209 HP and 4,999,000 Gran Energy. Both the Grand Act I
and ending runs logged zero escapes and zero native-to-JIT calls.

### Weapon Shop

Starting from that Buster save, use the following two copies. Save in
game after placing the shop and use that resave as the second input.

```powershell
python -I tools/sweep-save.py build/input/buster build/fixtures/lab --flag 320 --flag 342 --flag 405 --flag 406 --flag 408 --flag 409 --flag 1151 --flag 1152 --flag 1153 --flag 1154 --flag 1155 --flag 1156 --flag 1157 --flag 1158 --flag 730 --flag 731 --flag 732 --flag 733 --flag 734 --flag 735 --flag 736
python -I tools/sweep-save.py build/input/shop build/fixtures/extension --flag 1910 --flag 1883 --flag 1919 --flag 1907 --flag 1877 --flag 1913 --flag 328 --flag 2702
```

Sort the lab development list by rank. A level 4 Weapon Shop cost
5,000 Gran Energy. On the middle level an apparently empty area
highlighted an existing facility when selected. Put it away before
placing the shop. The placement cost rose from 5 to 11 out of 100.
Crew Assignment was still disabled. After restarting on the second
copy, Yomi and the shop were present. The terminal showed the weapon
extension tutorial and the Sword recipe correctly blocked creation
with missing materials. Both sessions logged zero escapes and zero
native-to-JIT calls.

### Crafting and extension

The live test added 696 different material stacks of 20 to storage
on the extension copy. To reproduce just the three stacks consumed,
use the following smaller fixture. It assumes two Darker Cores in the
pack and a Sword available as the base. The smaller fixture has been
generated separately. The live results below used the larger one.

```powershell
python -I tools/sweep-save.py build/fixtures/extension build/fixtures/sword --material 101:2 --material 205:2 --material 214:2
```

Each `--material INDEX:COUNT` adds a new stack in storage. Use a known
type 3, category 3 index from the matching game version. The tool checks
the field range and refuses existing storage stacks, but cannot check
the game's item list. Counts range from 1 to 99.

1. Choose Create Weapons (Storage), Sword and the Tech I core. Create
   another Sword in the pack with the remaining core.
2. Extend the original Sword with the second crafted Sword. The game
   quoted two White Tickets. The donor disappeared and the base showed
   one star. Displayed attack remained 110.
3. Save, close the game and restart without further edits. Send to
   Storage showed the extended Sword in the pack (20/200). Withdraw
   From Storage showed the Tech I Sword (698/2000). Comparing records
   by UID confirmed that both cores were gone and stacks 101, 205 and
   214 had each fallen from 20 to 18.

### Crew assignment and recreation

From the ship doorway select Cold Sleep Chamber. Interact with the
counter itself. Defrosting one Generalist for 100 Gran Energy yielded
Yodiz, a level 152 Ranger, in this run. Crew Assignment became usable.
Assigned Yodiz to the first Class Counter slot and verified the facility
name in the crew details. No trait bonus was established.

At the same counter, Recreate Character changed the Buster into a male
Newman Hunter. Changed the preset costume, retained the name and
confirmed the save. Reopening and cancelling the editor left the new
outfit visible at level 150 with 2,793 HP. The save retained step
9090090, 18 quest records and 4,993,900 Gran Energy. The crafting and
crew sessions both closed with zero escapes and zero native-to-JIT calls.
The Japanese restart on this unchanged save showed the new appearance
and 2,793 HP. Yodiz remained in the roster but **the Class Counter
slot was empty**. The first run combined assignment, recreation and
a language switch. It does not isolate a cause.

On that Japanese reload, reassigned Yodiz, left the counter and saved
manually without opening the editor. Reopening the counter in the same
session showed Yodiz assigned. The manual save contained crew ID 54529
at `0x3D52E`, where the post-recreation save had zero. The earlier
save instead had that ID at `0x3E208`. These offsets describe this
layout only. After a full restart in Japanese, the manual save still
showed Yodiz at level 152 in Class Counter slot one. Normal assignment
therefore persisted on this fixture. Repeat recreation with a natural
save and Vita3K before attributing the earlier difference to the port.

### Upstream crew comparison, December 15

Used an isolated Vita3K installation with the same manual save,
PCSG00351 1.05 and Arks-Layer v1.0.1. Upstream 4152 stopped during
boot as in the [original baseline](02-baseline.md). Upstream 4626
(`a674ce602`) reached Continue, then exited with a read violation at
`0x468000000` during loading. This happened with Vulkan and again with
OpenGL, high accuracy and the add-ons present. A natural level 5 save
also hit the same failure on 4626 Vulkan. The reference never reached
the counter. This does not establish a cause for the unassigned slot.

### Japanese reload and DLC

Restart with `--set game.repatch=false` on a copy of the Buster save.
The Japanese base showed the equipped Pile, 209 HP and the deployed
counter in the distance. Enter the Quest Gate, choose Quests and go
one tab left from Base to Additional Quests. The list included challenge
entries missing in the earlier [add-on checks](02-baseline.md).

* Ancient City Time Attack (archive 27) offered four level 150 presets.
  Ranger entered the field with 3,215 HP. Twin machineguns dealt damage
  and built a four-hit chain against a level 120 target. Rifle fire was
  inconclusive. A Scape Doll revived the Ranger, then a later return
  restored the level 1 Buster and Pile at base.
* Steel Wasteland Point Attack (archive 28) started as Force with 2,958
  HP. The timer, score, rod animation, enemy targeting, incapacitation
  and revival worked. Neither challenge was cleared. The other challenge
  entries and paid story episodes still need launch checks.
* The Japanese session logged zero escapes and zero native-to-JIT calls.
  Force encounter samples dropped to 19–40 FPS with hitches over 100 ms.
  During the return to base, four concurrent .NET processes accounted
  for about nine cores. Immediate presentation was still active.

### Force retest

Repeated Steel Wasteland Point Attack from the same Buster checkpoint
with the Japanese level 150 Force preset. On the Radeon 760M the runtime
reported FifoRelaxed presentation with VSync on. Five short input sequences
covered the approach, level 120 enemies, rod attacks, incapacitation and
revival. Of 54 irregular window-title readings, 38 were 60 FPS and 16
were 59 FPS. No hitch over 100 ms was logged during the encounter.
Re:NOVA averaged 0.71–0.83 CPU cores per sequence. No other measured
process averaged more than 0.1 core individually. The session ended with
zero escapes and zero native-to-JIT calls. The previously observed
slowdown did not recur. Both background load and presentation mode
changed, so the cause remains unconfirmed.

### Class and weapon checks, December 15

Start with the in-game save after manually reassigning Yodiz. Make
one copy per class, replacing `hunter` in both arguments with
`ranger`, `force` or `buster` for the other three runs.

```powershell
python -I tools/sweep-save.py build/input/assigned build/fixtures/hunter --training-kit hunter
```

The option sets the active class and all four levels to 150, leaves
EXP alone and adds missing basic weapons to the pack. Equip them in
game. From the Base tab select Halo Training on Normal. Enter solo
and use the equipment menu and quick palette to switch weapons.

| Class | Observation against the training Agrios |
| --- | --- |
| Hunter | Sword, Partizan and Knuckle showed damage. Double Saber showed a chain. Deployed a Halo platform and attacked at height. |
| Ranger | Rifle fire registered a three-hit chain and twin machineguns reached seven hits. |
| Force | Equipped Rod, Talis and Wand and exercised their attacks. Hits were inconclusive. |
| Buster | Pile attacks registered damage and a two-hit chain. |

These are action checks. No training clear or natural equipment unlock
is credited. All four Windows runs logged zero NativeCPU escapes and
zero native-to-JIT calls.

### Two-hour field test, December 14–15, 2026

Used the manually assigned Newman Hunter save above with Arks-Layer
v1.1.0, experimental 60 FPS, 1× Vulkan and in-game audio at 10.
Selected Limit of Tolerance in Flame Highlands 2 on Hard. The party
screen and field showed a solo Hunter. After engaging level 50 Kopa
Yeden, ran the following from the project root with the game open.

```powershell
python -X utf8 -I tools/field-session.py build/m4/sweep --duration 7260 --target 60 --chunk 10 --shot-every 30 --out build/m4/soak1
```

* The game stayed in the field through 704 movement, camera, attack
  and jump sequences. All 242 scene captures differed. Spot checks
  throughout showed the same area and quest HUD. The Hunter finished
  with 2,582 of 2,793 HP. This tests sustained input and rendering in
  one area. It does not cover continuous enemy combat or a quest clear.
* 10,163 irregular window-title readings over 7,263.7 seconds averaged
  59.68 FPS. Median 60, minimum 56, slowest ten-second window 59.1,
  largest sampling gap 3.3 seconds. Each half-hour averaged about
  59.7 FPS. The runtime logged a 339 ms hitch during field entry before
  measurement and none over 100 ms during the loop. Normal shutdown
  reported zero escapes and zero native-to-JIT calls.
* The Windows audio session meter for the game returned nonzero peaks
  on all 70,269 readings across 7,070 seconds. This checks for sustained
  silence in the sampled interval. Short glitches, audible distortion
  and dialogue timing remain unverified.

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
