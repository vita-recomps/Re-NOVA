# Installing Re:NOVA

Re:NOVA runs **Phantasy Star Nova** (`PCSG00351`, update 1.05) natively on
Windows x64, Linux x86-64, macOS on Apple Silicon and Android arm64. The downloads contain no game files, no
firmware, no Arks-Layer translation files and no code derived from the game:
the first launch builds the game on your computer or device from **your own
dump** of it.

## Contents

* [What you need](#what-you-need)
* [Windows](#windows)
* [Linux and Steam Deck](#linux-and-steam-deck)
* [macOS](#macos)
* [Android](#android)
* [English translation (Arks-Layer)](#english-translation-arks-layer)
* [Controls and settings](#controls-and-settings)
* [Saves](#saves)
* [Ad Hoc multiplayer](#ad-hoc-multiplayer)
* [Updating](#updating)
* [Reporting a problem](#reporting-a-problem)

## What you need

| | |
|---|---|
| Windows | Windows 10 or 11, x64, a GPU with Vulkan |
| Linux | x86-64, glibc 2.30 or newer, Vulkan and a writable installation folder |
| macOS | Apple Silicon, macOS 13.3 or newer |
| Android | Android 9 or newer, 64-bit ARM, Vulkan 1.1 |
| Game | Your own dump of Phantasy Star Nova (**PCSG00351**) with **update 1.05** (and any optional add-ons) |
| English patch (optional) | [Arks-Layer's English translation](https://arks-layer.com/nova.html) (patch ZIP/CPK and optional hard-subbed cutscene CPK) |
| Firmware | PS Vita firmware (`PSVUPDAT.PUP` and `PSP2UPDAT.PUP`), downloaded from Sony during setup unless supplied offline |

Supported dump layouts:

* A combined `.zip` or folder containing `app/PCSG00351/` and
  `patch/PCSG00351/` (NoNpDrm dumps also need their licence files).
* Separate folders or archives for the base game, update 1.05 and optional
  add-ons.

## RecompLauncher

Starting with v0.2.1, the Windows, Linux and macOS archives include
`recomplauncher.json` at the top of the game folder. You can import the
folder locally without a catalog listing. Standalone setup still works.
On Android, RecompLauncher opens the installed APK. Follow the
[Android instructions](#android) inside Re:NOVA.

1. Extract the complete package to a writable folder. In RecompLauncher
   (0.95.0-beta.2), open **Library → Bring Your Recomps** and pick the
   folder containing the manifest. For a local build, choose **Choose
   Project → Keep untracked → Save**, then add the game. This leaves
   updates under your control.
2. Select **Phantasy Star Nova (Re:NOVA) → Play** to open Easy Setup.
   On Steam Deck in Desktop Mode, press Ctrl+- twice if the input rows
   are hard to see. Ctrl+0 restores the default zoom.
3. Choose your dump and press **Next**. The launcher can unpack a ZIP
   beside the original, so allow space for another copy. Under **Add-ons**,
   select update 1.05 if your dump doesn't include it.
4. For English, select the patch ZIP from
   [Arks-Layer](https://arks-layer.com/nova.html) and optionally the
   cutscene CPK from the same page. Leave both blank to use the dump as
   supplied. For automatic English downloads, use standalone setup.
5. Select **Set Up** and wait for compilation to finish. Keep the game
   folder in place so the launcher can find the compiled modules.

## Installing several add-ons on desktop

In standalone desktop setup, choose **Folder** on the **Add an add-on or
mod…** row. Put the add-on `.pkg` files and their `.rif` licences directly
in one folder. Setup matches each package to one licence by content ID,
so filenames can differ. Keep the game, update and extracted dumps separate.
If setup reports a missing or duplicate match, check the named package
and its licence before trying again.

You can also add files individually and scroll through the add-on list.
The Build button stays below the list.

## Windows

1. Extract the complete `re-nova-<version>-windows.zip` archive into a
   writable folder and run `re-nova.exe`.
2. Select your `PCSG00351` game dump and update 1.05 (as a combined ZIP or
   separate folders). Add any optional add-ons before starting the build.
3. Choose the language:
   * **English (download):** select **Download patch + movies** to fetch the
     current patch and cutscene archive directly from
     [Arks-Layer](https://arks-layer.com/nova.html).
   * **English (local):** select **Local files** and point to a patch ZIP or
     `NOVA_FileList_Vita_patch.cpk`, plus an optional
     `NOVA_FileList_Vita_movie.cpk`.
   * **Japanese:** the initial default disables all rePatch overrides while
     keeping any existing mod files on disk.
4. Setup installs the firmware and compiles the nine native modules locally.
   Keep the installed folder private — everything inside it is derived from
   your own dump.

### Offline Windows setup

Put both firmware files (`PSVUPDAT.PUP` and `PSP2UPDAT.PUP`) into an
`offline` folder next to `re-nova.exe`. Choose **Japanese** or supply
**Local files** for the English patch so setup does not need network access.
The bundled compiler works offline.

### Reopening setup and command line

* Run `re-nova.exe --install` to change the language, update the English
  patch or add add-ons later.
* Run `re-nova.exe --dump <path>` to hand a game archive straight to the
  importer.
* For automated CLI setup using the bundled Python, see
  [docs/windows.md](windows.md#testing-the-installer).

## Linux and Steam Deck

Use the Linux archive from a release that includes it (after 0.1.0).
You need Vulkan and a writable filesystem that supports executable files.

1. On Steam Deck, switch to Desktop Mode. Extract the entire
   `re-nova-<version>-linux.tar.gz` into your home folder with Ark or
   `tar -xzf re-nova-<version>-linux.tar.gz` (substitute the actual filename).
2. Open a terminal in the folder containing `setup` and run
   `./re-nova.x86_64`. Keep the Deck connected to power during setup.
3. Select your dump and update 1.05. Choose Japanese or supply the English
   patch. Setup fetches missing firmware and compiles the game locally.
   One [Deck test](02-baseline.md#linux-on-steam-deck) took about 33 minutes.
   Allow extra space during compilation beyond the 5 GiB installed folder.
   For offline use, put both firmware files in `offline/` beside the executable.
4. If setup didn't add a Steam shortcut, add `re-nova.x86_64` as a non-Steam game.
   Leave Steam's compatibility tool disabled. Use a gamepad controller layout.

To switch an existing install to English, run `./re-nova.x86_64 --install`,
leave the dump fields empty, choose **Download patch + movies** and click
**Build**. This installs the translation without recompiling the game.
Back up the entire
installation before extracting an update over it. Keep the Linux compiler
and libraries from the new archive even if you already installed on Windows.

## macOS

1. Extract the complete `re-nova-<version>-macos.zip` to a writable folder.
   Keep **Phantasy Star Nova.app** beside `setup/` and the other files.
2. Double-click the app. It is ad hoc signed and isn't notarized. If macOS
   blocks it, verify the release source and checksum before choosing
   **Open Anyway** under **System Settings → Privacy & Security**.
3. Select your dump with update 1.05. Choose Japanese, **Download patch + movies**
   or **Local files**. Click **Build**, then **Play** when compilation finishes.
   For offline setup, put both firmware files in `offline/` alongside the app
   and use Japanese or your local translation files.
4. Drag the app to the Dock for quick access. To change languages later,
   quit the game, then run `open "Phantasy Star Nova.app" --args --install`
   from the extracted folder in Terminal. Leave the dump fields empty and
   select a language option before clicking **Build**.

## Android

1. Copy your `PCSG00351` base game and update 1.05 to the device as a
   combined `.zip` with `app/PCSG00351/` and `patch/PCSG00351/` at the root.
   If setup reports an invalid header, repack the files as a **classic ZIP**
   (without ZIP64), provided they fit — ZIP64 archives failed in testing.
2. Install `re-nova-<version>-android.apk`, open **Re:NOVA**, and choose the
   ZIP in the system file picker. With an internet connection, setup
   downloads the missing firmware from Sony.
3. Keep the device charging while setup builds the nine native modules
   on-device (about 25 minutes on an AYN Thor). Leave the installed files on
   the device.

For more Android details (including developer builds), see
[docs/android.md](android.md).

## English translation (Arks-Layer)

Re:NOVA plays Phantasy Star Nova in English through
[Arks-Layer](https://github.com/Arks-Layer/PSNovaTranslations)'s rePatch
translation ([arks-layer.com/nova.html](https://arks-layer.com/nova.html)).
The patch is data-only, so switching between Japanese and English or updating
to a newer patch build does not require recompiling the native modules.

* **Desktop:** select **Download patch + movies** or **Local files** in
  setup (or re-run `re-nova.exe --install`). Toggle overrides in Settings →
  Game → Mods (rePatch), which also reports the build and archive source
  selected at launch.
* **Android:** after the game is built, select **English translation** in
  setup and choose **English patch**. Reopen the same menu to download
  **Subtitled cutscenes (optional)**, then select **Play**. To return to
  setup later, long-press the **Re:NOVA** launcher icon and choose
  **Add an add-on**, or use **Settings → Game → Manage add-ons**.
  To install local files, put the patch CPK and optional movie CPK under
  `rePatch/PCSG00351/` in a ZIP and choose **Add an add-on or mod…** in setup.

## Controls and settings

Open the in-game settings menu with **F1** (or hold **Select** on a gamepad),
or edit `re-nova.ini` next to the executable.

* **Trophies.** Open Settings → Trophies to view local progress. Use
  Up/Down to browse, L1/R1 to jump a page and Left/Right to switch between
  all, unlocked and locked trophies. Cross reveals a hidden trophy until
  you move away. Circle closes the viewer.

* **Quick exit.** Press F4 or hold both stick buttons (L3 + R3) on one
  controller for a second. In the exit prompt, Cross or Enter quits and
  discards unsaved progress. Circle or Esc resumes the game. To keep both
  stick clicks available together for PS TV controls, set
  `quick_exit_combo = none` under `[controls]` in `re-nova.ini`.
  The defaults are `quick_exit_key = F4` and
  `quick_exit_combo = leftstick+rightstick`. You can remap either shortcut
  or set it to `none`. Restart after editing.

* **Confirm button:** Circle confirms and Cross cancels by default. Open
  Settings → Game → Confirm button, or set `[game] confirm_button = cross`
  in `re-nova.ini`, then restart Re:NOVA to apply it to both the game and
  Vita dialogs. The Cross layout swaps Circle and Cross actions during
  gameplay too. The common and field button icons follow this setting.
  Illustrations in tutorial screenshots may still show the original icons.
* **Button labels** in Game lets you choose PlayStation, Xbox, Nintendo,
  keyboard or automatic prompts. Android also offers Handheld. Auto follows
  the last input device. Choose Handheld manually for built-in controls.
* **Menu language** changes the settings overlay independently of the
  English game patch. Auto uses the setup locale when supplied, then the
  system locale, with English as the fallback.
* **Cheats (experimental)** require update 1.05. Play solo and back up your
  save. All six switches in Settings → Cheats default to off and can be
  changed while playing. LAN mode disables them. Android defaults to LAN.
  - `infinite_hp` refills HP after nonlethal hits. `infinite_gp` refills
    GP after spending it.
  - `invincible` protects the player's HP. Hit reactions still apply.
    Run setup again if your game module predates player protection.
  - `one_hit_kills` lowers supported enemies to 1 HP. Any attacker can
    finish them. Scripted phases and separate boss parts may still apply.
  - `unlimited_healing_items` tops up existing Monomate, Dimate, Trimate,
    Sol, Moon and Star Atomizer stacks in your item pack to ten.
  - `max_gran_energy` sets the balance to 100,000,000.
    **Saving keeps the refilled items and energy.** Disabling these options
    stops refills. Restore a backup to recover the previous amounts.
* **Mouse camera (Windows):** press **Tab** or middle-click to capture the
  cursor and aim with the mouse; press either again or **Esc** to release it.
  Adjust sensitivity, invert vertical input, or disable mouse camera in
  Settings → Mouse.
* **Touch and PS TV mode:** with `[controls] pstv_mode = false` (the
  default), front touch regions open the main menu, toggle shoulder aim, use
  a healing item and cycle the minimap. With `[controls] pstv_mode = true`,
  **F** (L3) cycles the area map and **H** (R3) toggles free aim (rebindable
  in Settings → Controls or `[keyboard]` in `re-nova.ini`). **Right Shift**
  is Select.
* **Cutscenes:** Start skips the opening movie and Select skips the New Game
  story movie.
* **Frame rate:** keep **30 FPS** for normal play. Experimental 60 FPS is
  available in Settings → Display, but some transitions differ and dialogue
  sync still needs testing ([alpha notes](alpha.md#known-issues-and-gaps)).

## Saves

Close the game first. Run these commands from the Windows install folder.
Use a new or empty folder outside the game's `fs` for exports.

```powershell
.\re-nova.exe --export-save .\backup
.\re-nova.exe --import-save .\backup
.\re-nova.exe --player 2 --import-save .\backup.zip --slot 0
```

On Linux, use the same options with Linux paths, for example
`./re-nova.x86_64 --export-save ../backup` and
`./re-nova.x86_64 --import-save ../backup`.

Import accepts one decrypted PCSG00351 save folder or a ZIP containing
it. Encrypted CMA backups need decryption elsewhere first. A full transfer
includes system data if present. `--slot N` selects the same zero-based
slot on both sides and leaves system data alone. Other slots are retained.
The first character is slot 0. Use `--player 1` through `--player 4` to
choose a Vita user. Add `--quiet` to suppress the result dialog.

Before replacing saves, import copies the current folder to a timestamped
directory under `re-nova/save-backups` (or `re-nova/player2/save-backups`
for player 2). On Android, long-press the app icon and choose **Import a
Vita save** after the game is built.

* On Windows, saves live inside the `fs/` folder next to `re-nova.exe`. Back
  up `fs/` and `re-nova.ini` before upgrading or testing experimental
  settings.
* On Android, back up your saves before upgrading, and install the new signed
  APK over the existing app — uninstalling first can erase the game's data.
  Debug (`io.github.vitarecomps.renova.debug`) and release
  (`io.github.vitarecomps.renova`) packages have separate data folders.
* After recreating a character, check crew assignments at the Class Counter
  ([alpha notes](alpha.md#known-issues-and-gaps)).

## Ad Hoc multiplayer

After Fildia's first briefing on the Bridge, finish the following tutorials
to unlock the **Multiplayer Room** at the ship entrance. Use the Multiplayer
Counter to form or join a party (the joining player presses **Start** to
refresh the list). Once the party forms, everyone enters the **Quest Gate**:
the host chooses the quest and presses **Start Quest**, and each guest
confirms **Depart** when the quest details appear. The host sees "Other
players are not ready yet" while guests are confirming.

Use **30 FPS** on all devices during multiplayer.

* **Same PC (Windows):** set `[multiplayer] network = local` in `re-nova.ini`
  (the Windows default). Start `re-nova.exe` for player 1, then run
  `re-nova.exe --player 2`, `--player 3` or `--player 4` for additional
  players. Each copy uses its own Vita user, save and log, and needs its own
  save that can reach the Multiplayer Room. Use `re-nova-player<N>.ini` to
  override settings per player, including `[multiplayer] gamepad = 1`
  through `4`.
* **LAN:** set `[multiplayer] network = lan` on Windows and run player 1 on
  each device. Android uses LAN by default. The default `adapter` is `auto`;
  set `adapter` to pick a specific interface, or `peers` to specify host
  addresses on networks without broadcasts. A Windows host and an Android
  guest completed *Searching for Comrades* together; two Windows PCs remain
  untested.

## Updating

1. Close Re:NOVA and back up your saves (`fs/` and `re-nova.ini` on desktop).
2. **Windows:** extract the new release ZIP over your existing folder and run
   `re-nova.exe`. If the native build manifest changed, setup rebuilds the
   native modules automatically while keeping your saves and settings.
3. **Linux:** extract the new tar.gz over the existing installation and run
   `./re-nova.x86_64`. Keep the executable paths unchanged for Steam shortcuts.
4. **macOS:** back up the entire installation. Merge the new files into the
   existing folder, replacing the app and bundled tools. Keep `fs/`, settings
   and saves. Launch the updated app from that folder.
5. **Android:** install the new signed APK over the existing release app
   without uninstalling first.

## Reporting a problem

Check the [alpha notes](alpha.md#known-issues-and-gaps) first, then open an
issue on [GitHub](https://github.com/vita-recomps/Re-NOVA/issues) with:

* platform, hardware and Re:NOVA release version;
* language and Arks-Layer patch version (if used);
* FPS setting (and whether the issue persists at 30 FPS);
* quest or scene, steps to reproduce, and whether the save was edited.

Keep game files, firmware, translation files and private saves out of public
issues. Report translation-only issues to the project owner rather than
opening automated issues on Arks-Layer's repositories.
