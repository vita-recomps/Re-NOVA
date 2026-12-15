# Re:NOVA

A Windows and Android port of **Phantasy Star Nova** (PS Vita, 2014, Japan only), built the
same way as its siblings [ss-delta](https://github.com/vita-recomps/ss-delta)
(Soul Sacrifice Delta) and [utakata](https://github.com/vita-recomps/utakata)
(Shinobido 2): the game's own code is recompiled ahead
of time to native code and runs inside a fork of the Vita3K emulator, in a
single-game executable on Windows or a standalone app on Android.

**Status** — Preparing the first public alpha. A Windows host and an
Android debug client cleared an early quest over LAN. The Windows
[compatibility sweep](docs/sweep.md) used edited saves to sample later
areas, bosses and the ending. A continuous campaign remains unverified.
See the [roadmap](docs/03-plan.md) and [baseline results](docs/02-baseline.md).

**Before playing** — Back up your saves before upgrading. Keep 30 FPS
for normal play. Experimental 60 FPS passed a two-hour Windows field
test, but some scene transitions differ and audio sync needs further
testing. After recreating a character, check crew assignments. One
edited save had an empty Class Counter slot after recreation and a
language change. A manual reassignment survived restart.

The [Android arm64 build](docs/android.md) compiles your copy of update
1.05 on the device. The first build took about 25 minutes on a Thor.
The signed upgrade retained the level 5 test save. If the picker rejects
a ZIP64 archive, try a classic ZIP. See the [alpha notes](docs/alpha.md)
for tested features and reporting instructions.

## Windows setup

Extract the complete Windows ZIP into a writable folder and run
`re-nova.exe`. Select your own PCSG00351 game dump and update 1.05.
Setup can import a combined ZIP or separate folders. Add any optional
add-ons before starting the build. Keep the installed folder private.

* **English** — Select **Download patch + movies** to get the current
  translation directly from [Arks-Layer](https://arks-layer.com/nova.html),
  or choose **Local files** for a patch ZIP or CPK and optional cutscene CPK.
* **Japanese** — The initial default disables all rePatch overrides.
  Existing mod files stay on disk.
* **Offline** — Put both firmware files (`PSVUPDAT.PUP` and
  `PSP2UPDAT.PUP`) in an `offline` folder next to the executable. Choose
  Japanese or provide local English files. Setup downloads missing
  firmware from Sony.

Run `re-nova.exe --install` to change the language or add content later.
Before updating, close the game and back up `fs` and `re-nova.ini`.
Extract the new package into the same folder and run the executable again.
See the [Windows build and test guide](docs/windows.md) for developer steps.

## Confirm button

Open Re:NOVA Settings → Game → Confirm button, or set
`[game] confirm_button = cross` in `re-nova.ini`. Circle is the default.
Restart Re:NOVA to apply the change to both the game and Vita dialogs.
Cross requires the rebuilt 1.05 eboot module.
The Cross layout swaps Circle and Cross actions during gameplay too.
In-game button prompts still show the original icons.

## Mouse camera

Press Tab or middle-click to capture the cursor and aim with the mouse.
Press either again or press Esc to release it. Use Settings → Mouse to
adjust sensitivity, invert vertical input, or turn the mouse camera off.
With `[controls] pstv_mode = true` in `re-nova.ini`, **F** (L3) cycles the
area map and **H** (R3) toggles free aim. The corresponding controller
buttons do the same. Change the keys in Settings → Controls or under
`[keyboard]` in `re-nova.ini`.

## Ad hoc multiplayer

After Fildia's first briefing on the Bridge, finish the following
tutorials to unlock the Multiplayer Room at the ship entrance. Use its
Multiplayer Counter to form or join a party. The joining player presses
Start to refresh the list. Once the party forms, everyone enters the
Quest Gate. The host chooses the quest and presses Start Quest, and each
guest confirms Depart when the quest details appear. The host sees
“Other players are not ready yet” while guests are confirming.

* **Same PC.** Set `[multiplayer] network = local` in `re-nova.ini`. This
  is the Windows default. Start `re-nova.exe` for player 1, then use
  `re-nova.exe --player 2`, `--player 3` or `--player 4` for additional
  players. Each copy uses its own Vita user, save and log. Each additional
  player needs a save of their own that can reach the Multiplayer Room.
  Use `re-nova-player<N>.ini` to override settings for that copy, including
  `[multiplayer] gamepad = 1` through `4` to assign a controller.
* **LAN.** A Windows host and an Android guest completed Searching for
  Comrades together. Two Windows PCs remain untested. Set
  `[multiplayer] network = lan` on Windows and use player 1 on each
  device. Android uses LAN by default. The default adapter is `auto`.
  Set `adapter` to select a
  network interface or `peers` to provide host addresses on a network
  without broadcasts.

## Credits

* **[Arks-Layer](https://github.com/Arks-Layer/PSNovaTranslations)**: the
  English translation of Phantasy Star Nova, and the groundwork (the file
  formats, the tools for reading, extracting and applying the game's text)
  that made translating the game possible. Re:NOVA plays the game in
  English through their patch, which players download from
  [arks-layer.com](https://arks-layer.com/nova.html) themselves. Nothing of
  Arks-Layer's is included in or distributed with this project, and this
  project's licence does not cover their work.
* The Vita3K project, on which the runtime is built.
* cearp and the SuperNova contributors, whose save editor documents the
  game's save format.

## What you need

Your own decrypted dump of Phantasy Star Nova (PCSG00351) with update 1.05,
and, to play in English, Arks-Layer's English patch. This project contains
no game data.
