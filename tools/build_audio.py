#!/usr/bin/env python3
"""Arrange the soundtrack of The Nuthacker for PRG32's SID-like synthesizer.

  python3 tools/build_audio.py

Outputs (deterministic; committed):
  audio/audio.json   the instruments, for PRG32's AUD0 packer (no samples)
  src/gen/music.inc  patterns, songs and effects for src/nh_music.h

The music is Tchaikovsky's, from The Nutcracker (1892; in the public domain):
the March (Act I, No. 2), the Dance of the Sugar Plum Fairy, the Russian
Dance (Trepak) and the Dance of the Reed Flutes (Act II, No. 12c and 12d).
The themes were checked against note-by-note transcriptions (for the Trepak
and the Reed Flutes: the flutetunes.com solo-flute arrangement of the suite,
its MIDI read note by note and compared with its engraved score); the 8-voice arrangements,
the variations, the bass lines, the drums and the jingles are written for this
game. Since 1.2 three more tunes in the public domain join them, written down
from their well-known melodies: Grieg's In the Hall of the Mountain King (1875)
for the Mouse King, the swans' theme of Tchaikovsky's Swan Lake (1876) for the
Lake of Almond Milk, and the carol O Tannenbaum for Nuremberg and the Wood.
Everything is an oscillator: there is no sample and no recording.

Voices 6 and 7 of every song hold the echo and the second pad, the parts least
missed when a sound effect borrows them. tools/render_audio.py plays the songs
through a model of the synthesizer and measures levels and clipping.

A pattern is 16 steps (one 4/4 bar, or two 2/4 bars, in sixteenth notes).
Step values: 0 hold, 1 note off, 2 kick, 3 snare, 4 hat, 5 crash; 12 and up
are MIDI notes.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = 16
HOLD, OFF, KICK, SNARE, HAT, CRASH = 0, 1, 2, 3, 4, 5

NOTE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6,
        "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def synth(wave, width, cutoff, resonance):
    """PRG32_AUDIO_SYNTH_ID: waveform 0 triangle, 1 saw, 2 pulse, 3 noise."""
    return 0x8000 | (resonance << 10) | (cutoff << 6) | (width << 2) | wave


TRI, SAW, PULSE, NOISE = 0, 1, 2, 3
# name, wave, width, cutoff, resonance, attack, decay, sustain, release
# (envelope bytes: time_ms = 1 + v * v * 2000 / 65025)
INSTRUMENTS = [
    ("lead_a", PULSE, 3, 15, 2, 3, 96, 150, 44),
    ("lead_b", PULSE, 5, 15, 2, 3, 96, 150, 44),
    ("lead_c", PULSE, 7, 15, 2, 3, 96, 150, 44),
    ("brass", SAW, 8, 13, 2, 14, 90, 176, 46),
    ("celesta", PULSE, 1, 15, 2, 0, 128, 0, 90),
    ("bass", SAW, 8, 9, 2, 0, 104, 110, 28),
    ("pizz", PULSE, 6, 14, 2, 0, 66, 0, 30),
    ("kick", TRI, 8, 15, 1, 0, 92, 0, 20),
    ("snare", NOISE, 8, 15, 2, 0, 66, 0, 20),
    ("hat", NOISE, 8, 15, 3, 0, 34, 0, 10),
    ("pad", SAW, 8, 8, 0, 70, 90, 200, 120),
    ("flute", TRI, 8, 15, 1, 16, 80, 200, 50),
    ("strings", SAW, 8, 11, 1, 44, 100, 190, 96),
    ("crash", NOISE, 8, 15, 1, 0, 180, 0, 90),
    ("sfx_blip", PULSE, 4, 15, 1, 0, 34, 0, 10),
    ("sfx_bell", TRI, 8, 15, 0, 0, 84, 0, 60),
    ("sfx_noise", NOISE, 8, 15, 1, 0, 48, 0, 20),
    ("sfx_low", NOISE, 8, 7, 3, 0, 72, 0, 30),
    ("sfx_saw", SAW, 8, 13, 3, 0, 40, 0, 16),
    # added in 1.1
    ("reed", PULSE, 6, 12, 2, 12, 80, 180, 44),        # the reed flutes, and the swans' oboe
    ("balalaika", PULSE, 2, 15, 2, 0, 62, 20, 26),     # plucked, for the Trepak
    ("sfx_square", PULSE, 8, 14, 1, 0, 24, 0, 8),
    ("sfx_chime", TRI, 8, 15, 1, 0, 170, 0, 140),      # the clock striking midnight
    ("sfx_rasp", PULSE, 1, 10, 3, 0, 44, 0, 18),       # squeals and gallops
    # added in 1.2
    ("harp", PULSE, 7, 14, 1, 0, 96, 0, 60),
    ("sfx_growl", SAW, 8, 8, 3, 6, 120, 120, 60),      # the seven-headed roar
]
INST = {row[0]: i for i, row in enumerate(INSTRUMENTS)}

CHORDS = {
    "G": (7, (0, 4, 7)), "Em": (4, (0, 3, 7)), "C": (0, (0, 4, 7)), "Am": (9, (0, 3, 7)), "D": (2, (0, 4, 7)),
    "D7": (2, (0, 4, 7, 10)), "B7": (11, (0, 4, 7, 10)), "E7": (4, (0, 4, 7, 10)), "A7": (9, (0, 4, 7, 10)),
    "F#7": (6, (0, 4, 7, 10)), "B": (11, (0, 4, 7)), "Bm": (11, (0, 3, 7)), "A": (9, (0, 4, 7)),
    "E": (4, (0, 4, 7)), "Cm": (0, (0, 3, 7)), "F": (5, (0, 4, 7)), "Dm": (2, (0, 3, 7)),
    "F#m": (6, (0, 3, 7)), "C#7": (1, (0, 4, 7, 10)), "C#m": (1, (0, 3, 7)), "G#7": (8, (0, 4, 7, 10)),
    "F#": (6, (0, 4, 7)), "E7x": (4, (0, 4, 7, 10)),
}


def midi(tok):
    name, octave = tok[:-1], int(tok[-1])
    return 12 * (octave + 1) + NOTE[name]


def line(text, steps=STEPS):
    out = []
    for tok in text.split():
        name, _, dur = tok.partition(":")
        n = int(dur or 1)
        if name == "-":
            out += [OFF] + [HOLD] * (n - 1)
        elif name in ("k", "s", "h", "x"):
            out += [{"k": KICK, "s": SNARE, "h": HAT, "x": CRASH}[name]] + [HOLD] * (n - 1)
        elif name == ".":
            out += [HOLD] * n
        else:
            out += [midi(name)] + [HOLD] * (n - 1)
    if len(out) != steps:
        raise SystemExit(f"pattern {text!r} has {len(out)} steps")
    return out


def transpose(pat, k):
    return [v + k if v >= 12 else v for v in pat]


def octave(pat, k):
    return transpose(pat, 12 * k)


# ---- the themes --------------------------------------------------------------------
# March, G major. Bars 1-8 after the score; the triplet of bar 1 becomes two
# sixteenths. Bar 9 (the cadence back to G) is ours.
MARCH = [
    "D5:2 D5:1 D5:1 E5:2 E5:2 F#5:2 D5:2 E5:4",
    "D5:2 D5:1 D5:1 E5:2 E5:2 F#5:2 D5:2 E5:4",
    "E5 D5 C5 B4 A4 G4 F#4 D5 B4 C5 B4 A4 G4 F#4 E4 G4",
    "F#4 E4 D#4 A4 G4 F#4 E4 B4 C5 B4 A4 G4 D5:4",
    "D5:2 D5:1 D5:1 E5:2 E5:2 F#5:2 D5:2 E5:4",
    "D5:2 D5:1 D5:1 E5:2 E5:2 F#5:2 D5:2 E5:4",
    "E5 D5 C5 B4 A4 G4 F#4 A4 F#5 E5 D5 C5 B4 A4 G4 B4",
    "E5 D5 C5 E5 F#5 E5 D5 F#5 G5 F#5 E5 F#5 D#5:2 F#5:2",
]
MARCH_END = "G5:4 D5:2 B4:2 G4:4 -:4"
MARCH_CHORDS = [("G", "Em"), ("G", "Em"), ("C", "Am"), ("B7", "D"), ("G", "Em"), ("G", "Em"), ("C", "D"),
                ("Am", "B7")]
# A middle section of our own in E minor, on the march's fanfare rhythm.
MARCH_MID = [
    "B4:2 B4:1 B4:1 B4:2 G4:2 E4:2 G4:2 B4:4",
    "C5:2 C5:1 C5:1 C5:2 A4:2 F#4:2 A4:2 C5:4",
    "B4 A4 G4 F#4 E4 F#4 G4 A4 B4 C5 B4 A4 G4 F#4 E4:2",
    "D#4:2 F#4:2 B4:2 A4:2 G4:2 F#4:2 B4:4",
]
MARCH_MID_CHORDS = [("Em", "Em"), ("Am", "D"), ("Em", "Em"), ("B7", "B7")]

# Dance of the Sugar Plum Fairy, E minor, two 2/4 bars per pattern. The bass
# clarinet's thirty-second runs are thinned to sixteenths.
SUGAR = [
    "G5 E5 G5:2 F#5:2 D#5:2 E5:2 D5 D5 D5:2 C#5 C#5",
    "C#5:2 C5 C5 C5:2 B4 E5 C5 E5 B4:2 E4 C4 A#3:2",
    "G4 E4 G4:2 F#4:2 C5:2 B4:2 G5 G5 G5:2 F#5 F#5",
    "F#5:2 E5 E5 E5:2 D#5 F#5 E5 F#5 D#5:2 B3 G3 E3:2",
    "G5 E5 G5:2 F#5:2 D#5:2 E5:2 D5 D5 D5:2 C#5 C#5",
    "C#5:2 C5 C5 C5:2 B4 E5 C5 E5 B4:2 G4 E4 C#4:2",
    "E5 C#5 E5:2 D#5:4 D5 B4 D5:2 C#5:4",
    "C5 A4 C5:2 B4:4 B4 B5 E5:5 C#5",
]
SUGAR_CHORDS = [("Em", "E7"), ("Am", "B7"), ("Em", "B7"), ("B7", "Em"), ("Em", "E7"), ("Am", "B7"),
                ("A7", "F#7"), ("Am", "B7")]


# Russian Dance (Trepak), G major, 2/4: two bars per pattern (bars 1-8, then
# 1-6 again and 15-16, whose closing run is taken an octave lower to loop).
TREPAK = [
    "G5:2 G5:1 F#5:1 G5:2 G5:2 E5:2 D5:2 C5:2 E5:2",
    "D5:2 D5:1 C#5:1 D5:2 D5:2 B4:2 A4:2 G4:2 B4:1 D5:1",
    "A4:2 A4:1 D5:1 G4:2 G4:1 D5:1 F#4:2 F#4:1 D5:1 A4:2 A4:1 D5:1",
    "B4:2 B4:1 D5:1 G4:2 G4:1 D5:1 A4:2 G4:2 A4:1 D5:1 E5:1 F#5:1",
    "G5:2 G5:1 F#5:1 G5:2 G5:2 E5:2 D5:2 C5:2 E5:2",
    "D5:2 D5:1 C#5:1 D5:2 D5:2 B4:2 A4:2 G4:2 B4:1 D5:1",
    "A4:2 A4:1 D5:1 G4:2 G4:1 D5:1 F#4:2 F#4:1 D5:1 A4:2 A4:1 D5:1",
    "B4:2 B4:1 D5:1 A4:2 A4:1 D5:1 G4:2 E4:2 G4:1 D5:1 E5:1 F#5:1",
]
TREPAK_CHORDS = [("G", "C"), ("D", "G"), ("D7", "D7"), ("G", "D7"), ("G", "C"), ("D", "G"), ("D7", "D7"),
                 ("G", "G")]

# Dance of the Reed Flutes, D major, 2/4: bars 1-8, two per pattern. Its
# thirty-second runs become sixteenths and the grace notes are left out.
REEDS = [
    "D5 C#5 D5 C#5 D5:2 C#5:2 E5:2 D5 A5 D6 F#6:3",
    "G6 F#6 G6 F#6 E6 D6 A5 F#5 D5:4 C#6:4",
    "B5 B4 B4 B4 B4:2 A4:2 B5 B4 B4 B4 B4:2 A4:2",
    "D6 D5 D5 D5 D5 C#5 E5 D5 D5 C#5 B4 A4 G6:2 E6 G5",
]
REEDS_CHORDS = [("D", "D"), ("D", "A7"), ("Em", "A7"), ("D", "A7")]


# Grieg, In the Hall of the Mountain King, B minor: the theme and its answer on
# F sharp, a bar of eight quavers per pattern.
KING_A = [
    "B3:2 C#4:2 D4:2 E4:2 F#4:2 D4:2 F#4:4", "F4:2 C#4:2 F4:4 E4:2 C4:2 E4:4",
    "B3:2 C#4:2 D4:2 E4:2 F#4:2 D4:2 F#4:2 B4:2", "A4:2 F#4:2 D4:2 F#4:2 A4:8",
]
KING_B = [
    "F#4:2 G#4:2 A#4:2 B4:2 C#5:2 A#4:2 C#5:4", "D5:2 A#4:2 D5:4 C#5:2 A#4:2 C#5:4",
    "F#4:2 G#4:2 A#4:2 B4:2 C#5:2 A#4:2 C#5:4", "D5:2 A#4:2 D5:4 C#5:8",
]
KING_A_CHORDS = [("Bm", "Bm"), ("C#7", "C"), ("Bm", "Bm"), ("D", "D")]
KING_B_CHORDS = [("F#", "F#"), ("Bm", "F#"), ("F#", "F#"), ("Bm", "F#")]

# Tchaikovsky, Swan Lake, the swans' theme, B minor; the middle section is ours.
SWANS = [
    "F#5:8 B4:2 C#5:2 D5:2 E5:2", "F#5:6 D5:2 F#5:6 D5:2", "F#5:6 B4:2 D5:2 B4:2 G4:2 D5:2",
    "B4:10 E5:2 D5:2 C#5:2",
    "F#5:8 B4:2 C#5:2 D5:2 E5:2", "F#5:6 D5:2 F#5:6 D5:2", "F#5:6 B4:2 D5:2 B4:2 G4:2 D5:2", "B4:12 -:4",
]
SWANS_CHORDS = [("Bm", "Bm"), ("Bm", "D"), ("Bm", "G"), ("Em", "F#7"), ("Bm", "Bm"), ("Bm", "D"), ("Bm", "G"),
                ("Bm", "Bm")]
SWANS_MID = ["D5:6 E5:2 F#5:4 D5:4", "E5:6 F#5:2 G5:4 E5:4", "F#5:6 G5:2 A5:4 F#5:4", "G5:4 F#5:4 E5:4 C#5:4"]
SWANS_MID_CHORDS = [("G", "D"), ("Em", "A"), ("D", "Bm"), ("Em", "F#7")]

# O Tannenbaum (traditional), G major, 3/4: twelve bars of twelve sixteenths,
# which three-in-four pack into nine patterns. The upbeat closes the last bar.
TANNENBAUM = (
    "G4:3 G4:1 G4:6 A4:2  B4:3 B4:1 B4:6 B4:2  A4:2 B4:2 C5:4 F#4:4  A4:4 G4:4 -:2 D5:2 "
    "D5:2 B4:2 E5:6 D5:2  D5:2 C5:2 C5:6 C5:2  C5:2 A4:2 D5:6 C5:2  C5:2 B4:2 B4:4 -:2 D4:2 "
    "G4:3 G4:1 G4:6 A4:2  B4:3 B4:1 B4:6 B4:2  A4:2 B4:2 C5:4 F#4:4  A4:4 G4:4 -:2 D4:2")
TANNENBAUM_CHORDS = ["G", "G", "Am", "G", "G", "Am", "D7", "G", "G", "G", "Am", "G"]


# ---- arranging -------------------------------------------------------------------
def flat(bars):
    return [v for b in bars for v in b]


def chunk(steps):
    assert len(steps) % STEPS == 0, len(steps)
    return [steps[i:i + STEPS] for i in range(0, len(steps), STEPS)]


def echo(bars, delay=3):
    """The same part some sixteenths later; it wraps, as the song loops."""
    f = flat(bars)
    return chunk(f[-delay:] + f[:-delay])


def harmony(bars, chords, low=3):
    """A second voice under the melody: the nearest chord note at least a third below."""
    out = []
    for bar, pair in zip(bars, chords):
        row = []
        for i, v in enumerate(bar):
            if v < 12:
                row.append(v)
                continue
            root, tones = CHORDS[pair[i * len(pair) // len(bar)]]
            n = v - low
            while (n - root) % 12 not in tones:
                n -= 1
            row.append(n)
        out.append(row)
    return out


def rest(n):
    return [[OFF] + [HOLD] * (STEPS - 1) for _ in range(n)]


def drums(bars, beat, fill, section=8):
    """A beat with a fill every fourth bar and a crash where a section begins."""
    out = []
    for i in range(bars):
        d = line(DRUMS[fill if i % 4 == 3 else beat])
        if i % section == 0:
            d[0] = CRASH
        out.append(d)
    return out


def bass_part(chords, style, low=36):
    """bass_line for every bar, with a leading note into each new root."""
    out = [bass_line(c, style, low) for c in chords]
    if style == "march":
        for i, bar in enumerate(out):
            nxt = out[(i + 1) % len(out)][0]
            if nxt != bar[0]:
                bar[14], bar[15] = nxt - 1 if nxt > bar[8] else nxt + 1, HOLD
    return out


def bass_line(chords, style="march", low=36):
    """One pattern of bass from two chords (one per half bar)."""
    out = []
    for name in chords:
        root, tones = CHORDS[name]
        r = low + root
        if r > low + 7:
            r -= 12
        fifth = r + 7
        if style == "march":
            out += [r, HOLD, OFF, HOLD, fifth, HOLD, OFF, HOLD]
        elif style == "pizz":
            out += [r, OFF, HOLD, HOLD, fifth, OFF, HOLD, HOLD]
        elif style == "walk":
            out += [r, HOLD, r + 12, OFF, fifth, HOLD, r + tones[1], OFF]
        elif style == "boss":
            out += [r, r, r + 12, r, r, r + 12, fifth, r]
    return out


def arp_line(chords, base=60, kind="up"):
    out = []
    for name in chords:
        root, tones = CHORDS[name]
        notes = [base + ((root + t) % 12) for t in tones]
        notes.sort()
        notes = (notes * 3)[:8] if kind == "up" else (notes[::-1] * 3)[:8]
        if kind == "chord":   # off-beat chord stabs
            out += [OFF, HOLD, notes[0], OFF, OFF, HOLD, notes[1], OFF]
        else:
            out += notes
    return out


def chord_note(chords, which, base=60):
    out = []
    for name in chords:
        root, tones = CHORDS[name]
        n = base + ((root + tones[which % len(tones)]) % 12)
        out += [n] + [HOLD] * 7
    return out


DRUMS = {
    "drive": "k:2 h h s:2 h k k:2 h h s:2 h h",
    "drive_fill": "k:2 h h s:2 h k s s k s s s s s",
    "king1": "k:4 h:4 k:4 h:2 h:2",
    "king2": "k:2 h:2 s:2 h:2 k:2 h:2 s:2 h:2",
    "swans": "k:8 h:4 h:4",
    "march": "k:2 h:2 s:2 h:2 k:2 h:2 s:2 h h",
    "march_fill": "k:2 h:2 s:2 h:2 k s s s s:2 s s",
    "sugar": "k:4 h:2 h:2 s:4 h:2 h:2",
    "sugar_soft": "h:4 h:4 h:4 h:2 h:2",
    "boss": "k h s h k k s h k h s h k k s s",
    "none": "-:16",
    "crash": "x:4 k:2 h:2 s:4 h:2 h:2",
}


class Songbook:
    def __init__(self):
        self.patterns = []
        self.index = {}
        self.songs = []

    def pat(self, steps):
        """The number of a pattern and its transposition: a bar that is another
        one moved up or down is stored once."""
        notes = [v for v in steps if v >= 12]
        base = notes[0] if notes else 0
        key = tuple(v - base + 200 if v >= 12 else v for v in steps)
        if key not in self.index:
            self.index[key] = (len(self.patterns), base)
            self.patterns.append(list(steps))
            assert len(self.patterns) <= 1024
        n, first = self.index[key]
        if not -32 <= base - first < 32:
            raise SystemExit('a pattern is transposed too far')
        return n, base - first

    def song(self, name, fps, loop, voices):
        """voices: list of dicts with inst, vol, pan, swing, sweep, bars: [steps,...]."""
        """fps: half ticks (1/60 s) per sixteenth note."""
        bars = len(voices[0]["bars"])
        for v in voices:
            assert len(v["bars"]) == bars, (name, len(v["bars"]), bars)
        data = [fps, bars, len(voices), 1 if loop else 0]
        for v in voices:
            data += [v["inst"], v.get("vol", 200), v.get("pan", 0) & 255, v.get("swing", 0), v.get("sweep", 1),
                     v.get("accent", 0), 0]
            for steps in v["bars"]:
                n, k = self.pat(steps)
                data += [n & 255, (n >> 8) << 6 | (k & 63)]     # number: 10 bits, transposition: 6
        self.songs.append((name, data))


def voice(inst, bars, vol=200, pan=0, swing=0, sweep=1, accent=0):
    """accent 0..8: how much softer the notes off the beat are."""
    return dict(inst=INST[inst], bars=bars, vol=vol, pan=pan, swing=swing, sweep=sweep, accent=accent)


def march_song(book, name, fps, key=0, full=True, lead="lead_a", brass=True):
    A = [transpose(line(m), key) for m in MARCH]
    end = transpose(line(MARCH_END), key)
    mid = [transpose(line(m), key) for m in MARCH_MID]
    form_mel = A + mid + A[:7] + [end]
    form_ch = MARCH_CHORDS + MARCH_MID_CHORDS + MARCH_CHORDS[:7] + [("G", "G")]
    chords = [tuple(transpose_chord(c, key) for c in p) for p in form_ch]
    bars = len(form_mel)
    second = harmony(form_mel, chords)
    voices = [
        voice(lead, form_mel, vol=170, pan=-8, sweep=3, accent=3),
        voice("pizz", [arp_line(c, 60, "chord") for c in chords], vol=125, pan=30, accent=2),
        voice("bass", bass_part(chords, "march"), vol=190),
        voice("kick", drums(bars, "march", "march_fill"), vol=190),
        voice("strings", [chord_note(c, 1, 60) for c in chords], vol=80, pan=-34),
        # the fanfares in the brass, the runs doubled by the celesta
        voice("brass" if brass else "reed", [second[i] if i % 8 in (0, 1, 4, 5) or 8 <= i < 12 else octave(m, 1)
                                             for i, m in enumerate(form_mel)], vol=88, pan=22, accent=3),
        voice("celesta", echo(form_mel), vol=62, pan=44),
        voice("pad", [chord_note(c, 2, 55) for c in chords], vol=78, pan=-20),
    ]
    book.song(name, fps, True, voices)


def transpose_chord(name, k):
    if k == 0:
        return name
    root, tones = CHORDS[name]
    new_root = (root + k) % 12
    for n, (r, t) in CHORDS.items():
        if r == new_root and t == tones:
            return n
    raise SystemExit(f"no chord for {name}+{k}")


def sugar_song(book, name, fps, key=0, lead="celesta", octv=0, beat="sugar", bass="pizz"):
    mel = [octave(transpose(line(m), key), octv) for m in SUGAR]
    chords = [tuple(transpose_chord(c, key) for c in p) for p in SUGAR_CHORDS]
    form = list(range(8)) + [0, 1, 2, 3, 6, 7, 4, 5]
    tune = [mel[i] for i in form]
    ch = [chords[i] for i in form]
    second = harmony(tune, ch)
    boss = bass == "boss"
    voices = [
        voice(lead, tune, vol=235 if lead == "celesta" else 165, pan=-6, swing=8, accent=2),
        voice("pizz", [arp_line(c, 64, "up") for c in ch], vol=70, pan=32, accent=4),
        voice("bass" if boss else "pizz", [bass_line(c, bass, 36 if boss else 40) for c in ch], vol=185),
        voice("kick", drums(len(form), beat, "drive_fill" if boss else beat), vol=175 if boss else 120),
        voice("strings", [chord_note(c, 1, 55) for c in ch], vol=84, pan=-28),
        # the second time, a flute sings underneath
        voice("brass" if boss else "flute", [second[k] if k % 8 >= 4 else [OFF] + [HOLD] * 15 for k in range(len(form))],
              vol=100, pan=-30, accent=2),
        voice("harp", echo(tune), vol=80, pan=42),
        voice("pad", [chord_note(c, 2, 60) for c in ch], vol=70, pan=22),
    ]
    book.song(name, fps, True, voices)


def jingle(book, name, fps, mel, chords, loop=False, beat=None):
    tune = [line(m) for m in mel]
    voices = [
        voice("lead_a", tune, vol=170, sweep=3, accent=2),
        voice("brass", harmony(tune, chords), vol=110, pan=20),
        voice("bass", [bass_line(c, "march") for c in chords], vol=190),
        voice("kick", [line(d) for d in beat], vol=185),
        voice("strings", [chord_note(c, 1, 60) for c in chords], vol=90, pan=-24),
        voice("celesta", [octave(m, 1) for m in tune], vol=90, pan=30),
        voice("pad", [chord_note(c, 2, 55) for c in chords], vol=80, pan=-10),
    ]
    book.song(name, fps, loop, voices)


def trepak_song(book, name, fps, key=0, lead="lead_a", beat="drive"):
    mel = [transpose(line(m), key) for m in TREPAK]
    form = list(range(8)) * 2
    ch = [tuple(transpose_chord(c, key) for c in TREPAK_CHORDS[i]) for i in form]
    tune = [mel[i] for i in form]
    second = harmony(tune, ch)
    voices = [
        voice(lead, tune, vol=165, pan=-8, sweep=3 if lead.startswith("lead") else 1, accent=3),
        voice("balalaika", [arp_line(c, 60, "chord") for c in ch], vol=130, pan=32, accent=2),
        voice("bass", bass_part(ch, "march"), vol=190),
        voice("kick", drums(len(form), beat, "drive_fill"), vol=190),
        voice("balalaika", [second[k] if k >= 8 else octave(tune[k], -1) for k in range(16)], vol=105, pan=-34, swing=10,
              accent=3),
        voice("strings", [chord_note(c, 1, 60) for c in ch], vol=76, pan=-20),
        voice("celesta", echo([octave(m, 1) if k >= 8 else m for k, m in enumerate(tune)], 2), vol=60, pan=44),
        voice("pad", [chord_note(c, 2, 55) for c in ch], vol=74, pan=18),
    ]
    book.song(name, fps, True, voices)


def reeds_song(book, name, fps):
    mel = [line(m) for m in REEDS]
    form = [0, 1, 2, 3, 0, 1, 2, 3]
    ch = [REEDS_CHORDS[i] for i in form]
    tune = [mel[i] for i in form]
    voices = [
        voice("reed", tune, vol=170, pan=-12, swing=6, accent=3),
        voice("pizz", [bass_line(c, "pizz", 40) for c in ch], vol=170, pan=10),
        voice("harp", [arp_line(c, 60, "up") for c in ch], vol=90, pan=30, accent=4),
        voice("kick", drums(8, "sugar_soft", "sugar"), vol=110),
        voice("reed", harmony(tune, ch), vol=105, pan=30, accent=3),      # the flutes in thirds
        voice("strings", [chord_note(c, 1, 62) for c in ch], vol=76, pan=-32),
        voice("celesta", echo(tune), vol=60, pan=44),
        voice("pad", [chord_note(c, 0, 50) for c in ch], vol=84, pan=-10),
    ]
    book.song(name, fps, True, voices)


def king_song(book, name, fps):
    """The battle with the Mouse King: the theme creeps in low, is answered, and
    returns with the whole orchestra. The cartridge speeds it up phase by phase."""
    A, B = [line(m) for m in KING_A], [line(m) for m in KING_B]
    tune = [octave(m, -1) for m in A] + A + B + B + [octave(m, 1) for m in A] * 2
    ch = KING_A_CHORDS * 2 + KING_B_CHORDS * 2 + KING_A_CHORDS * 2
    n = len(tune)
    # the bass keeps the drone of each half: B under the theme, F sharp under the answer
    drone = [("F#", "F#") if 8 <= i < 16 else ("Bm", "Bm") for i in range(n)]
    beat = (drums(8, "king1", "king2") + drums(8, "king2", "march_fill") + drums(8, "drive", "drive_fill", 4))
    run = [arp_line(c, 72, "up") for c in ch]
    voices = [
        voice("lead_c", tune, vol=165, pan=-6, sweep=1, accent=2),
        voice("pizz", [arp_line(c, 60, "chord") for c in ch], vol=135, pan=30),
        voice("bass", [bass_line(c, "march" if i < 8 else "boss", 36) for i, c in enumerate(drone)], vol=195),
        voice("kick", beat, vol=200),
        voice("strings", [chord_note(c, 0, 48) for c in ch], vol=95, pan=-30),
        voice("brass", [octave(m, 1) if i < 8 else octave(m, -1) for i, m in enumerate(tune)], vol=110, pan=18, accent=2),
        voice("harp", [run[i] if i >= 16 else e for i, e in enumerate(echo(tune, 2))], vol=70, pan=44, accent=4),
        voice("pad", [chord_note(c, 1, 55) for c in ch], vol=84, pan=-16),
    ]
    book.song(name, fps, True, voices)


def mouseolia_song(book, name, fps):
    """The Mouse King's tune long before he appears, on tiptoe."""
    A, B = [line(m) for m in KING_A], [line(m) for m in KING_B]
    tune = [octave(m, -1) for m in A + B] + A + [octave(m, -1) for m in B]
    ch = (KING_A_CHORDS + KING_B_CHORDS) * 2
    voices = [
        voice("pizz", tune, vol=190, pan=-12, accent=2),
        voice("reed", [harmony(tune, ch)[i] if i >= 8 else [OFF] + [HOLD] * 15 for i in range(16)], vol=100, pan=26),
        voice("bass", [bass_line(("F#", "F#") if i % 8 >= 4 else ("Bm", "Bm"), "pizz", 36) for i in range(16)], vol=165),
        voice("kick", drums(16, "king1", "king1", 16), vol=125),
        voice("strings", [chord_note(c, 0, 48) for c in ch], vol=80, pan=-30),
        voice("celesta", [octave(m, 1) if 8 <= i < 12 else [OFF] + [HOLD] * 15 for i, m in enumerate(tune)], vol=90,
              pan=34),
        voice("harp", echo(tune), vol=84, pan=44),
        voice("pad", [chord_note(c, 1, 55) for c in ch], vol=76, pan=16),
    ]
    book.song(name, fps, True, voices)


def swans_song(book, name, fps):
    th, mid = [line(m) for m in SWANS], [line(m) for m in SWANS_MID]
    tune = th + mid + th[:4] + th[4:]
    ch = SWANS_CHORDS + SWANS_MID_CHORDS + SWANS_CHORDS
    second = harmony(tune, ch)
    voices = [
        voice("reed", tune, vol=165, pan=-8, accent=1),
        voice("harp", [arp_line(c, 60, "up") for c in ch], vol=125, pan=30, accent=3),
        voice("bass", [chord_note(c, 0, 36) for c in ch], vol=165),
        voice("kick", drums(20, "swans", "swans", 12), vol=95),
        voice("strings", [chord_note(c, 1, 60) for c in ch], vol=90, pan=-32),
        voice("brass", [second[i] if i >= 8 else [OFF] + [HOLD] * 15 for i in range(20)], vol=92, pan=20),
        voice("flute", echo(tune, 4), vol=74, pan=42),
        voice("pad", [chord_note(c, 2, 55) for c in ch], vol=84, pan=-14),
    ]
    book.song(name, fps, True, voices)


def tannenbaum_song(book, name, fps):
    tune = [HOLD] * 0
    for tok in TANNENBAUM.split():
        tune += line(tok, int(tok.partition(":")[2]))
    waltz_bass, stab1, stab2, beat, pads, arps = [], [], [], [], [[], []], []
    for i, c in enumerate(TANNENBAUM_CHORDS):
        halves = [(c, 12)] if c != "Am" or i == 5 else [("Am", 8), ("D7", 4)]
        root, tones = CHORDS[halves[0][0]]
        low = 36 + root if root <= 7 else 24 + root
        last = halves[-1][0]
        waltz_bass += [low if i % 2 == 0 or low < 36 + 5 else low - 5] + [HOLD] * 5 + [OFF] + [HOLD] * 5
        lr, lt = CHORDS[last]
        def near(r, t):
            return 60 + (r + t) % 12
        stab1 += [HOLD] * 4 + [near(root, tones[0]), HOLD, OFF, HOLD, near(lr, lt[0]), HOLD, OFF, HOLD]
        stab2 += [HOLD] * 4 + [near(root, tones[1]), HOLD, OFF, HOLD, near(lr, lt[1]), HOLD, OFF, HOLD]
        beat += line("k:4 h:2 h:2 h:4" if i % 4 != 3 else "k:4 s:4 s:2 s:2", 12)
        for k in (0, 1):
            pads[k] += [near(root, tones[k + 1])] + [HOLD] * 7 + ([near(lr, lt[k + 1])] if len(halves) > 1 else [HOLD]) + [HOLD] * 3
        for j in range(12):
            r, t = (root, tones) if j < 8 else (lr, lt)
            arps.append(72 + (r + t[(j // 2) % 3]) % 12 if j % 2 == 0 else HOLD)
    n = len(tune)
    chords = [halve for c in TANNENBAUM_CHORDS for halve in [c]]
    second = flat(harmony([tune[i * 12:i * 12 + 12] for i in range(12)],
                          [(c,) if c != "Am" else ("Am", "Am", "D7") for c in chords]))
    second[5 * 12:6 * 12] = harmony([tune[60:72]], [("Am",)])[0]
    silent = [OFF] + [HOLD] * (n - 1)
    two = lambda a, b: chunk(a + b)
    e = flat(echo(chunk(tune)))
    voices = [
        voice("flute", two(tune, octave(tune, 0)), vol=190, pan=-8, accent=1),
        voice("pizz", two(stab1, stab1), vol=110, pan=28),
        voice("bass", two(waltz_bass, waltz_bass), vol=175),
        voice("kick", two(beat, beat), vol=110),
        voice("strings", two(pads[0], pads[0]), vol=84, pan=-32),
        voice("celesta", two(silent, octave(tune, 1)), vol=120, pan=30),       # the music box, second time
        voice("harp", two(e, arps), vol=76, pan=44),
        voice("reed", two(stab2, second), vol=84, pan=-24),
    ]
    book.song(name, fps, True, voices)


def build_songs():
    book = Songbook()
    # order is the cartridge's SONG_* enum
    march_song(book, "title", 8)                                   # the March
    march_song(book, "parlour", 7)                                 # chapters 1-2
    sugar_song(book, "meadow", 10)                                 # the Sugar-candy Meadow
    sugar_song(book, "rooftops", 11, lead="flute", octv=-1, beat="sugar_soft")
    march_song(book, "bonbon", 6, key=2, lead="lead_b", brass=False)   # Bonbonstown, Confectionerbury: in A
    sugar_song(book, "boss", 6, lead="lead_c", beat="boss", bass="boss")   # Dame Mouserinks
    jingle(book, "clear", 8, ["D5:2 D5:1 D5:1 E5:2 E5:2 F#5:2 D5:2 E5:4", "G5:4 D5:2 B4:2 G5:8"],
           [("G", "Em"), ("G", "G")], beat=["x:4 k:2 h:2 s:4 h:2 h:2", "x:8 -:8"])
    jingle(book, "gameover", 14, ["E5 C#5 E5:2 D#5:4 D5 B4 D5:2 C#5:4", "C5 A4 C5:2 B4:4 E4:8"],
           [("A7", "F#7"), ("Am", "Em")], beat=["-:16", "-:16"])
    march_song(book, "ending", 9, lead="lead_b")
    sugar_song(book, "board", 12, beat="sugar_soft")               # boards, names
    reeds_song(book, "hardnut", 10)                                # the Tale of the Hard Nut
    trepak_song(book, "trepak", 6)                                 # Gingerbread Town
    # added in 1.2
    king_song(book, "king", 6)                                     # the Mouse King; faster in every phase
    mouseolia_song(book, "mouseolia", 9)
    swans_song(book, "swans", 9)                                   # the Lake of Almond Milk
    tannenbaum_song(book, "tannenbaum", 9)                         # Nuremberg, the Christmas-tree Wood
    trepak_song(book, "siege", 5, key=2, lead="brass", beat="boss")    # Chocolate-town
    return book


# ---- effects: (instrument, note, frames) ... 255 ------------------------------------------
SFX = [
    ("jump", [("sfx_square", 60, 1), ("sfx_square", 64, 1), ("sfx_square", 67, 1), ("sfx_square", 72, 1),
              ("sfx_blip", 76, 2)]),
    ("double", [("sfx_square", 67, 1), ("sfx_square", 72, 1), ("sfx_square", 76, 1), ("sfx_bell", 84, 1),
                ("sfx_bell", 91, 3)]),
    ("slash", [("sfx_noise", 124, 1), ("sfx_noise", 118, 1), ("sfx_saw", 76, 1), ("sfx_saw", 70, 1),
               ("sfx_saw", 64, 2)]),
    ("nut", [("sfx_bell", 88, 2), ("sfx_bell", 95, 4)]),
    ("gold", [("sfx_bell", 72, 1), ("sfx_bell", 76, 1), ("sfx_bell", 79, 1), ("sfx_bell", 84, 1),
              ("sfx_bell", 88, 1), ("sfx_bell", 91, 1), ("sfx_bell", 96, 2), ("sfx_chime", 96, 6)]),
    ("plum", [("sfx_bell", 72, 2), ("sfx_bell", 79, 2), ("sfx_bell", 84, 2), ("sfx_chime", 88, 4)]),
    ("stomp", [("sfx_low", 84, 1), ("sfx_square", 55, 1), ("sfx_square", 62, 1), ("sfx_blip", 67, 2)]),
    ("kill", [("sfx_noise", 104, 1), ("sfx_noise", 96, 1), ("sfx_noise", 89, 2), ("sfx_rasp", 48, 2)]),
    ("hurt", [("sfx_rasp", 64, 1), ("sfx_saw", 62, 2), ("sfx_saw", 56, 2), ("sfx_saw", 50, 3)]),
    ("die", [("sfx_blip", 72, 3), ("sfx_blip", 70, 3), ("sfx_blip", 67, 3), ("sfx_blip", 64, 3),
             ("sfx_blip", 60, 3), ("sfx_blip", 55, 4), ("sfx_blip", 48, 4), ("sfx_low", 70, 8)]),
    ("box", [("sfx_noise", 86, 1), ("sfx_low", 79, 1), ("sfx_bell", 79, 2), ("sfx_bell", 84, 3)]),
    ("check", [("sfx_bell", 79, 2), ("sfx_bell", 84, 2), ("sfx_bell", 88, 2), ("sfx_chime", 91, 8)]),
    ("throw", [("sfx_saw", 66, 1), ("sfx_saw", 70, 1), ("sfx_saw", 75, 2)]),
    ("splash", [("sfx_noise", 120, 1), ("sfx_noise", 114, 2), ("sfx_noise", 106, 2), ("sfx_noise", 98, 2),
                ("sfx_noise", 90, 4)]),
    ("bosshit", [("sfx_low", 79, 2), ("sfx_rasp", 60, 1), ("sfx_saw", 52, 2), ("sfx_saw", 45, 4)]),
    ("oneup", [("sfx_bell", 72, 2), ("sfx_bell", 76, 2), ("sfx_bell", 79, 2), ("sfx_bell", 84, 2),
               ("sfx_bell", 79, 2), ("sfx_bell", 84, 2), ("sfx_chime", 88, 8)]),
    ("menu", [("sfx_blip", 84, 2)]),
    ("ok", [("sfx_bell", 79, 2), ("sfx_chime", 86, 5)]),
    ("land", [("sfx_low", 74, 2)]),
    ("bossdown", [("sfx_low", 74, 4), ("sfx_rasp", 52, 2), ("sfx_low", 70, 4), ("sfx_noise", 84, 6),
                  ("sfx_low", 64, 10), ("sfx_chime", 79, 4), ("sfx_chime", 84, 4), ("sfx_chime", 91, 10)]),
    ("peer", [("sfx_bell", 84, 2), ("sfx_bell", 88, 2), ("sfx_bell", 91, 2)]),
    # added in 1.1
    ("charge", [("sfx_rasp", 48, 2), ("sfx_low", 74, 2), ("sfx_rasp", 48, 2), ("sfx_low", 74, 2),
                ("sfx_rasp", 50, 2), ("sfx_low", 76, 3)]),
    ("squeal", [("sfx_rasp", 84, 1), ("sfx_rasp", 88, 1), ("sfx_rasp", 91, 1), ("sfx_rasp", 86, 2),
                ("sfx_rasp", 79, 3)]),
    # added in 1.2
    ("roar", [("sfx_growl", 45, 2), ("sfx_growl", 49, 2), ("sfx_growl", 52, 3), ("sfx_growl", 50, 3),
              ("sfx_growl", 46, 4), ("sfx_growl", 42, 5), ("sfx_growl", 38, 6), ("sfx_growl", 33, 9)]),
    ("quake", [("sfx_low", 88, 2), ("kick", 45, 2), ("sfx_low", 78, 3), ("sfx_low", 70, 4), ("sfx_low", 62, 7)]),
    ("crown", [("sfx_bell", 96, 1), ("sfx_bell", 91, 1), ("sfx_chime", 100, 3), ("sfx_bell", 95, 2),
               ("sfx_chime", 88, 7)]),
    ("chime", [("sfx_chime", 67, 14), ("sfx_chime", 64, 14), ("sfx_chime", 60, 14), ("sfx_chime", 55, 24)]),
]


def main():
    book = build_songs()
    inst = []
    for name, wave, width, cutoff, res, a, d, s, r in INSTRUMENTS:
        inst.append({"name": name, "sample_id": synth(wave, width, cutoff, res), "default_volume": 255,
                     "default_pan": 0, "attack": a, "decay": d, "sustain": s, "release": r})
    (ROOT / "audio").mkdir(exist_ok=True)
    (ROOT / "audio/audio.json").write_text(json.dumps({"samples": [], "instruments": inst}, indent=2) + "\n")

    pats = []
    for p in book.patterns:
        pats += p
    song_data, song_off = [], []
    for name, data in book.songs:
        song_off.append(len(song_data))
        song_data += data
    sfx_data, sfx_off = [], []
    for name, steps in SFX:
        sfx_off.append(len(sfx_data))
        for i, n, f in steps:
            sfx_data += [INST[i], n, f]
        sfx_data.append(255)
    # a drum is two sounds a tick apart: a knock, then its body (instrument, note)
    drum_kit = [INST["kick"], 64, INST["kick"], 40,         # kick
                INST["kick"], 67, INST["snare"], 116,       # snare
                INST["hat"], 125, 0, 0,                     # hat
                INST["snare"], 122, INST["crash"], 120]     # crash

    def arr(name, data, ctype="uint8_t"):
        return f"static const {ctype} {name}[{len(data)}] = {{" + ", ".join(map(str, data)) + "};"

    out = ["/* Generated by tools/build_audio.py: do not edit. */",
           f"#define MUSIC_STEPS {STEPS}", f"#define MUSIC_HOLD {HOLD}", f"#define MUSIC_OFF {OFF}",
           f"#define SONG_COUNT {len(book.songs)}", f"#define SFX_COUNT {len(SFX)}"]
    for i, (name, _) in enumerate(book.songs):
        out.append(f"#define SONG_{name.upper()} {i}")
    for i, (name, _) in enumerate(SFX):
        out.append(f"#define SFX_{name.upper()} {i}")
    out += [arr("music_patterns", pats), arr("song_data", song_data), arr("song_offsets", song_off, "uint16_t"),
            arr("sfx_data", sfx_data), arr("sfx_offsets", sfx_off, "uint16_t"), arr("drum_kit", drum_kit)]
    (ROOT / "src/gen/music.inc").write_text("\n".join(out) + "\n")
    print(f"audio: {len(INSTRUMENTS)} instruments, {len(book.patterns)} patterns ({len(pats)} bytes), "
          f"{len(book.songs)} songs ({len(song_data)} bytes), {len(SFX)} effects")
    return book


if __name__ == "__main__":
    main()
