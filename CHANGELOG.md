# Changelog

## 1.1.0 - 2026-12-20

Closer to Hoffmann's tale, and the whole 128 KiB cartridge profile used.

- Nine chapters instead of seven, in the order of the tale: new **The Tale of
  the Hard Nut** in the King's kitchen (Drosselmeier's mousetraps, a boss
  fight with Dame Mouserinks, Princess Pirlipat at the end) and new
  **Gingerbread Town on the Orange Brook**; Murr's rooftops now come before
  the journey to the Kingdom of the Dolls.
- New characters: the Nutcracker redrawn as Hoffmann describes him (lilac
  hussar's jacket with white cords, wooden cloak, miner's cap), the Mouse
  King's cavalry, Dame Mouserinks, Godfather Drosselmeier with his glass wig
  and eye patch, Princess Pirlipat, Miesmies, and young Drosselmeier in the
  ending. Chapter cards show who the hero meets.
- Painted backdrop props in the parallax layers of every chapter (18
  pictures, mirrored where symmetric), a stone-wall layer for the kitchen, a
  per-chapter 16-colour prop palette and flickering hearth flames.
- Two new tile themes (the royal kitchen, Gingerbread Town).
- Music: the Russian Dance (Trepak) and the Dance of the Reed Flutes, checked
  note by note against a published transcription; five new instruments.
- Sound effects redone with pitch slides, plus the clock striking midnight,
  the cavalry's gallop and Dame Mouserinks' squeal.
- Rafts and lifts are a little more forgiving to land on; the autopilot
  creeps to the edge before boarding and leaves a raft only while it moves
  forward. The host tests now fail if any chapter is not cleared.
- Network party session `the-nuthacker-2` (the stage needs four bits).
- 110 KB package and 110 KB RAM, within PRG32's 128 KiB profile.

## 1.0.0 - 2026-12-20

First release.

- Seven chapters after Hoffmann's *Nutcracker and Mouse King* and *The Educated
  Cat*, ending with the seven-headed Mouse King; two heroes, the Nutcracker
  (sword) and Murr (claws, double jump).
- 8-bit indexed colour scanline renderer with parallax, colour cycling, snow
  and row-hash dirty tracking.
- Eight-voice stereo SID-like soundtrack after Tchaikovsky's March and Dance of
  the Sugar Plum Fairy, and 21 panned sound effects.
- Network party for up to 8 players (ghosts, live scores, carol x2 bonus).
- Hall of Nuts (local top 10 in a save slot), firmware scoreboard and Cartridge
  Store remote leaderboard.
- Attract demo played by the game's autopilot; 60-second QEMU preview; Store
  bundle for esp32c6 and qemu.
