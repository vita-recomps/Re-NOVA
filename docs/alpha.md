# Re:NOVA alpha

Thank you to [Arks-Layer](https://arks-layer.com/nova.html) for the English translation and the tools that made it possible, to the Vita3K team for the runtime, and to the SuperNova contributors for documenting the save format.

This alpha is for players who want to test **Phantasy Star Nova** on Windows x64, Linux x86-64, Apple Silicon Macs or Android arm64. You need your own PCSG00351 dump with update 1.05. No package includes the game, firmware or translation. **Back up your saves before testing.**

* **Windows** — Extract the complete ZIP into a writable folder and run `re-nova.exe`. Setup offers Japanese, local English files or a direct download from Arks-Layer.
* **Linux and Steam Deck** — Extract the complete Linux tar.gz into a writable folder and run `./re-nova.x86_64`. Use Desktop Mode for setup on Deck. Leave Proton disabled.
* **macOS 13.3+ on Apple Silicon** — Extract the complete ZIP and open **Phantasy Star Nova.app**. Keep the app and its supporting files together. See the [Mac instructions](https://github.com/vita-recomps/Re-NOVA/blob/main/docs/INSTALLING.md#macos) for first launch.
* **Android** — Install the APK and select your game and update in the file picker. Use a classic ZIP if a ZIP64 archive fails to open. Keep the device charging during the first build.
* **LAN** — Use 30 FPS on both devices. Unlock the Multiplayer Room on each save and join the same party. Each guest must confirm Depart after the host starts the quest.

## What we tested

On Steam Deck in Desktop Mode, a fresh Japanese install took about 33 minutes.
A copied, edited save loaded and reached the postgame base. A short movement
test averaged 29.9 FPS there. Gaming Mode and physical controls still need testing.

On an M5 MacBook Air, setup downloaded the English patch and movies, then
compiled all nine native modules. A level 5 save loaded and a short movement
test averaged 29.9 FPS at the base. Older Macs and macOS versions remain untested.

We played the opening on Windows, then used edited saves to sample later quests, bosses, the ending, all four classes, crafting, upgrades, facilities and crew assignments. Windows and Android completed an early quest together over LAN and reached combat in two later quests. The multiplayer runs used an Android debug build. The signed Android upgrade kept a level 5 save playable in Japanese and English. The Windows upgrade retained the saves and settings.

## Known issues and gaps

* Keep **30 FPS** for normal play. Experimental 60 FPS averaged 59.68 over two hours in one Windows field. Some transitions differ, and dialogue sync still needs a listening test.
* Check the Class Counter after recreating a character. A crew slot was empty in one edited save after recreation and a language change. A separate assignment survived a normal save and restart.
* One Force encounter dropped to 19–40 FPS. Repeating the encounter on an idle PC gave 59–60 FPS. The cause remains unclear.
* Some update notices have English headings and Japanese body text.
* We haven't finished a continuous campaign, checked every side quest or verified the paid story episodes. Four-player LAN across multiple computers also needs testing.

When reporting a problem, include the platform, hardware, release, language and patch version, FPS setting, quest or scene, and steps to reproduce it. Mention any save edits and whether the issue persists at 30 FPS. Keep game files, firmware, translation files and private saves out of public issues.
