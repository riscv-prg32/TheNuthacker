# THE NUTHACKER

**A Nutcracker Adventure**<br>
**A RISC-V Christmas Tale**<br>
**An original PRG32 video game**

A Christmas platform game for **PRG32**, freely inspired by E. T. A. Hoffmann's
*Nutcracker and Mouse King* and *The Educated Cat* (in the 1892 English
translation by Ascott R. Hope, public domain), with Tchaikovsky's *The
Nutcracker* (1892, public domain) on an eight-voice SID-like stereo synth.

The Nuthacker is an independent, open-source video game inspired by the public-domain literary works of E. T. A. Hoffmann and the musical compositions of Pyotr Ilyich Tchaikovsky.

It is not affiliated with, endorsed by, or associated with any contemporary commercial adaptation of *The Nutcracker*.

![The Christmas market of Nuremberg](assets/store/screenshot.png)

At midnight on Christmas Eve Godfather Drosselmeier's gilt owl drops its wings
over the clock and the mice pour out of the parlour floor. Play the wooden
**Nutcracker**, in a bright red hussar's jacket with white cords, a red cap and
a narrow wooden cloak, with his sword, or
**Murr**, the educated Tom-cat with claws and a double jump, and follow the tale
through thirteen chapters to the seven-headed **Mouse King** and his seven crowns.

| # | Chapter | Waiting at the end | Music |
|---|---------|--------------------|-------|
| 1 | Christmas Eve: the parlour at midnight | Mary | March |
| 2 | The Glass Cupboard: up the shelves of toys | Mary | March |
| 3 | Mouseolia: the kingdom of the mice behind the skirting board | Mary | The Mouse King's march, on tiptoe |
| 4 | The Tale of the Hard Nut: the King's kitchen | Dame Mouserinks, then Princess Pirlipat | Dance of the Reed Flutes |
| 5 | Nuremberg Market, where the nut Crackatook is found | Godfather Drosselmeier | Chinese Dance (Tea) |
| 6 | Interlude: Murr's Rooftops, by moonlight | Miesmies | Sugar Plum Fairy (flute and pizzicato) |
| 7 | The Sugar-candy Meadow and the Almond and Raisin Gate | Mary | Sugar Plum Fairy (celesta) |
| 8 | The Christmas-tree Wood | Mary | Waltz of the Flowers, as a music box |
| 9 | The Lake of Almond Milk, on the backs of the swans | Mary | Waltz of the Flowers |
| 10 | Gingerbread Town on the Orange Brook | Mary | Russian Dance (Trepak) |
| 11 | Bonbonstown, on the Lemonade Stream | Mary | March in A |
| 12 | Chocolate-town under siege | Mary | Trepak in A, faster, led by the brass |
| 13 | Confectionerbury: the Rose Lake, the Marzipan Castle, the Mouse King | Mary | March in A, then the Mouse King's march |

The *Mouse King's march* is the minor-key brass section in the middle of the Dance
of the Reed Flutes, answered by the middle of the Trepak. The title plays the
March, Dame Mouserinks fights to a furious Sugar Plum Fairy, and the ending and
the credits have the Waltz of the Flowers.

**The last battle.** Each of the Mouse King's seven crowns takes two blows, and
the fight has three phases. First he leaps, and every landing sends a shock wave
both ways along the floor. Then the castle shakes: marzipan falls from the
ceiling (it glitters before it drops), the cavalry comes, and he charges; make
him run into the wall and he is dazed. For the last two crowns Mary throws her
slipper, the sky turns red and he fights in a rage. Blows glance off while he
leaps or charges. The music speeds up with every phase, a sugar plum appears on
the left ledge, and a hero who falls comes back to the phase he had reached.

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
| Title menu | Hero, stage (unlocked chapters), network party, sound, Hall of Nuts, player name, credits |

Leave the title alone for eight seconds and the attract demo starts: the game's
own autopilot plays Nuremberg, the Lake of Almond Milk and the battle with the
Mouse King.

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
- **Sound.** 26 SID-like instruments (pulse with width, saw, triangle, noise,
  resonant filters) on 8 voices, panned in stereo; 18 songs (ten arrangements of six movements of *The Nutcracker*) and 27 effects
  (pitch slides for jumps and slashes, the clock striking midnight, the
  cavalry's gallop, the seven-headed roar). The arrangements use up to
  eight voices: tune, second voice, accompaniment, bass, drums, pads and an echo. Notes
  off the beat are softer, and a drum is two sounds, a knock and its body.
  The music is a sequencer in the cartridge (`src/nh_music.h`) driving
  `prg32_audio_note_on_pan`; effects borrow voices 6 and 7 (the echo and a pad) and are panned to
  where things happen on screen.
- **Network party (1-8 players).** With *Network party: on*, the cartridge
  joins the PRG32 multiplayer session `the-nuthacker-3`. Every friend playing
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
default on ESP32-C6 and QEMU): portable (no relocations), 116 KB of code and
data in a 127 KB package (limit 128 KiB), 126 KB of cartridge RAM (limit
128 KiB): the profile is full. Firmware built with the 64 KiB or 32 KiB profile rejects it.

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
  autopilot clearing every chapter, and the Mouse King's battle phase by phase. `shots` also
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
tools/build_levels.py  the thirteen chapters (--print shows them, --check walks them)
tools/build_audio.py   instruments, arrangements and effects -> audio/audio.json
tools/render_audio.py  plays and measures the songs through a model of the synth
tools/make_store_art.py  Store icon and screenshot from the host renderer
tests/                 host harness and tests
scripts/               build, QEMU preview, Store bundle
metadata/              Store metadata and colophon
dist/                  the release: cartridges and Store bundle
```

## Credits

Concept and project lead: Raffaele Montella (UniParthenope). Game design,
programming, pixel art, music arrangement and documentation: Claude Code
(Anthropic). Story after E. T. A. Hoffmann; all the music from
P. I. Tchaikovsky, *The Nutcracker*, Op. 71 (public domain): the March, the Chinese
Dance (Tea), the Russian Dance (Trepak), the Dance of the Reed Flutes, the Waltz
of the Flowers and the Dance of the Sugar Plum Fairy, arranged for this game. The melodies follow
published transcriptions note by note (see `tools/build_audio.py`). No samples, no
recordings, nothing traced. Tools follow The Trerrote Connection and Pompeii
(PRG32 family). MIT licence, see [LICENSE](LICENSE).
