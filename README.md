<div align="center">

<img src="docs/assets/banner.svg" alt="Re:NOVA: Phantasy Star Nova, recompiled to native code" width="100%">

**A native port of Phantasy Star Nova (PS Vita) to Windows, Linux, macOS and Android, by static recompilation.**

[![Release](https://img.shields.io/github/v/release/vita-recomps/Re-NOVA?include_prereleases&style=flat-square&label=release)](https://github.com/vita-recomps/Re-NOVA/releases)
[![Downloads](https://img.shields.io/github/downloads/vita-recomps/Re-NOVA/total?style=flat-square)](https://github.com/vita-recomps/Re-NOVA/releases)
[![Licence](https://img.shields.io/badge/licence-MITNC--1.0%20%C2%B7%20Vita3K%20fork%20GPL--2.0-blue?style=flat-square)](#licence)
[![Issues](https://img.shields.io/github/issues/vita-recomps/Re-NOVA?style=flat-square)](https://github.com/vita-recomps/Re-NOVA/issues)

![Windows x64](https://img.shields.io/badge/Windows-x64-0078D6?style=flat-square&logo=windows&logoColor=white)
![Linux x86-64](https://img.shields.io/badge/Linux-x86--64-FCC624?style=flat-square&logo=linux&logoColor=black)
![macOS Apple Silicon](https://img.shields.io/badge/macOS-Apple%20Silicon-000000?style=flat-square&logo=apple&logoColor=white)
![Android arm64](https://img.shields.io/badge/Android-arm64-3DDC84?style=flat-square&logo=android&logoColor=white)
![Vulkan](https://img.shields.io/badge/Vulkan-AC162C?style=flat-square&logo=vulkan&logoColor=white)
[![Ad Hoc: 1–4 players](https://img.shields.io/badge/Ad%20Hoc-1%E2%80%934%20players-5865F2?style=flat-square)](docs/INSTALLING.md#ad-hoc-multiplayer)

<a href="https://recomplauncher.com/game/re-nova"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>

**[Download the latest release](https://github.com/vita-recomps/Re-NOVA/releases)** ·
[Installation guide](docs/INSTALLING.md) ·
[Build from source](docs/BUILDING.md) ·
[Compatibility sweep](docs/sweep.md) ·
[Alpha notes](docs/alpha.md) ·
[Report an issue](https://github.com/vita-recomps/Re-NOVA/issues)

</div>

## About

Re:NOVA runs **Phantasy Star Nova** (PS Vita, 2014, Japan-only `PCSG00351`,
update 1.05) natively, in Japanese or in English through
[Arks-Layer](https://arks-layer.com/nova.html)'s fan translation. Built the
same way as its siblings
[ss-delta](https://github.com/vita-recomps/ss-delta) (Soul Sacrifice Delta)
and [utakata](https://github.com/vita-recomps/utakata) (Shinobido 2: Revenge
of Zen), the game's code and the firmware modules it loads are recompiled
ahead of time to C++ and run natively inside a fork of Vita3K, in a
single-game executable on Windows or Linux, or a standalone app on macOS or Android.

> This repository and its releases contain *no* game data, *no* firmware,
> *no* Arks-Layer translation files and *no* code derived from the game. You
> bring your own dump; everything game-derived is generated on your computer
> or device from it. See [D2](docs/decisions.md) and [D7](docs/decisions.md).

## Status

The [0.2.1 alpha](CHANGELOG.md) targets four platforms. After setup,
the game runs on native code without a JIT.

[RecompLauncher setup](docs/INSTALLING.md#recomplauncher) is available
in the desktop archives. Android uses the signed APK and in-app setup.

* **Windows** 10 or 11, x64 (Vulkan). The opening campaign through level 5
  was played natively; the [compatibility sweep](docs/sweep.md) used edited
  saves to sample later story chapters, biomes, bosses, the ending, all four
  classes, crafting, upgrades, facilities, crew assignments and Japanese DLC
  quests.
* **Linux x86-64** with Vulkan, including Steam Deck. Use Desktop Mode
  for the first build. The [Deck test](docs/02-baseline.md#linux-on-steam-deck)
  covered installation, the English patch, save loading and movement.
* **macOS 13.3 or later** on Apple Silicon. The [M5 test](docs/02-baseline.md#macos-on-apple-silicon)
  covered the app icon, English setup and a level 5 save.
* **Android** 9 or newer on 64-bit ARM with Vulkan 1.1. The standalone APK
  compiles your copy of update 1.05 on the device itself (about 25 minutes on
  an AYN Thor; [android](docs/android.md)).
* **Ad Hoc multiplayer.** Up to four players on one Windows PC, and cross-play
  over LAN between a Windows host and an Android guest (cleared *Searching
  for Comrades* and reached combat in midgame and late-game quests). Two
  Windows PCs remain untested.

**Before playing:** back up your saves before upgrading. Keep **30 FPS** for
normal play — experimental 60 FPS averaged 59.68 FPS over a two-hour Windows
field test, but some scene transitions differ and dialogue sync still needs a
listening test. After recreating a character, check crew assignments at the
Class Counter. A continuous start-to-finish campaign remains unverified. See
the [alpha notes](docs/alpha.md), [roadmap](docs/03-plan.md) and
[baseline results](docs/02-baseline.md).

## Features

Compared with running the game in Vita3K:

* **Native code.** The 1.05 eboot, bundled modules and firmware modules it
  loads (nine modules in total) are recompiled ahead of time to C++ and run
  natively without a JIT. Each module is verified against memory before its
  native code runs.
* **Rendering fixes.** Defaults to `double-buffer` memory mapping with
  immediate surface sync and the Cast composite fix ([D9](docs/decisions.md)),
  and briefly waits for new pipelines (`pipeline_wait_ms = 250`,
  [D8](docs/decisions.md)) to avoid character and cutscene pop-in.
* **Arks-Layer English translation setup.** Windows setup can download the
  current English patch and optional hard-subbed cutscenes directly from
  [Arks-Layer](https://arks-layer.com/nova.html) during install, use local
  patch files, or keep the default Japanese install ([D7](docs/decisions.md)).
  Android setup offers both downloads under **English translation**.
* **Ad Hoc multiplayer without a Vita.** Play 1–4 players on one Windows PC
  (`--player 2` through `--player 4`, each with its own Vita user, saves,
  log and gamepad) or over a LAN between Windows and Android.
* **Confirm button swap.** Circle confirms and Cross cancels by default, as
  on the Japanese Vita release. Switch to Cross in Settings → Game → Confirm
  button (or `[game] confirm_button = cross` in `re-nova.ini`) and restart
  to apply it to both the game and Vita dialogs.
* **Mouse camera and controls.** Press Tab or middle-click to capture the
  cursor and aim with the mouse; press either again or Esc to release it.
  With PS TV mode off (the default), front touch opens the main menu, toggles
  shoulder aim, uses a healing item and cycles the minimap; with
  `[controls] pstv_mode = true`, **F** (L3) cycles the area map and **H**
  (R3) toggles free aim.
* **In-game settings and local trophies** (F1, or hold Select on a gamepad) and a commented
  `re-nova.ini`, plus add-on support and experimental 60 FPS.
* **Standalone setup** on Windows (`re-nova.exe`), Linux (`re-nova.x86_64`), macOS (`Phantasy Star Nova.app`) and Android (the Re:NOVA
  APK), building the game locally from your own dump in its own folder.

## Download and play

Download the package for your system from the
**[releases page](https://github.com/vita-recomps/Re-NOVA/releases)**:

| System | Download | Start |
|---|---|---|
| Windows 10/11, x64 | `re-nova-<version>-windows.zip` | `re-nova.exe` |
| [Linux x86-64 and Steam Deck](docs/INSTALLING.md#linux-and-steam-deck) | `re-nova-<version>-linux.tar.gz` | `./re-nova.x86_64` |
| [macOS 13.3+, Apple Silicon](docs/INSTALLING.md#macos) | `re-nova-<version>-macos.zip` | `Phantasy Star Nova.app` |
| Android 9+, arm64 | `re-nova-<version>-android.apk` | **Re:NOVA** (install the APK) |

You need your own `PCSG00351` dump with **update 1.05** (and any optional
add-ons). On first launch, setup installs the PS Vita firmware (downloaded
from Sony, or read from a local `offline` folder on desktop), lets you choose
Japanese or Arks-Layer's English patch, and compiles the native modules on
your machine or device. On Android, if the file picker rejects a ZIP64
archive, repack the dump as a classic ZIP.

The **[installation guide](docs/INSTALLING.md)** covers setup on Windows, Linux, macOS and
Android, offline installs, controls, saves, Ad Hoc multiplayer and updating.
To build from source, see **[BUILDING](docs/BUILDING.md)**.

## Documentation

| Doc | Contents |
|---|---|
| [INSTALLING](docs/INSTALLING.md) | for players: requirements, desktop and Android setup, English patch, controls, saves, Ad Hoc multiplayer, updating |
| [BUILDING](docs/BUILDING.md) | for developers: building from source, installing into a dev build, packaging, CI releases, tests and tools |
| [Changelog](CHANGELOG.md) | Changes since the first alpha |
| [alpha](docs/alpha.md) | tested features, known issues and bug-reporting instructions |
| [sweep](docs/sweep.md) | compatibility sweep across story steps, biomes, bosses, classes, crafting, DLC and 60 FPS stability |
| [windows](docs/windows.md) | Windows packaging wrapper, payload checks and CLI installer automation |
| [android](docs/android.md) | Android arm64 on-device setup and developer, split and signed APK builds |
| [01-research](docs/01-research.md) | dump structure, CPK/ELF measurements, ad hoc call path and Vita3K findings |
| [02-baseline](docs/02-baseline.md) | Vita3K baseline, rendering comparisons, multiplayer and upgrade verification logs |
| [03-plan](docs/03-plan.md) | project phases, exit criteria and risk register |
| [decisions](docs/decisions.md) | decision log |
| [hashes](docs/hashes.md) | input, decrypted module, English patch and add-on hashes |

Re:NOVA shares its recompiler, tools and Vita3K fork with
[ss-delta](https://github.com/vita-recomps/ss-delta) and
[utakata](https://github.com/vita-recomps/utakata).

## Credits

* **[Arks-Layer](https://github.com/Arks-Layer/PSNovaTranslations)**: the
  English translation of Phantasy Star Nova, and the groundwork (the file
  formats, the tools for reading, extracting and applying the game's text)
  that made translating the game possible. Re:NOVA plays the game in English
  through their patch, which players download from
  [arks-layer.com](https://arks-layer.com/nova.html) themselves (or via the
  setup's direct download option). Nothing of Arks-Layer's is included in or
  distributed with this project, and this project's licence does not cover
  their work.
* The [Vita3K](https://github.com/Vita3K/Vita3K) project, on which the
  runtime is built.
* cearp and the SuperNova contributors, whose save editor documents the
  game's save format.

## Licence

[MITNC-1.0](https://github.com/the-shop/mitnc) ([LICENSE](LICENSE)). This licence covers only this project's own files;
it does not cover Arks-Layer's translation or tools, the game (SEGA), or
Sony's firmware. The Vita3K fork (`third_party/vita3k`) is GPL-2.0-or-later.
