# Re:NOVA

A PC port of **Phantasy Star Nova** (PS Vita, 2014, Japan only), built the
same way as its siblings [ss-delta](https://github.com/vita-recomps/ss-delta)
(Soul Sacrifice Delta) and [utakata](https://github.com/vita-recomps/utakata)
(Shinobido 2): the game's own code is recompiled ahead
of time to native code and runs inside a fork of the Vita3K emulator, in a
single-game executable, `re-nova.exe`.

**Status:** Phase 0 (workspace and baseline). Nothing playable yet. See
[docs/03-plan.md](docs/03-plan.md).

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
