# The Nuthacker

A Christmas platform game for **PRG32**, freely inspired by E. T. A. Hoffmann's
*Nutcracker and Mouse King* and *The Educated Cat* (in the 1892 English
translation by Ascott R. Hope, public domain), with Tchaikovsky's *The
Nutcracker* (1892, public domain) on an eight-voice SID-like stereo synth.

![The Sugar-candy Meadow](assets/store/screenshot.png)

At midnight on Christmas Eve the clock whirrs and the mice pour out of the
parlour floor. Play the wooden **Nutcracker** with his sword, or **Murr**, the
educated Tom-cat with claws and a double jump, and lead Mary's toys through
seven chapters to the seven-headed **Mouse King** and his seven crowns.

| # | Chapter | Music |
|---|---------|-------|
| 1 | Christmas Eve: the parlour at midnight | March |
| 2 | The Glass Cupboard: up the shelves of toys | March |
| 3 | The Sugar-candy Meadow, through the Almond and Raisin Gate | Sugar Plum Fairy (celesta) |
| 4 | Interlude: Murr's Rooftops, by moonlight | Sugar Plum Fairy (flute and pizzicato) |
| 5 | The Christmas-tree Wood | Sugar Plum Fairy (celesta) |
| 6 | Bonbonstown, on the Lemonade Stream | March in A |
| 7 | Confectionerbury, the Rose Lake and the Mouse King | March in A, then a battle Sugar Plum |

Mouse soldiers, grenadiers that throw cheese, hoppers and the Fly-Sultan's
flies; rafts and swans over the lemonade and the Rose Lake; lifts; nut boxes to
break from below; walnuts (100 give a life), golden nuts (a spell of
invincibility), sugar plums (a heart) and candles that keep your place.

## Controls

| Input | Action |
|-------|--------|
| Left / right | Walk |
| A | Jump (Murr: again in the air) |
| B | Sword (Nutcracker) or claws (Murr) |
| START | Pause |
| Title menu | Hero, stage (unlocked chapters), network party, sound, Hall of Nuts, player name |

Leave the title alone for eight seconds and the attract demo starts: the game's
own autopilot plays the meadow, the rooftops and the fight with the Mouse King.

## What is in the cartridge

- **Graphics.** 8-bit indexed colour on the 320x200 framebuffer, all 256
  palette entries used: a fixed UI ramp, a 32-step sky gradient and per-chapter
  palettes for two parallax layers, four tile themes and the sprites. Colour
  cycling (water, Christmas lights, the gold title) changes palette entries
  only. A scanline renderer composes each row (sky, far layer, near layer,
  tiles, sprites, text, snow) in a 320-byte buffer, hashes it and sends only
  rows that changed, as runs of one index (`prg32_gfx_rect_indexed`).
- **Sound.** 19 SID-like instruments (pulse with width, saw, triangle, noise,
  resonant filters) on 8 voices, panned in stereo; 10 songs and 21 effects.
  The music is a sequencer in the cartridge (`src/nh_music.h`) driving
  `prg32_audio_note_on_pan`; effects steal voices 6 and 7 and are panned to
  where things happen on screen.
- **Network party (1-8 players).** With *Network party: on*, the cartridge
  joins the PRG32 multiplayer session `the-nuthacker-1`. Every friend playing
  appears as a ghost Nutcracker or Murr in your world when on the same chapter;
  standing within six tiles of one makes you **carol**, and every point counts
  double. The party page of the Hall of Nuts shows everyone's live score.
- **Leaderboards.** The *Hall of Nuts* keeps the console's top 10 (name, score,
  hero, chapter, party mark) in save slot 1; preferences and unlocked chapters
  live in slot 2. Every finished game is also submitted to the firmware's
  scoreboard for the current player (`prg32_score_submit_current_player`) and
  synchronised with the Cartridge Store's remote leaderboard
  (`prg32_score_sync_remote`); *A* on the party page opens the Store board.

Built with ABI 1.20 (`abi_hash 0x5aa3dfdd`), portable (no relocations), 58 KB
of code in a 67 KB package, 69 KB of cartridge RAM.

## Build, test, record, pack

Needs the PRG32 repository next to this one (`../PRG32`, or `PRG32_REPO`), the
Espressif RISC-V toolchain, Python 3 with Pillow, and for the preview the PRG32
QEMU firmware (`python3 -m prg32 qemu build`), Espressif's QEMU and ffmpeg.

```bash
tests/run_tests.sh shots
```

```bash
scripts/build.sh
```

```bash
python3 scripts/qemu_preview.py --script preview60 --video --seconds 60 --fps 12 --out build/qemu-preview
```

```bash
scripts/pack-store-bundle.sh
```

- `tests/run_tests.sh` runs the unmodified cartridge source on the workstation
  against the real PRG32 headers: the whole flow, the leaderboards and their
  persistence, the party, a repaint check of the row renderer, and the
  autopilot clearing every chapter (and beating the Mouse King). `shots` also
  writes every screen to `build/shots/`.
- `scripts/build.sh` regenerates art, levels and music, proves position
  independence, builds `dist/the-nuthacker-{esp32c6,qemu}.prg32` with metadata,
  icon, screenshot and colophon attached, and checks the 128 KiB budgets.
- `scripts/qemu_preview.py` boots the QEMU firmware, loads the cartridge and
  records frames and the firmware's audio stream on the audio clock;
  `assets/store/preview.mp4` is its 60-second result (the audio is QEMU's
  mono capture, loudness-normalised by ffmpeg).
- `scripts/pack-store-bundle.sh` makes `dist/the-nuthacker-<version>-store.zip`
  (manifest, icon, splash, preview, both cartridges) and validates it with the
  Cartridge Store's own ingestion code when `../CartridgeStore` is present.
  Publishing is a separate, authenticated step done by a person.

## Layout

```
src/nuthacker.c        entry points, renderer, screens, party, leaderboards
src/nh_game.h          the rules: physics, enemies, items, boss, autopilot
src/nh_music.h         the sequencer and sound effects
src/gen/*.inc          generated art, stages and music (committed)
tools/build_art.py     palettes, tiles and sprites (original pixel art)
tools/build_levels.py  the seven chapters (--print shows them, --check walks them)
tools/build_audio.py   instruments, arrangements and effects -> audio/audio.json
tools/make_store_art.py  Store icon and screenshot from the host renderer
tests/                 host harness and tests
scripts/               build, QEMU preview, Store bundle
metadata/              Store metadata and colophon
dist/                  the release: cartridges and Store bundle
```

## Credits

Concept and project lead: Raffaele Montella (UniParthenope). Game design,
programming, pixel art, music arrangement and documentation: Claude Code
(Anthropic). Story after E. T. A. Hoffmann; music after P. I. Tchaikovsky,
*The Nutcracker*, Op. 71: the March and the Dance of the Sugar Plum Fairy, in
an original arrangement with original variations and jingles. No samples, no
recordings, nothing traced. Tools follow The Trerrote Connection and Pompeii
(PRG32 family). MIT licence, see [LICENSE](LICENSE).
