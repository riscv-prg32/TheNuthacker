# The Nuthacker

A Christmas platform game for **PRG32**, freely inspired by E. T. A. Hoffmann's
*Nutcracker and Mouse King* and *The Educated Cat* (in the 1892 English
translation by Ascott R. Hope, public domain), with Tchaikovsky's *The
Nutcracker* (1892, public domain) on an eight-voice SID-like stereo synth.

![Gingerbread Town on the Orange Brook](assets/store/screenshot.png)

At midnight on Christmas Eve Godfather Drosselmeier's gilt owl drops its wings
over the clock and the mice pour out of the parlour floor. Play the wooden
**Nutcracker**, dressed as Hoffmann describes him (a lilac hussar's jacket with
white cords, a narrow wooden cloak and a miner's cap), with his sword, or
**Murr**, the educated Tom-cat with claws and a double jump, and follow the tale
through nine chapters to the seven-headed **Mouse King** and his seven crowns.

| # | Chapter | Waiting at the end | Music |
|---|---------|--------------------|-------|
| 1 | Christmas Eve: the parlour at midnight | Mary | March |
| 2 | The Glass Cupboard: up the shelves of toys | Mary | March |
| 3 | The Tale of the Hard Nut: the King's kitchen | Dame Mouserinks, then Princess Pirlipat | Dance of the Reed Flutes |
| 4 | Interlude: Murr's Rooftops, by moonlight | Miesmies | Sugar Plum Fairy (flute and pizzicato) |
| 5 | The Sugar-candy Meadow and the Almond and Raisin Gate | Mary | Sugar Plum Fairy (celesta) |
| 6 | The Christmas-tree Wood | Mary | Sugar Plum Fairy (celesta) |
| 7 | Gingerbread Town on the Orange Brook | Mary | Russian Dance (Trepak) |
| 8 | Bonbonstown, on the Lemonade Stream | Mary | March in A |
| 9 | Confectionerbury: the Rose Lake, the Marzipan Castle, the Mouse King | Mary | March in A, then a battle Sugar Plum |

Mouse soldiers, grenadiers that throw cheese, hoppers, the Mouse King's
cavalry (mouse hussars on rats that charge when they see you) and the
Fly-Sultan's flies; two bosses, Dame Mouserinks (who calls her seven sons) and
the Mouse King; rafts and swans over the brooks, the lemonade and the Rose
Lake; lifts; Drosselmeier's mousetraps; nut boxes to break from below; walnuts
(100 give a life), golden nuts (a spell of invincibility), sugar plums (a
heart) and candles that keep your place. The cards between chapters show who
the hero meets, and the ending shows the Nutcracker freed from the spell as
young Drosselmeier.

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
  palette entries used: a fixed UI ramp, a 16-step dithered sky gradient and
  per-chapter palettes for painted backdrop props, two parallax layers, six
  tile themes and the sprites. The props (`tools/art_backdrops.py`) are big
  pictures placed in the parallax layers: the grandfather clock with the gilt
  owl and the fireplace, Mary's doll and Fred's drum and hussars, the hearth
  and sausage racks of the Hard Nut, the church spire over Murr's roofs, the
  Almond and Raisin Gate, a tree hung with gold and silver fruit, gingerbread
  houses, a sugar tower and fountain, and the Marzipan Castle. Colour cycling
  (water, Christmas lights, hearth flames, the gold title) changes palette
  entries only. A scanline renderer composes each row (sky, far layer, near layer,
  tiles, sprites, text, snow) in a 320-byte buffer, hashes it and sends only
  rows that changed, as runs of one index (`prg32_gfx_rect_indexed`).
- **Sound.** 24 SID-like instruments (pulse with width, saw, triangle, noise,
  resonant filters) on 8 voices, panned in stereo; 12 songs and 24 effects
  (pitch slides for jumps and slashes, the clock striking midnight, the
  cavalry's gallop, Dame Mouserinks' squeal).
  The music is a sequencer in the cartridge (`src/nh_music.h`) driving
  `prg32_audio_note_on_pan`; effects steal voices 6 and 7 and are panned to
  where things happen on screen.
- **Network party (1-8 players).** With *Network party: on*, the cartridge
  joins the PRG32 multiplayer session `the-nuthacker-2`. Every friend playing
  appears as a ghost Nutcracker or Murr in your world when on the same chapter;
  standing within six tiles of one makes you **carol**, and every point counts
  double. The party page of the Hall of Nuts shows everyone's live score.
- **Leaderboards.** The *Hall of Nuts* keeps the console's top 10 (name, score,
  hero, chapter, party mark) in save slot 1; preferences and unlocked chapters
  live in slot 2. Every finished game is also submitted to the firmware's
  scoreboard for the current player (`prg32_score_submit_current_player`) and
  synchronised with the Cartridge Store's remote leaderboard
  (`prg32_score_sync_remote`); *A* on the party page opens the Store board.

Built with ABI 1.20 (`abi_hash 0x5aa3dfdd`) for PRG32's 128 KiB profile (the
default on ESP32-C6 and QEMU): portable (no relocations), 100 KB of code and
data in a 110 KB package (limit 128 KiB), 110 KB of cartridge RAM (limit
128 KiB). Firmware built with the 64 KiB or 32 KiB profile rejects it.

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
tools/art_backdrops.py the painted backdrop props of every chapter
tools/build_levels.py  the nine chapters (--print shows them, --check walks them)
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
*The Nutcracker*, Op. 71: the March, the Dance of the Sugar Plum Fairy, the
Russian Dance (Trepak) and the Dance of the Reed Flutes, in an original
arrangement with original variations and jingles. No samples, no
recordings, nothing traced. Tools follow The Trerrote Connection and Pompeii
(PRG32 family). MIT licence, see [LICENSE](LICENSE).
