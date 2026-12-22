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
game. Everything is an oscillator: there is no sample and no recording.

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
    ("lead_a", PULSE, 3, 15, 2, 2, 70, 160, 34),
    ("lead_b", PULSE, 5, 15, 2, 2, 70, 160, 34),
    ("lead_c", PULSE, 7, 15, 2, 2, 70, 160, 34),
    ("brass", SAW, 8, 11, 2, 6, 80, 170, 40),
    ("celesta", TRI, 8, 15, 0, 0, 62, 40, 60),
    ("bass", TRI, 8, 12, 1, 0, 70, 120, 24),
    ("pizz", PULSE, 4, 12, 1, 0, 40, 0, 16),
    ("kick", NOISE, 8, 2, 3, 0, 40, 0, 10),
    ("snare", NOISE, 8, 13, 0, 0, 30, 0, 12),
    ("hat", NOISE, 8, 15, 0, 0, 14, 0, 6),
    ("pad", TRI, 8, 13, 0, 30, 80, 180, 80),
    ("flute", TRI, 8, 15, 1, 10, 60, 190, 40),
    ("strings", SAW, 8, 9, 1, 20, 90, 170, 60),
    ("crash", NOISE, 8, 11, 1, 0, 110, 0, 60),
    ("sfx_blip", PULSE, 4, 15, 1, 0, 34, 0, 10),
    ("sfx_bell", TRI, 8, 15, 0, 0, 70, 0, 50),
    ("sfx_noise", NOISE, 8, 12, 1, 0, 40, 0, 16),
    ("sfx_low", NOISE, 8, 4, 3, 0, 60, 0, 24),
    ("sfx_saw", SAW, 8, 12, 3, 0, 36, 0, 14),
    # added in 1.1
    ("reed", PULSE, 6, 11, 2, 8, 60, 170, 36),         # the reed flutes (mirlitons)
    ("balalaika", PULSE, 2, 14, 1, 0, 30, 30, 20),     # plucked, for the Trepak
    ("sfx_square", PULSE, 8, 14, 1, 0, 24, 0, 8),
    ("sfx_chime", TRI, 8, 15, 0, 0, 150, 0, 120),      # the clock striking midnight
    ("sfx_rasp", PULSE, 1, 9, 3, 0, 40, 0, 16),        # squeals and gallops
]
INST = {row[0]: i for i, row in enumerate(INSTRUMENTS)}

CHORDS = {
    "G": (7, (0, 4, 7)), "Em": (4, (0, 3, 7)), "C": (0, (0, 4, 7)), "Am": (9, (0, 3, 7)), "D": (2, (0, 4, 7)),
    "D7": (2, (0, 4, 7, 10)), "B7": (11, (0, 4, 7, 10)), "E7": (4, (0, 4, 7, 10)), "A7": (9, (0, 4, 7, 10)),
    "F#7": (6, (0, 4, 7, 10)), "B": (11, (0, 4, 7)), "Bm": (11, (0, 3, 7)), "A": (9, (0, 4, 7)),
    "E": (4, (0, 4, 7)), "Cm": (0, (0, 3, 7)), "F": (5, (0, 4, 7)), "Dm": (2, (0, 3, 7)),
    "F#m": (6, (0, 3, 7)), "C#7": (1, (0, 4, 7, 10)), "C#m": (1, (0, 3, 7)), "G#7": (8, (0, 4, 7, 10)),
    "E7x": (4, (0, 4, 7, 10)),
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
        key = tuple(steps)
        if key not in self.index:
            self.index[key] = len(self.patterns)
            self.patterns.append(list(steps))
        return self.index[key]

    def song(self, name, fps, loop, voices):
        """voices: list of dicts with inst, vol, pan, swing, sweep, bars: [steps,...]."""
        bars = len(voices[0]["bars"])
        for v in voices:
            assert len(v["bars"]) == bars, (name, len(v["bars"]), bars)
        data = [fps, bars, len(voices), 1 if loop else 0]
        for v in voices:
            data += [v["inst"], v.get("vol", 200), v.get("pan", 0) & 255, v.get("swing", 0), v.get("sweep", 1),
                     0, 0]
            for steps in v["bars"]:
                data += [self.pat(steps), 0]
        self.songs.append((name, data))


def voice(inst, bars, vol=200, pan=0, swing=0, sweep=1):
    return dict(inst=INST[inst], bars=bars, vol=vol, pan=pan, swing=swing, sweep=sweep)


def march_song(book, name, fps, key=0, full=True, game=True, lead="lead_a"):
    A = [transpose(line(m), key) for m in MARCH]
    end = transpose(line(MARCH_END), key)
    mid = [transpose(line(m), key) for m in MARCH_MID]
    form_mel = A + mid + A[:7] + [end]
    form_ch = MARCH_CHORDS + MARCH_MID_CHORDS + MARCH_CHORDS[:7] + [("G", "G")]
    if not full:
        form_mel, form_ch = A[:7] + [end], MARCH_CHORDS[:7] + [("G", "G")]
    ch_t = lambda pair: tuple(transpose_chord(c, key) for c in pair)
    chords = [ch_t(p) for p in form_ch]
    bars = len(form_mel)
    drums = [line(DRUMS["march_fill"] if (i % 4 == 3) else DRUMS["march"]) for i in range(bars)]
    drums[0] = line(DRUMS["crash"])
    voices = [
        voice(lead, form_mel, vol=210, pan=-10, sweep=3),
        voice("pizz", [arp_line(c, 60, "chord") for c in chords], vol=150, pan=28),
        voice("bass", [bass_line(c, "march") for c in chords], vol=230),
        voice("kick", drums, vol=210),
        voice("strings", [chord_note(c, 1, 60) for c in chords], vol=120, pan=-30),
        voice("celesta", [octave(m, 1) if i % 8 in (2, 3, 6, 7) else line("-:16") for i, m in enumerate(form_mel)],
              vol=110, pan=34, swing=12),
    ]
    if not game:   # the title and the ending have all eight voices
        voices += [voice("brass", [octave(m, -1) if i % 8 in (0, 1, 4, 5) else line("-:16")
                                   for i, m in enumerate(form_mel)], vol=130, pan=20),
                   voice("pad", [chord_note(c, 2, 55) for c in chords], vol=110, pan=-20)]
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


def sugar_song(book, name, fps, key=0, lead="celesta", octv=0, drums="sugar", game=True, bass="pizz"):
    mel = [octave(transpose(line(m), key), octv) for m in SUGAR]
    chords = [tuple(transpose_chord(c, key) for c in p) for p in SUGAR_CHORDS]
    form = list(range(8)) + [0, 1, 2, 3, 6, 7, 4, 5]
    bars = len(form)
    voices = [
        voice(lead, [mel[i] for i in form], vol=220, pan=-6, swing=8),
        voice("pizz", [arp_line(chords[i], 64, "up") for i in form], vol=110, pan=30),
        voice("bass", [bass_line(chords[i], bass, 40 if bass != "boss" else 36) for i in form], vol=220),
        voice("kick", [line(DRUMS[drums]) for _ in range(bars)], vol=160),
        voice("flute", [octave(mel[i], -1) if k % 4 >= 2 else line("-:16") for k, i in enumerate(form)],
              vol=120, pan=-32),
        voice("pad", [chord_note(chords[i], 1, 55) for i in form], vol=100, pan=24),
    ]
    if not game:
        voices += [voice("strings", [chord_note(chords[i], 2, 60) for i in form], vol=90, pan=-24),
                   voice("lead_b", [octave(mel[i], -1) if k >= 8 else line("-:16") for k, i in enumerate(form)],
                         vol=120, pan=40)]
    book.song(name, fps, True, voices)


def jingle(book, name, fps, mel, chords, loop=False, drums=None):
    voices = [
        voice("lead_a", [line(m) for m in mel], vol=220, sweep=3),
        voice("brass", [octave(line(m), -1) for m in mel], vol=150, pan=20),
        voice("bass", [bass_line(c, "march") for c in chords], vol=220),
        voice("kick", [line(d) for d in (drums or ["x:4 . . . . . . . . . . . .", "-:16"][:len(mel)])], vol=200),
        voice("pad", [chord_note(c, 1, 60) for c in chords], vol=120, pan=-20),
        voice("celesta", [octave(line(m), 1) for m in mel], vol=100, pan=30),
    ]
    book.song(name, fps, loop, voices)


def trepak_song(book, name, fps):
    mel = [line(m) for m in TREPAK]
    form = list(range(8)) * 2
    ch = [TREPAK_CHORDS[i] for i in form]
    drums = [line("k:2 h:2 s:2 h:2 k:2 h:2 s:2 h h") if k % 4 != 3 else line(DRUMS["march_fill"])
             for k in range(len(form))]
    drums[0] = line(DRUMS["crash"])
    drums[8] = line(DRUMS["crash"])
    voices = [
        voice("lead_a", [mel[i] for i in form], vol=215, pan=-8, sweep=3),
        voice("balalaika", [arp_line(c, 60, "chord") for c in ch], vol=160, pan=30),
        voice("bass", [bass_line(c, "march") for c in ch], vol=230),
        voice("kick", drums, vol=210),
        voice("balalaika", [octave(mel[i], -1) if k >= 8 else line("-:16") for k, i in enumerate(form)],
              vol=130, pan=-34, swing=10),
        voice("celesta", [octave(mel[i], 1) if k >= 8 and k % 2 == 0 else line("-:16")
                          for k, i in enumerate(form)], vol=100, pan=34),
    ]
    book.song(name, fps, True, voices)


def reeds_song(book, name, fps):
    mel = [line(m) for m in REEDS]
    form = [0, 1, 2, 3, 0, 1, 2, 3]
    ch = [REEDS_CHORDS[i] for i in form]
    voices = [
        voice("reed", [mel[i] for i in form], vol=210, pan=-10, swing=6),
        voice("pizz", [bass_line(c, "pizz", 40) for c in ch], vol=170, pan=24),
        voice("bass", [chord_note(c, 0, 38) for c in ch], vol=150),
        voice("hat", [line(DRUMS["sugar_soft"]) for _ in form], vol=90),
        voice("reed", [octave(mel[i], -1) if k >= 4 else line("-:16") for k, i in enumerate(form)],
              vol=120, pan=34),
        voice("strings", [chord_note(c, 1, 62) for c in ch], vol=90, pan=-30),
    ]
    book.song(name, fps, True, voices)


def build_songs():
    book = Songbook()
    # order is the cartridge's SONG_* enum
    march_song(book, "title", 4, game=False)                       # 0 title: the March, all eight voices
    march_song(book, "parlour", 3, lead="lead_a")                  # 1 stages 1-2
    sugar_song(book, "meadow", 5, lead="celesta", octv=0)          # 2 stages 3, 5
    sugar_song(book, "rooftops", 6, lead="flute", octv=-1, drums="sugar_soft", bass="pizz")   # 3 stage 4
    march_song(book, "bonbon", 3, key=2, lead="lead_b")            # 4 stages 6-7: the March in A
    sugar_song(book, "boss", 3, key=0, lead="lead_c", octv=0, drums="boss", bass="boss")      # 5 the Mouse King
    jingle(book, "clear", 4, ["D5:2 D5:1 D5:1 E5:2 E5:2 F#5:2 D5:2 E5:4", "G5:4 D5:2 B4:2 G5:8"],
           [("G", "Em"), ("G", "G")], drums=["x:4 k:2 h:2 s:4 h:2 h:2", "x:8 -:8"])          # 6
    jingle(book, "gameover", 7, ["E5 C#5 E5:2 D#5:4 D5 B4 D5:2 C#5:4", "C5 A4 C5:2 B4:4 E4:8"],
           [("A7", "F#7"), ("Am", "Em")], drums=["-:16", "-:16"])                             # 7
    march_song(book, "ending", 5, game=False, lead="lead_b")       # 8 the ending
    sugar_song(book, "board", 6, lead="celesta", octv=0, drums="sugar_soft", game=False)      # 9 boards, names
    reeds_song(book, "hardnut", 5)                                 # 10 the Tale of the Hard Nut
    trepak_song(book, "trepak", 3)                                 # 11 Gingerbread Town
    return book


# ---- effects: (instrument, note, frames) ... 255 ------------------------------------------
SFX = [
    ("jump", [("sfx_square", 60, 1), ("sfx_square", 64, 1), ("sfx_square", 67, 1), ("sfx_square", 72, 1),
              ("sfx_blip", 76, 2)]),
    ("double", [("sfx_square", 67, 1), ("sfx_square", 72, 1), ("sfx_square", 76, 1), ("sfx_bell", 84, 1),
                ("sfx_bell", 91, 3)]),
    ("slash", [("sfx_noise", 90, 1), ("sfx_noise", 84, 1), ("sfx_saw", 76, 1), ("sfx_saw", 70, 1),
               ("sfx_saw", 64, 2)]),
    ("nut", [("sfx_bell", 88, 2), ("sfx_bell", 95, 4)]),
    ("gold", [("sfx_bell", 72, 1), ("sfx_bell", 76, 1), ("sfx_bell", 79, 1), ("sfx_bell", 84, 1),
              ("sfx_bell", 88, 1), ("sfx_bell", 91, 1), ("sfx_bell", 96, 2), ("sfx_chime", 96, 6)]),
    ("plum", [("sfx_bell", 72, 2), ("sfx_bell", 79, 2), ("sfx_bell", 84, 2), ("sfx_chime", 88, 4)]),
    ("stomp", [("sfx_low", 50, 1), ("sfx_square", 55, 1), ("sfx_square", 62, 1), ("sfx_blip", 67, 2)]),
    ("kill", [("sfx_noise", 70, 1), ("sfx_noise", 62, 1), ("sfx_noise", 55, 2), ("sfx_rasp", 48, 2)]),
    ("hurt", [("sfx_rasp", 64, 1), ("sfx_saw", 62, 2), ("sfx_saw", 56, 2), ("sfx_saw", 50, 3)]),
    ("die", [("sfx_blip", 72, 3), ("sfx_blip", 70, 3), ("sfx_blip", 67, 3), ("sfx_blip", 64, 3),
             ("sfx_blip", 60, 3), ("sfx_blip", 55, 4), ("sfx_blip", 48, 4), ("sfx_low", 36, 8)]),
    ("box", [("sfx_noise", 52, 1), ("sfx_low", 45, 1), ("sfx_bell", 79, 2), ("sfx_bell", 84, 3)]),
    ("check", [("sfx_bell", 79, 2), ("sfx_bell", 84, 2), ("sfx_bell", 88, 2), ("sfx_chime", 91, 8)]),
    ("throw", [("sfx_saw", 66, 1), ("sfx_saw", 70, 1), ("sfx_saw", 75, 2)]),
    ("splash", [("sfx_noise", 86, 1), ("sfx_noise", 80, 2), ("sfx_noise", 72, 2), ("sfx_noise", 64, 2),
                ("sfx_noise", 56, 4)]),
    ("bosshit", [("sfx_low", 45, 2), ("sfx_rasp", 60, 1), ("sfx_saw", 52, 2), ("sfx_saw", 45, 4)]),
    ("oneup", [("sfx_bell", 72, 2), ("sfx_bell", 76, 2), ("sfx_bell", 79, 2), ("sfx_bell", 84, 2),
               ("sfx_bell", 79, 2), ("sfx_bell", 84, 2), ("sfx_chime", 88, 8)]),
    ("menu", [("sfx_blip", 84, 2)]),
    ("ok", [("sfx_bell", 79, 2), ("sfx_chime", 86, 5)]),
    ("land", [("sfx_low", 40, 2)]),
    ("bossdown", [("sfx_low", 40, 4), ("sfx_rasp", 52, 2), ("sfx_low", 36, 4), ("sfx_noise", 50, 6),
                  ("sfx_low", 30, 10), ("sfx_chime", 79, 4), ("sfx_chime", 84, 4), ("sfx_chime", 91, 10)]),
    ("peer", [("sfx_bell", 84, 2), ("sfx_bell", 88, 2), ("sfx_bell", 91, 2)]),
    # added in 1.1
    ("charge", [("sfx_rasp", 48, 2), ("sfx_low", 40, 2), ("sfx_rasp", 48, 2), ("sfx_low", 40, 2),
                ("sfx_rasp", 50, 2), ("sfx_low", 42, 3)]),
    ("squeal", [("sfx_rasp", 84, 1), ("sfx_rasp", 88, 1), ("sfx_rasp", 91, 1), ("sfx_rasp", 86, 2),
                ("sfx_rasp", 79, 3)]),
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
    drum_inst = [INST["kick"], INST["snare"], INST["hat"], INST["crash"]]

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
            arr("sfx_data", sfx_data), arr("sfx_offsets", sfx_off, "uint16_t"), arr("drum_inst", drum_inst)]
    (ROOT / "src/gen/music.inc").write_text("\n".join(out) + "\n")
    print(f"audio: {len(INSTRUMENTS)} instruments, {len(book.patterns)} patterns ({len(pats)} bytes), "
          f"{len(book.songs)} songs ({len(song_data)} bytes), {len(SFX)} effects")


if __name__ == "__main__":
    main()
