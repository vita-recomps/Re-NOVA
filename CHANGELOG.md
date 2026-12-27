# Re:NOVA changelog

See the [installation guide](docs/INSTALLING.md) for setup and updates.

## [0.2.3](https://github.com/vita-recomps/Re-NOVA/compare/v0.2.2...v0.2.3)

* Fixed missing and occluded character models in cutscenes and on cold shader
  caches:
  * Enabled Vulkan near/far plane depth clipping so close-up bridge camera
    angles clip foreground console/chair geometry instead of drawing it over
    actors (verified against real PS Vita footage on `MP00_010_040`).
  * Fixed async pipeline compilation skipping draws for the remainder of a
    render pass or dropping one-shot offscreen renders, and raised Re:NOVA's
    cold-cache pipeline wait budget from 250 ms to 2000 ms so cutscene bursts
    finish compiling instead of hiding models on slower CPUs/GPUs.
* Added a hold-to-speed-up button (**F3** by default, configurable key or
  gamepad button/chord in `re-nova.ini`, and live **2x / 3x / 4x**
  **Speed-up factor** in **Controls** settings). Automatically disengages
  during menus and system dialogs.
* In standalone desktop setup, choose **Folder** on the add-on row to
  [install several add-ons at once](docs/INSTALLING.md#installing-several-add-ons-on-desktop).
  Setup pairs each `.pkg` with its `.rif` by content ID and flags missing
  or duplicate matches.
* The desktop add-on list now scrolls so **Build** stays visible when
  you add many files ([#10](https://github.com/vita-recomps/Re-NOVA/issues/10)).

## [0.2.2](https://github.com/vita-recomps/Re-NOVA/compare/v0.2.1...v0.2.2)

* Android setup downloads and installs the English patch and optional
  subtitled cutscenes directly from [Arks-Layer](https://arks-layer.com/nova.html).
  Open **English translation** after setup or from **Add an add-on**.
* Fixed Re:NOVA's Android launcher shortcuts on devices that reject
  system-owned shortcut icons.

## [0.2.1](https://github.com/vita-recomps/Re-NOVA/compare/v0.2.0...v0.2.1)

* Import the Windows, Linux or macOS game folder into
  [RecompLauncher](docs/INSTALLING.md#recomplauncher). Easy Setup accepts
  your game dump, a separate 1.05 update if needed, and optional English
  patch and cutscene files from [Arks-Layer](https://arks-layer.com/nova.html).
* Android players can upgrade with the signed arm64 APK. Game setup
  stays in the app. Existing standalone installations still work.

## [0.2.0](https://github.com/vita-recomps/Re-NOVA/compare/v0.1.0...v0.2.0)

This release adds native Linux and macOS builds and brings shared features
from [SS Delta](https://github.com/vita-recomps/ss-delta) and
[utakata](https://github.com/vita-recomps/utakata) to Re:NOVA.

### Added

* **macOS on Apple Silicon** gets a native app with a Re:NOVA Dock icon,
  bundled MoltenVK and local setup. See [Mac installation](docs/INSTALLING.md#macos).
* **Linux x86-64 and Steam Deck** get a native setup archive with a bundled
  compiler. Follow the [Linux installation guide](docs/INSTALLING.md#linux-and-steam-deck).
* **Desktop translation setup** also works on the new platforms. Download
  the English patch and movies from [Arks-Layer](https://arks-layer.com/nova.html)
  or use local files. On an existing install, changing languages leaves
  the compiled modules in place.
* **Settings → Trophies** shows the local player's progress by grade,
  trophy artwork, requirements and unlock times. Use L1/R1 to page through
  the list and filter by unlock status
  with Left/Right. Press Cross to reveal a hidden trophy until you move
  away. Browsing leaves your trophy data unchanged.
* **Quick exit** opens a confirmation prompt with F4 or a one-second hold
  of L3 + R3. Cross or Enter quits and discards unsaved progress. Circle
  or Esc resumes play. Remap or disable either shortcut in `re-nova.ini`.
  Quick exit and PS TV bindings share one `[controls]` section.
* On Android, **Settings → Game → Manage add-ons** lets you return to
  setup to install DLC or mods. Save first. Confirming closes the game.

### Fixed

* Desktop setup limits parallel compilation according to available memory,
  budgeting about 2 GiB per job. It logs the job count and keeps an explicit
  `--jobs` setting through the update window. If the compiler exits silently,
  setup reports its exit code and suggests retrying with `--jobs 1`.
* On macOS, setup exits the hidden capture run once all required modules
  have finished writing. This avoids a crash during later movie playback
  in that setup step. A failed capture now stops the build.
* The installer detects an update unpacked over the base game and refuses
  the mixed dump. Supply the original game and update separately.
* Trophy loading distinguishes missing progress from unreadable data.
  The viewer can still show the trophy list without overwriting progress.
* Crash and termination handlers wait for queued log messages to reach
  `vita3k.log`. Windows also has a fallback for writing the crash summary.

### Project

* The four platforms use the shared release workflow. It tests the shipped
  compilers, generates SHA-256 checksums and attests each package on GitHub.
* Dependency sync now merges shared changes into each game's own branch,
  checks the previous pin and game-specific files, and runs tests before
  opening a pin update. The release audit distinguishes unfetched history
  from diverging branches. A profile test checks that shared capabilities
  such as the trophy viewer stay enabled.
* Synced the shared runtime's Windows ARM64 CI and crash stack fixes,
  explicit C++ headers for Apple builds and clang-format 22 cleanup.
  The Windows game download remains x64.

* Changed the project licence to [MITNC-1.0](LICENSE).
* Added contribution and security reporting guidelines, a code of conduct,
  issue forms and a pull request template. Updated the README banner and
  download counter and improved release note wrapping on GitHub.

## 0.1.0

* First public alpha for Windows x64 and Android arm64. Setup builds the
  game locally from a PCSG00351 dump and update 1.05. Play in Japanese or
  use the English translation by [Arks-Layer](https://arks-layer.com/nova.html).
* Includes LAN multiplayer, in-game settings, add-on support and an
  experimental 60 FPS mode. See the [alpha notes](docs/alpha.md) for
  tested features and known issues.
