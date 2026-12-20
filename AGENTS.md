# Notes for agents working on The Nuthacker

- One translation unit: `src/nuthacker.c` includes `src/gen/*.inc`, `src/nh_game.h`
  (rules, no PRG32 calls) and `src/nh_music.h` (sequencer).
- Generated sources are committed. After changing a tool, run it
  (`tools/build_art.py`, `tools/build_levels.py --check`, `tools/build_audio.py`)
  and commit the `.inc` and `audio/audio.json` together with the tool.
- Portable cartridge rules: no libc, no floats, no 64-bit division, no pointer
  in initialised static data (`tools/check_relocatable.py` proves it), no left
  shift of a negative value (use `* (1 << FP)`; the host tests run UBSan).
- Run `tests/run_tests.sh` before every commit: the autopilot must clear every
  chapter and beat the Mouse King, since the attract demo and the preview rely
  on it.
- Budgets: package <= 131072 bytes, cartridge RAM <= 128 KiB (`scripts/build.sh`
  checks both).
- Never publish to a Cartridge Store from scripts; `scripts/pack-store-bundle.sh`
  only builds and validates the bundle.
- The PRG32 checkout (`../PRG32`) is read-only for this project.
