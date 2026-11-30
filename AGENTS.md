# Re:NOVA

Re:NOVA statically recompiles Phantasy Star Nova (PS Vita, PCSG00351,
update 1.05) for PC. `third_party/recomp` is the recompiler and toolchain.
`third_party/vita3k` is the shared runtime fork. Nova's profile lives at
`third_party/vita3k/vita3k/games/re-nova/`.

## Project context

- Read `CLAUDE.md` for the existing project rules and build/test commands.
  Use `docs/03-plan.md` for phase status and exit criteria. Use
  `docs/01-research.md` and `docs/02-baseline.md` for findings and comparison
  results, and `docs/decisions.md` for accepted decisions.
- On the owner's machine, `CLAUDE.local.md` points to the private project
  and machine notes. Read those in place when local setup matters. Keep
  machine-specific paths, credentials and private setup out of repo changes.
  Verify the current checkout, build and save fixture before using an older
  note as a description of the current setup.
- Keep `rom/` read-only. Keep game and firmware inputs and derivatives,
  generated code, captures, logs, and Arks-Layer material out of commits
  and release artifacts. The installer decision in D7 covers downloading
  the patch from Arks-Layer during setup. Credit Arks-Layer first and send
  translation findings to the owner.
- Use Vita3K as the baseline and real Vita footage when the emulator's
  output is in question. Label unverified findings as hypotheses. Use
  copied save fixtures for tests. Follow Phase 1's sibling regression
  checks before pushing shared fork or kit changes, and leave the sibling
  checkouts untouched.

## Shared test machine

Imported from Claude's project memory `one-game-at-a-time.md`.

- Run only one game instance at a time across `re-nova.exe`, `Vita3K.exe`,
  `ss-delta.exe`, `shinobido2.exe` and other ports sharing this machine.
  Check for running games before a launch. Defer benchmarks and heavy jobs
  such as comparison suites or DLL builds while the owner or another
  session is using the machine for a game test or build.
- Prefer foreground test loops with a timeout when they fit in ten
  minutes. When stopping a background loop, inspect the process tree and
  command lines with `Get-CimInstance Win32_Process`. Stop any surviving
  shell or Python children belonging to that loop by PID and verify that
  its game has exited before starting another run.
- The current `v3kdrive.py` refuses overlapping launches and uses
  per-install pipes. Older checkouts can still share a pipe. If a launch is
  refused because another game is running, wait for it to finish. Leave
  other sessions' processes alone.
