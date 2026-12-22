# Re:NOVA changelog

See the [installation guide](docs/INSTALLING.md) for setup and updates.

## Unreleased

### Added

* **macOS on Apple Silicon** gets a native app with a Re:NOVA Dock icon,
  bundled MoltenVK and local setup. See [Mac installation](docs/INSTALLING.md#macos).

* **Linux x86-64 and Steam Deck** get a native setup archive with a bundled
  compiler. Follow the [Linux installation guide](docs/INSTALLING.md#linux-and-steam-deck).

* **Settings → Trophies** shows the local player's progress by grade,
  trophy artwork, requirements and unlock times. Filter by unlock status
  with Left/Right. Press Cross to reveal a hidden trophy until you move
  away. Browsing leaves your trophy data unchanged.
* **Quick exit** opens a confirmation prompt with F4 or a one-second hold
  of L3 + R3. Cross or Enter quits and discards unsaved progress. Circle
  or Esc resumes play. Remap or disable either shortcut in `re-nova.ini`.
  Quick exit and PS TV bindings share one `[controls]` section.
* On Android, **Settings → Game → Manage add-ons** lets you return to
  setup to install DLC or mods. Save first. Confirming closes the game.

### Fixed

* Windows setup limits parallel compilation according to available memory,
  budgeting about 2 GiB per job. It logs the job count and keeps an explicit
  `--jobs` setting through the update window. If the compiler exits silently,
  setup reports its exit code and suggests retrying with `--jobs 1`.
* The installer detects an update unpacked over the base game and refuses
  the mixed dump. Supply the original game and update separately.
* Crash and termination handlers wait for queued log messages to reach
  `vita3k.log`. Windows also has a fallback for writing the crash summary.

### Project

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
