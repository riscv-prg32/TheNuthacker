#!/usr/bin/env python3
"""Render every song, and the sound effects, to build/audio/*.wav and measure them.

  python3 tools/render_audio.py            all songs, 24 s each
  python3 tools/render_audio.py king 40 2  one song: seconds, tempo step

Prints the peak and RMS level, clipped samples, the loudness of each voice
(dB below the mix) and the share of energy above 1 kHz. Needs a C compiler and numpy.
"""
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/audio"
OUT.mkdir(parents=True, exist_ok=True)

inst = json.loads((ROOT / "audio/audio.json").read_text())["instruments"]
(OUT / "instruments.inc").write_text("static const int INST[][5] = {" + ", ".join(
    "{%d, %d, %d, %d, %d}" % (i["sample_id"], i["attack"], i["decay"], i["sustain"], i["release"]) for i in inst) + "};\n")
exe = OUT / "render_audio"
subprocess.run(["cc", "-O2", "-I", str(OUT), "-o", str(exe), str(ROOT / "tools/render_audio.c")], check=True)
songs = re.findall(r"#define SONG_(\w+) (\d+)", (ROOT / "src/gen/music.inc").read_text())
songs = [(n.lower(), i) for n, i in songs if n != "COUNT"]


def render(*args):
    r = subprocess.run([str(exe), *map(str, args)], capture_output=True, check=True)
    return np.frombuffer(r.stdout, "<i2").astype(float), int(r.stderr.split()[0])


def db(x):
    return 20 * np.log10(max(np.sqrt(np.mean(x * x)), 1e-9) / 32768)


want = sys.argv[1] if len(sys.argv) > 1 else None
secs = sys.argv[2] if len(sys.argv) > 2 else 24
tempo = sys.argv[3] if len(sys.argv) > 3 else 0
for name, i in [("sfx", "sfx")] + songs:
    if want and name != want:
        continue
    x, clip = render(i, secs, tempo)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(22050)
        w.writeframes(x.astype("<i2").tobytes())
    spec = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / 22050)
    bright = spec[f > 1000].sum() / max(spec[f > 20].sum(), 1)
    voices = "" if i == "sfx" else " ".join(f"{db(render(i, secs, tempo, c)[0]) - db(x):4.0f}" for c in range(8))
    print(f"{name:11s} peak {np.abs(x).max() / 32768:4.2f} rms {db(x):6.1f} dB clipped {clip:5d} >1k {bright * 100:3.0f}%  {voices}")
