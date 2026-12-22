#!/usr/bin/env python3
"""Store art from the host renderer's own screens (tests/run_tests.sh shots).

  assets/store/icon.png        64x64, the Nutcracker in the Christmas-tree Wood
  assets/store/screenshot.png  320x200, Gingerbread Town on the Orange Brook
Both are palettised PNGs, so they stay small inside the 128 KiB cartridge.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
shots = ROOT / "build/shots"
out = ROOT / "assets/store"
out.mkdir(parents=True, exist_ok=True)

def load(name):
    return Image.open(shots / f"{name}.png").convert("RGB").resize((320, 200), Image.NEAREST)

icon = load("icon_src").crop((128, 62, 192, 126))
icon.quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE).save(out / "icon.png", optimize=True)
shot = load("stage7_nut_900")
shot.quantize(colors=64, method=Image.MEDIANCUT, dither=Image.NONE).save(out / "screenshot.png", optimize=True)
for f in ("icon.png", "screenshot.png"):
    print(f, (out / f).stat().st_size, "bytes")
