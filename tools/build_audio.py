#!/usr/bin/env python3
"""Arrange the soundtrack of The Nuthacker for PRG32's SID-like synthesizer.

  python3 tools/build_audio.py           writes the outputs below
  python3 tools/build_audio.py --audit   also lists melody notes outside our chords

Outputs (deterministic; committed):
  audio/audio.json   the instruments, for PRG32's AUD0 packer (no samples)
  src/gen/music.inc  patterns, songs and effects for src/nh_music.h

Every tune is Tchaikovsky's, from The Nutcracker, Op. 71 (1892, public domain):
the March (No. 2) and, from the second act, the Chinese Dance (Tea), the Russian
Dance (Trepak), the Dance of the Reed Flutes, the Waltz of the Flowers and the
Dance of the Sugar Plum Fairy. No other composer's music and no melody of our own.

The melodies were read note by note, pitch and rhythm, from transcriptions: the
Chinese Dance, the Trepak, the Reed Flutes and the Waltz from the MIDI files of
the flutetunes.com arrangement of the suite (in its keys), the March and the
Sugar Plum Fairy from column-timed letter notation. Kept: the March's triplets
and dotted runs, the bass clarinet's runs, the piccolo's runs and trills in
thirty-seconds. Simplified: the Waltz's grace notes and trills are left out,
the septuplet runs of the Chinese Dance have a longer first note, and the upbeat
to the Trepak's repeat is an octave lower. The harmony under the melodies, the
basses, second voices and drums are arranged for this game's eight voices.
Everything is an oscillator: there is no sample and no recording.

Voices 6 and 7 of every song hold the echo and the second pad, the parts least
missed when a sound effect borrows them. tools/render_audio.py plays the songs
through a model of the synthesizer and measures levels and clipping.

A pattern is 16 steps, whatever the metre; a song says how many steps make a
beat. Step values: 0 hold, 1 note off, 2 kick, 3 snare, 4 hat, 5 crash; 12 and
up are MIDI notes.
"""
from __future__ import annotations

import json
import sys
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
    "Bb": (10, (0, 4, 7)), "Eb": (3, (0, 4, 7)), "F7": (5, (0, 4, 7, 10)),
}


def midi(tok):
    name, octave = tok[:-1], int(tok[-1])
    return 12 * (octave + 1) + NOTE[name]


def notes(text):
    """A line of tokens NOTE:STEPS (or k s h x for drums, - for silence, . to hold)."""
    out = []
    for tok in text.split():
        name, _, dur = tok.partition(":")
        n = int(dur or 1)
        head = {"-": OFF, ".": HOLD, "k": KICK, "s": SNARE, "h": HAT, "x": CRASH}.get(name)
        out += [midi(name) if head is None else head] + [HOLD] * (n - 1)
    return out


def bars(texts, size):
    out = []
    for t in texts:
        b = notes(t)
        if len(b) != size:
            raise SystemExit(f"bar {t!r} has {len(b)} steps, not {size}")
        out += b
    return out


def transpose(part, k):
    return [v + k if v >= 12 else v for v in part]


def dotted(text):
    """The March's running figure: dotted eighth and sixteenth, as played."""
    return " ".join(f"{n}:{(5, 1)[i % 2]}" for i, n in enumerate(text.split()))


# ---- the themes, after the transcriptions --------------------------------------------
# March, G major, 4/4, 24 steps a bar (a triplet eighth is 2). Bars 1-16.
FANFARE = ["D5:6 D5:2 D5:2 D5:2 E5:6 E5:6", "F#5:6 D5:6 E5:12"] * 2
MARCH = FANFARE + [
    dotted("E5 D5 C5 B4 A4 G4 F#4 D5"), dotted("B4 C5 B4 A4 G4 F#4 E4 G4"),
    dotted("F#4 E4 D#4 A4 G4 F#4 E4 B4"), dotted("C5 B4 A4 G4") + " D5:12",
] + FANFARE + [
    dotted("E5 D5 C5 B4 A4 G4 F#4 A4"), dotted("F#5 E5 D5 C5 B4 A4 G4 B4"),
    dotted("E5 D5 C5 E5 F#5 E5 D5 F#5"), dotted("G5 F#5 E5 F#5") + " D#5:12",
]
MARCH_CLOSE = dotted("G5 F#5 E5 F#5") + " G5:12"        # the close of the movement
MARCH_CHORDS = ["G Em", "D Em"] * 2 + ["C D7", "G Em", "B7 Em", "Am D"] + ["G Em", "D Em"] * 2 + \
    ["C D7", "D7 G", "C D7", "Em B7"]

# Dance of the Sugar Plum Fairy, E minor, 2/4, 16 steps a bar. Sixteen bars.
SUGAR_1 = ["G5:2 E5:2 G5:4 F#5:4 D#5:4", "E5:4 D5:2 D5:2 D5:4 C#5:2 C#5:2", "C#5:4 C5:2 C5:2 C5:4 B4:2 E5:2"]
SUGAR = SUGAR_1 + [
    "C5:2 E5:2 B4:4 E4 D4 C4 B3 A#3:4",
    "G4:2 E4:2 G4:4 F#4:4 C5:4", "B4:4 G5:2 G5:2 G5:4 F#5:2 F#5:2", "F#5:4 E5:2 E5:2 E5:4 D#5:2 F#5:2",
    "E5:2 F#5:2 D#5:4 B3 A3 G3 F#3 E3:4",
] + SUGAR_1 + [
    "C5:2 E5:2 B4:4 G4 F#4 E4 D4 C#4:4",
    "E5:2 C#5:2 E5:4 D#5:8", "D5:2 B4:2 D5:4 C#5:8", "C5:2 A4:2 C5:4 B4:8", "B4 D#5 B5:2 E5:12",
]
SUGAR_CHORDS = ["Em B7", "Em E7", "Am Am", "B7 F#7", "Em D7", "G Em", "Em Em Em B7", "B7 Em", "Em B7", "Em E7", "Am Am", "B7 A7",
                "A7 B7", "Bm F#7", "Am B7", "B7 Em"]

# Russian Dance (Trepak), G major, 2/4, 8 steps a bar. Bars 1-16 and the middle, 33-48.
TREPAK_1 = [
    "G5:2 G5 F#5 G5:2 G5:2", "E5:2 D5:2 C5:2 E5:2", "D5:2 D5 C#5 D5:2 D5:2", "B4:2 A4:2 G4:2 B4 D5",
    "A4:2 A4 D5 G4:2 G4 D5", "F#4:2 F#4 D5 A4:2 A4 D5",
]
TREPAK = TREPAK_1 + ["B4:2 B4 D5 G4:2 G4 D5", "A4:2 G4:2 A4 D5 E5 F#5"] + TREPAK_1 + ["B4:2 B4 D5 A4:2 A4 D5"]
TREPAK_LAST = ["G4:2 E4:2 G4:4", "G4:2 E4:2 G4 D5 E5 F#5"]      # bar 32, and 16 with its upbeat
TREPAK_CHORDS = ["G", "C", "G", "G", "D7 G", "D7", "G", "D7", "G", "C", "G", "G", "D7 G", "D7", "G D7", "G"]
TREPAK_MID = [
    "D5:3 C#5 D5:2 C5:2", "B4:4 E4:4", "A4:3 G#4 A4:2 G4:2", "F#4:4 B3:4",
    "E4:2 E4 D4 F#4:2 F#4 E4", "G4:2 G4 F#4 G#4:2 G#4 E4", "A4 B4 C#5 D5 E5 Eb5 E5 F5", "F#5:2 F#5 D5 A4:4",
    "D5:2 D5 C#5 D5:2 C5:2", "B4:4 E4:4", "A4:2 A4 G#4 A4:2 G4:2", "F#4:4 B3:4",
    "E4:2 E4 D4 F#4:2 F#4 E4", "G4:2 G4 F#4 G#4:2 G#4 F#4", "A4:2 A4 G4 B4:2 B4 A4", "C#5:2 C#5 B4 D5:2 D4:2",
]
TREPAK_MID_CHORDS = ["G", "Em", "Am", "B7", "C D", "Em E7", "A7", "D", "G", "Em", "Am", "B7", "C D", "Em E7", "D G", "A7 D"]

# Dance of the Reed Flutes, D major, 2/4, 16 steps a bar. Bars 1-24.
REEDS_1 = ["D5:2 C#5:2 D5:2 C#5:2 D5:4 C#5:4", "E5:4 D5 F#5 A5 D6 F#6:8", "G6:2 F#6:2 G6:2 F#6:2 E6:2 D6:2 A5:2 F#5:2",
           "D5:7 D6 C#6:8", "B5:2 B4:2 B4:2 B4 C#5 B4:4 A4:4"]
REEDS = REEDS_1 + [
    REEDS_1[4], "D6:2 D5:2 D5:2 D5:2 D5:2 C#5:2 E5:2 D5:2", "D5:2 C#5:2 B4:2 A4:2 G6:4 E6 C#6 G5 E5",
] + REEDS_1 + [
    "D6:2 D5:2 D5:2 D5 E5 D5:4 C#5:4", "F#6:2 F#5:2 F#5:2 F#5:2 F#5:2 E5:2 F#5:2 E5:2",
    "A5:2 G#5:2 A5:2 G#5:2 B5:2 A5:2 B5:2 A5:2", "G5:12 E5:4", "C5:4 C#5:4 F#5:6 E5:2", "E5:12 C#5:4",
    "A4:4 B4:4 D5:6 C#5:2", "C#5:16", "A4:8 E4:8", "A4:2 B4:2 C5:2 C#5:2 A4:2 B4:2 C5:2 C#5:2",
    "E6 D6 C#6 B5 A5 G5 F#5 E5 E5 D5 C#5 B4 A4 G4 F#4 E4",
]
REEDS_CHORDS = ["D", "D", "Em D", "D A7", "Em Em Em A7", "Em Em Em A7", "D", "D A7", "D", "D", "Em D", "D A7", "Em Em Em A7",
                "D D D A7", "F#m", "A E7", "A7", "A7", "A", "A7", "A", "A", "A", "A7"]

# The same dance's middle section, the brass in F sharp minor (bars 41-56), at 8
# steps a bar: the Mouse King's march. Bars 49-56 are 41-48 an octave up.
KING = [
    "F#4 F#4 F#4 G#4 A4 A4 A4 B4", "C#5 C#5 C#5 D5 C#5 C#5 C#5 B4", "A4 A4 A4 B4 A4 A4 A4 G#4",
    "F#4 F#4 F#4 G#4 F#4 F#4 F#4 G#4", "F#4 F#4 F#4 G#4 A4 A4 A4 B4", "C#5 C#5 C#5 D5 C#5 C#5 C#5 B4",
    "A4 A4 A4 B4 A4 A4 A4 G#4", "F#4 F#4 F#4 G#4 F#4 A4 C#5 F5",
]
KING_CHORDS = ["F#m", "C#7", "F#m", "F#m", "F#m", "C#7", "F#m", "F#m C#7"]

# Waltz of the Flowers, D major, 3/4, 6 steps a bar: the horns' theme with the
# clarinet's answer (bars 1-32) and the strings' theme (33-48).
WALTZ_1 = ["A4:2 D5:2 F#5:2", "G5:6", "F#5:6", ".:6", "A4:2 D5:2 F#5:2", "G5:2 F#5:4", "A5:4 D5:2"]
WALTZ = WALTZ_1 + [
    ".:2 A4 B4 C#5 D5", "Eb5 F#5 Eb5 F#5 E5:2", ".:2 C5 D5 Eb5 E5", "F#5 A5 F#5 A5 G5:2", ".:2 E5 F#5 G5 A5",
    "Bb5 C#6 B5 Bb5 B5 C#6", "E6 D6 C#6 D6 B5 G5", "F#5:4 E5:2", ".:1 Eb5 D5 C#5 B4 Bb4",
] + WALTZ_1 + [
    ".:2 D4 E4 F#4 G#4", "A4 B4 G#4 B4 A4:2", ".:2 F#4 G#4 A4 B4", "C#5 D5 C5 D5 C#5:2", ".:2 C5 C#5 Eb5 F5",
    "F#5 G#5 A5 F5 G#5 F#5", "A5 F5 G#5 F#5 A5 F#5", "A5 F#5 A5 F#5 A5 F5", "F#5 A4 B4 C#5 D5 E5",
]
WALTZ_CHORDS = ["D", "A7", "D", "D", "D", "A7", "D", "D", "B7", "Em", "D7", "G", "G", "Em", "D A7 A7", "A7",
                "D", "A7", "D", "D", "D", "A7", "D", "D", "A", "A", "A", "C#7", "F#m", "F#m", "F#m", "A7"]
WALTZ_B = [
    "F#5:4 C#5:2", "E5:4 B4:2", "D5:4 G4:2", "C#6:2 C6:2 C#6:2", "G5:4 D5:2", "F#5:4 C#5:2", "E5:4 A4:2",
    "D6:2 C#6:2 D6:2", "F#5:4 C#5:2", "E5:4 B4:2", "D5:4 G4:2", "C#6:2 C6:2 C#6:2", "G5:4 D5:2", "G5:4 Eb5:2",
    "G5:4 E5:2", "A5 A4 B4 C#5 D5 E5",
]
WALTZ_B_CHORDS = ["D", "Em", "G", "A7", "G", "D", "A7", "D", "D", "Em", "G", "A7", "G", "Eb", "Em", "A7"]

# Chinese Dance (Tea), B flat major, 4/4, 32 steps a bar: the flute's phrases and
# the strings' pizzicato answers, bars 3-18 with their upbeats.
TEA_RUN = "Bb5:2 C6 D6 Eb6 F6 G6 A6"
TEA_FALL = "G6:2 F6 Eb6 D6:2 C6 Bb5"
TEA_1 = ["Bb6:8 A6:4 G6:4 " + "F6 G6 " * 7 + "E6 F6", "G6:8 F6:9 D6:2 Bb5 F5:2 D5:2 Bb4:4 Bb5:4",
         "C5:4 C6:4 A4:4 A5:4 F4:4 F5:4 C5:4 C6:4"]
TEA_2 = ["A5:8 G5:4 A5:4 F5 G5 F5 G5 F5 G5 E5 F5 G5:4 A5:4",
         "Bb5:8 Bb4:9 D5:2 F5 Bb5:2 D6:2 F6:4 F5:4", "G4:4 G5:4 G#4:4 G#5:4 A4:4 A5:4 D5:4 D6:4"]
TEA = TEA_1 + ["D5:4 D6:4 Bb4:4 Bb5:4 F4:4 F5:4 " + TEA_RUN] + TEA_1 + ["D5:4 D6:4 Bb4:4 Bb5:4 F4:4 F5:4 " + TEA_FALL] + \
    TEA_2 + ["C5:4 C6:4 Bb4:4 Bb5:4 F4:4 F5:4 " + TEA_FALL] + \
    TEA_2 + ["C5:4 C6:4 Bb4:4 Bb5:4 F4:4 F5:4 " + TEA_RUN]
TEA_CHORDS = ["Bb", "Bb", "F7", "Bb"] * 2 + ["F7", "Bb", "Eb Eb F7 Bb", "F7 Bb Bb Bb"] * 2


# ---- arranging ---------------------------------------------------------------------
class Score:
    """A melody over chords: `beat` steps a beat, `size` steps a bar."""

    def __init__(self, tune, chords, beat, size):
        self.tune, self.beat, self.size = tune, beat, size
        self.chord = []                         # the chord name of every step
        for c in chords:
            names = c.split()
            assert size % len(names) == 0, c
            for n in names:
                self.chord += [n] * (size // len(names))
        assert len(self.chord) == len(tune), (len(self.chord), len(tune))
        self.n = len(tune)

    def __add__(self, other):
        s = Score([], [], self.beat, self.size)
        s.tune, s.chord = self.tune + other.tune, self.chord + other.chord
        s.n = len(s.tune)
        return s

    def spans(self):
        """(start, length, chord) wherever the harmony changes."""
        out = []
        for i, c in enumerate(self.chord):
            if i and c == self.chord[i - 1]:
                out[-1][1] += 1
            else:
                out.append([i, 1, c])
        return out

    def second(self, low=3):
        """A second voice under the melody: the nearest chord note at least a third below."""
        out = []
        for v, name in zip(self.tune, self.chord):
            if v >= 12:
                root, tones = CHORDS[name]
                v -= low
                while (v - root) % 12 not in tones:
                    v -= 1
            out.append(v)
        return out

    def pad(self, which, start):
        """One long note a chord, moving as little as it can from chord to chord."""
        out, last = [HOLD] * self.n, start
        for at, _, name in self.spans():
            root, tones = CHORDS[name]
            pool = [root + tones[(which + k) % len(tones)] for k in ((0, 1) if len(tones) == 4 else (0,))]
            pool += [root + t for t in tones]
            best = min((m for m in range(start - 7, start + 8) if (m - root) % 12 in [(p - root) % 12 for p in pool]),
                       key=lambda m: (abs(m - last), m))
            if best != last or at == 0:
                out[at] = best
            last = best
        return out

    def low_root(self, i, low=36):
        r = low + CHORDS[self.chord[i]][0]
        return r - 12 if r > low + 7 else r

    def bass(self, style, low=36):
        out = [HOLD] * self.n
        half = max(1, self.beat // 2)
        for i in range(0, self.n, self.beat):
            r, k = self.low_root(i, low), i // self.beat
            if style == "waltz":
                if i % self.size == 0:
                    out[i] = r
                    out[i + self.beat + half] = OFF
            elif style == "battle":             # eighths, the octave on the off beat
                out[i], out[i + half] = r, r + 12 if k % 2 == 0 else r + 7
            else:                               # root and fifth, staccato
                changed = i == 0 or self.chord[i] != self.chord[i - self.beat]
                out[i] = r if changed or k % 2 == 0 else r + 7
                out[i + half] = OFF
        return out

    def drone(self, root):
        """The bassoons' unbroken B flat and F of the Chinese Dance."""
        half = self.beat // 2
        return ([root] + [HOLD] * (half - 1) + [root + 7] + [HOLD] * (half - 1)) * (self.n // self.beat)

    def stabs(self, which, base=60):
        """The accompanying chords: off the beat, or on two and three of a waltz."""
        out = [HOLD] * self.n
        half = max(1, self.beat // 2)
        for i in range(0, self.n, self.beat):
            root, tones = CHORDS[self.chord[i]]
            note = base + (root + tones[which % len(tones)]) % 12
            if self.size == 3 * self.beat:
                if i % self.size:
                    out[i], out[i + half] = note, OFF
            else:
                out[i + half] = note
                if half > 1:
                    out[i + half + max(1, half // 2)] = OFF
        return out

    def arpeggio(self, every, base=60, wave=True):
        out = [HOLD] * self.n
        for k, i in enumerate(range(0, self.n, every)):
            root, tones = CHORDS[self.chord[i]]
            scale = sorted(base + (root + t) % 12 for t in tones)
            scale.append(scale[0] + 12)
            order = list(range(len(scale))) + (list(range(len(scale) - 2, 0, -1)) if wave else [])
            out[i] = scale[order[k % len(order)]]
        return out

    def drums(self, beat, fill=None, section=8):
        """A bar of drums repeated, a fill every fourth bar, a crash at each section."""
        b, f = notes(beat), notes(fill or beat)
        assert len(b) == len(f) == self.size, (len(b), len(f), self.size)
        out = []
        for i in range(self.n // self.size):
            d = list(f if i % 4 == 3 else b)
            if i % section == 0 and fill:
                d[0] = CRASH
            out += d
        return out


def only(part, *spans):
    """The part inside these fractions of the song, and silence elsewhere."""
    n = len(part)
    out = [HOLD] * n
    for a, b in spans:
        a, b = round(a * n), round(b * n)
        out[a:b] = part[a:b]
        if b < n:
            out[b] = OFF
    if out[0] == HOLD:
        out[0] = OFF
    return out


class Songbook:
    def __init__(self):
        self.patterns, self.index, self.data = [], {}, []
        self.offsets, self.songs = {}, []

    def pat(self, steps):
        """The number of a pattern and its transposition: a bar that is another
        one moved up or down is stored once."""
        first = next((v for v in steps if v >= 12), 0)
        key = tuple(v - first + 200 if v >= 12 else v for v in steps)
        found = self.index.setdefault(key, [])
        for n, base in found:
            if -32 <= first - base < 32:
                return n, first - base
        found.append((len(self.patterns), first))
        self.patterns.append(list(steps))
        assert len(self.patterns) <= 1024
        return len(self.patterns) - 1, 0

    def score(self, name, beat, loop, voices):
        """Store one arrangement; voice 6 may be an echo of voice 0 (no part of its own)."""
        n = len(voices[0]["part"])
        assert n % STEPS == 0 and n // STEPS < 256, (name, n)
        self.offsets[name] = len(self.data)
        self.data += [beat, n // STEPS, len(voices), 1 if loop else 0]
        for v in voices:
            self.data += [v["inst"], v["vol"], v["pan"] & 255, v["swing"], v["sweep"], v["accent"], v["echo"]]
            if v["echo"]:
                continue
            assert len(v["part"]) == n, (name, len(v["part"]), n)
            for i in range(0, n, STEPS):
                p, k = self.pat(v["part"][i:i + STEPS])
                self.data += [p & 255, (p >> 8) << 6 | (k & 63)]    # number: 10 bits, transposition: 6

    def song(self, name, score, speed, key=0, lead=None, lead_key=0, mute=()):
        """A song is an arrangement at a speed (sixtieths of a second a step), in a
        key, with its own lead instrument, and with some voices silent."""
        self.songs.append((name, [self.offsets[score] & 255, self.offsets[score] >> 8, speed, key & 255,
                                  255 if lead is None else INST[lead], lead_key & 255, sum(1 << v for v in mute)]))


def voice(inst, part, vol=200, pan=0, swing=0, sweep=1, accent=0, echo=0):
    """accent 0..8: how much softer the notes off the beat are; echo: steps behind voice 0."""
    return dict(inst=INST[inst], part=part, vol=vol, pan=pan, swing=swing, sweep=sweep, accent=accent, echo=echo)


def echo(inst, steps, vol, pan=42):
    return voice(inst, None, vol=vol, pan=pan, echo=steps)


SCORES = {}


def march(book):
    A = Score(bars(MARCH, 24), MARCH_CHORDS, 6, 24)
    B = Score(bars(MARCH[:-1] + [MARCH_CLOSE], 24), MARCH_CHORDS[:-1] + ["D7 G"], 6, 24)
    s = SCORES["march"] = A + B
    second = s.second()
    # the winds answer in octaves the second time
    octaves = second[:s.n // 2] + transpose(s.tune, 12)[s.n // 2:]
    book.score("march", 6, True, [
        voice("lead_a", s.tune, vol=170, pan=-8, sweep=3, accent=2),
        voice("pizz", s.stabs(1), vol=125, pan=30),
        voice("bass", s.bass("march"), vol=190),
        voice("kick", s.drums("k:6 h:6 s:6 h:6", "k:6 s:2 s:2 s:2 s:6 s:3 s:3"), vol=175),
        voice("strings", s.pad(1, 64), vol=84, pan=-34),
        voice("brass", second, vol=105, pan=20, accent=2),
        echo("celesta", 4, 62),
        voice("celesta", only(octaves, (.5, 1)), vol=100, pan=-20, accent=2),
    ])


def sugar(book):
    A = Score(bars(SUGAR, 16), SUGAR_CHORDS, 8, 16)
    s = SCORES["sugar"] = A + A
    book.score("sugar", 8, True, [
        voice("celesta", s.tune, vol=235, pan=-6, swing=8, accent=1),
        voice("pizz", s.stabs(1), vol=105, pan=30),
        voice("pizz", s.bass("march", 40), vol=185),
        voice("kick", s.drums("h:8 h:4 h:4"), vol=70),
        voice("strings", s.pad(2, 59), vol=84, pan=-28),
        voice("flute", only(s.second(), (.5, 1)), vol=100, pan=-30, accent=1),
        echo("harp", 6, 80),
        voice("pad", s.pad(1, 66), vol=70, pan=22),
    ])
    s = A
    book.score("boss", 8, True, [               # Dame Mouserinks: the same dance, furious
        voice("lead_c", s.tune, vol=165, pan=-6, accent=2),
        voice("pizz", s.stabs(1), vol=125, pan=30),
        voice("bass", s.bass("battle"), vol=190),
        voice("kick", s.drums("k:4 h:2 h:2 s:4 k:2 h:2", "k:4 s:2 k:2 s:2 s:2 s:2 s:2"), vol=185),
        voice("strings", s.pad(2, 59), vol=90, pan=-28),
        voice("brass", s.second(), vol=105, pan=20, accent=2),
        echo("harp", 6, 76),
        voice("pad", s.pad(1, 66), vol=72, pan=-14),
    ])


def trepak(book):
    first = Score(bars(TREPAK + TREPAK_LAST[:1], 8), TREPAK_CHORDS, 4, 8)
    again = Score(bars(TREPAK + TREPAK_LAST[1:], 8), TREPAK_CHORDS, 4, 8)
    mid = Score(bars(TREPAK_MID, 8), TREPAK_MID_CHORDS, 4, 8)
    s = SCORES["trepak"] = again + first + mid
    high = transpose(s.tune, 12)
    book.score("trepak", 4, True, [
        voice("lead_a", s.tune, vol=165, pan=-8, sweep=3, accent=3),
        voice("balalaika", s.stabs(1), vol=135, pan=32),
        voice("bass", s.bass("march"), vol=190),
        voice("kick", s.drums("k:2 h h s:2 h h", "k:2 s s s s s s"), vol=185),
        voice("balalaika", s.second(), vol=115, pan=-34, swing=10, accent=3),
        voice("strings", s.pad(1, 64), vol=80, pan=-20),
        echo("harp", 2, 60),
        voice("celesta", only(high, (1 / 3, 2 / 3)), vol=100, pan=20, accent=3),
    ])


def reeds(book):
    s = SCORES["reeds"] = Score(bars(REEDS, 16), REEDS_CHORDS, 8, 16)
    book.score("reeds", 8, True, [
        voice("reed", s.tune, vol=170, pan=-12, accent=2),
        voice("pizz", s.stabs(1), vol=100, pan=26),
        voice("pizz", s.bass("march", 40), vol=170, pan=8),
        voice("kick", s.drums("h:8 h:4 h:4"), vol=75),
        voice("reed", s.second(), vol=108, pan=30, accent=2),       # the flutes in thirds
        voice("strings", s.pad(1, 64), vol=78, pan=-32),
        echo("celesta", 6, 60),
        voice("pad", s.pad(0, 54), vol=80, pan=-10),
    ])


def waltz(book):
    A = Score(bars(WALTZ, 6), WALTZ_CHORDS, 2, 6)
    B = Score(bars(WALTZ_B, 6), WALTZ_B_CHORDS, 2, 6)
    s = SCORES["waltz"] = A + B
    book.score("waltz", 2, True, [
        voice("strings", s.tune, vol=190, pan=-8, accent=0),
        voice("pizz", s.stabs(1), vol=110, pan=28),
        voice("bass", s.bass("waltz"), vol=180),
        voice("kick", s.drums("k:2 h:2 h:2"), vol=95),
        voice("harp", s.arpeggio(1, 60), vol=92, pan=34, accent=2),
        voice("flute", only(s.second(), (1 / 3, 1)), vol=105, pan=-28),
        echo("celesta", 1, 74),
        voice("pad", s.pad(2, 57), vol=84, pan=-14),
    ])


def tea(book):
    s = SCORES["tea"] = Score(bars(TEA, 32), TEA_CHORDS, 8, 32)
    book.score("tea", 8, True, [
        voice("flute", s.tune, vol=200, pan=-8, accent=1),
        voice("pizz", s.stabs(1), vol=125, pan=28),
        voice("reed", s.drone(46), vol=120, pan=-20),
        voice("kick", s.drums("h:8 h:4 h:4 h:8 h:4 h:4"), vol=80),
        voice("pizz", s.bass("march", 40), vol=150, pan=10),
        voice("celesta", s.second(), vol=80, pan=30, accent=2),     # the glockenspiel
        echo("harp", 6, 62),
        voice("pad", s.pad(1, 62), vol=62, pan=14),
    ])


def king(book):
    A = Score(bars(KING, 8), KING_CHORDS, 4, 8)
    low, high = transpose(A.tune, -12), Score(transpose(A.tune, 12), KING_CHORDS, 4, 8)
    creep = Score(low, KING_CHORDS, 4, 8)
    mid = Score(transpose(bars(TREPAK_MID[8:], 8), 2), ["A", "F#m", "Bm", "C#7", "D E", "F#m F#7", "E A", "B C#7"], 4, 8)
    s = SCORES["king"] = creep + A + mid + high
    n = s.n
    kit = (creep.drums("k:4 h:2 h:2", "k:4 s:2 s:2") + A.drums("k:2 h:2 s:2 h:2", "k:2 s s s s s s") +
           mid.drums("k:2 h h s:2 h h", "k:2 s s s s s s") + high.drums("k h s h k k s h", "k s s s s s s s", 4))
    book.score("king", 4, True, [
        voice("lead_c", s.tune, vol=165, pan=-6, accent=3),
        voice("pizz", s.stabs(1), vol=135, pan=30),
        voice("bass", s.bass("battle"), vol=195),
        voice("kick", kit, vol=200),
        voice("strings", s.pad(1, 57), vol=95, pan=-30),
        voice("brass", transpose(s.second(), 12)[:n // 4] + s.second()[n // 4:3 * n // 4] + A.tune, vol=118, pan=18, accent=3),
        echo("harp", 2, 70),
        voice("pad", s.pad(0, 50), vol=88, pan=-16),
    ])


def jingles(book):
    s = Score(bars(FANFARE[:2] + [MARCH_CLOSE, "G5:24"], 24), ["G Em", "D Em", "D7 G", "G"], 6, 24)
    s.tune[72:] = [HOLD] * 24
    book.score("clear", 6, False, [
        voice("lead_a", s.tune, vol=170, sweep=3, accent=2),
        voice("brass", s.second(), vol=115, pan=20),
        voice("bass", s.bass("march")[:66] + [HOLD] * 30, vol=190),
        voice("kick", notes("x:6 k:6 s:6 h:6 k:6 s:6 s:6 s:2 s:2 s:2 k:6 s:6 x:12 .:24"), vol=185),
        voice("strings", s.pad(1, 64), vol=90, pan=-24),
        voice("celesta", transpose(s.tune, 12), vol=90, pan=30),
        voice("pad", s.pad(2, 57), vol=80, pan=-10),
    ])
    s = Score(bars(SUGAR[12:], 16), SUGAR_CHORDS[12:], 8, 16)     # the fairy's last bars
    book.score("gameover", 8, False, [
        voice("celesta", s.tune, vol=220, accent=1),
        voice("reed", s.second(), vol=95, pan=20),
        voice("pizz", s.bass("march", 40), vol=170),
        voice("strings", s.pad(1, 64), vol=100, pan=-24),
        voice("pad", s.pad(2, 57), vol=90, pan=-10),
    ])


def build_songs():
    book = Songbook()
    for arrange in (march, sugar, trepak, reeds, waltz, tea, king, jingles):
        arrange(book)
    # name, arrangement, sixtieths of a second a step; the order is the cartridge's SONG_* enum
    book.song("title", "march", 4)
    book.song("parlour", "march", 4, key=-2, lead="lead_b")         # chapters 1-2
    book.song("mouseolia", "king", 9, lead="pizz", lead_key=12, mute=(3, 5))     # on tiptoe
    book.song("hardnut", "reeds", 6)
    book.song("nuremberg", "tea", 4)
    book.song("rooftops", "sugar", 6, lead="flute", lead_key=-12, mute=(5,))
    book.song("meadow", "sugar", 5)
    book.song("wood", "waltz", 11, key=5, lead="celesta", mute=(4,))            # a music box
    book.song("lake", "waltz", 10)
    book.song("trepak", "trepak", 6)                                # Gingerbread Town
    book.song("bonbon", "march", 4, key=2, lead="reed")             # Bonbonstown, Confectionerbury
    book.song("siege", "trepak", 5, key=2, lead="brass")            # Chocolate-town
    book.song("boss", "boss", 3)                                    # Dame Mouserinks
    book.song("king", "king", 6)                                    # faster in every phase
    book.song("clear", "clear", 4)
    book.song("gameover", "gameover", 7)
    book.song("ending", "waltz", 9, lead="brass", lead_key=0)
    book.song("board", "sugar", 6, mute=(3,))
    return book


def audit():
    """Melody notes on the beat that our chord does not hold: suspensions, or mistakes."""
    for name, s in SCORES.items():
        bad = []
        for i in range(0, s.n, s.beat):
            root, tones = CHORDS[s.chord[i]]
            if s.tune[i] >= 12 and (s.tune[i] - root) % 12 not in tones:
                names = [k for k, v in NOTE.items() if v == s.tune[i] % 12]
                bad.append(f"{i // s.size + 1}.{i % s.size // s.beat + 1} {names[0]}/{s.chord[i]}")
        print(f"{name}: {len(bad)} of {sum(1 for i in range(0, s.n, s.beat) if s.tune[i] >= 12)}:", ", ".join(bad))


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

    # a pattern is stored as the mask of the steps where something happens, then those values
    pats, pat_off = [], []
    for p in book.patterns:
        mask = sum(1 << i for i, v in enumerate(p) if v != HOLD)
        pat_off.append(len(pats))
        pats += [mask & 255, mask >> 8] + [v for v in p if v != HOLD]
    song_data = book.data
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
    out += [arr("music_patterns", pats), arr("pattern_offsets", pat_off, "uint16_t"),
            arr("song_data", song_data),
            f"static const uint8_t songs[{len(book.songs)}][7] = {{" +
            ", ".join("{" + ", ".join(map(str, d)) + "}" for _, d in book.songs) + "};",
            arr("sfx_data", sfx_data), arr("sfx_offsets", sfx_off, "uint16_t"), arr("drum_kit", drum_kit)]
    (ROOT / "src/gen/music.inc").write_text("\n".join(out) + "\n")
    print(f"audio: {len(INSTRUMENTS)} instruments, {len(book.patterns)} patterns ({len(pats) + 2 * len(pat_off)} bytes), "
          f"{len(book.songs)} songs ({len(song_data)} bytes), {len(SFX)} effects")
    if "--audit" in sys.argv:
        audit()
    return book


if __name__ == "__main__":
    main()
