#!/usr/bin/env python3
"""Paint every picture of The Nuthacker and encode it for the cartridge.

  python3 tools/build_art.py

Outputs (deterministic; committed):
  src/gen/art.inc        palettes, font, tiles and sprites as C arrays
  assets/png/sheet.png   a contact sheet of everything, for people

The framebuffer is 8-bit indexed (256 colours). The palette is laid out as:

    0..15     fixed: the interface colours
    16..31    per stage: the sky, a 16-step gradient (dithered to 64 levels)
    32..47    per stage: the painted backdrop props (tools/art_backdrops.py)
    48..63    per stage: the far and middle background layers and their lights
    64..79    per stage: tile sub-palette A  (ground)
    80..95    per stage: tile sub-palette B  (blocks)
    96..111   per stage: tile sub-palette C  (bricks, hazards)
    112..127  per stage: tile sub-palette D  (water; cycled by the cartridge)
    128..143  the Nutcracker
    144..159  Murr, the educated tom-cat
    160..175  the mice and their seven-headed King
    176..191  items: nuts, sugar-plums, candles, crowns
    192..207  the Fly-Sultan's flies, the swans, Mary
    208..223  effects: snow, sparkles, hearts
    224..255  the title: gold ramp and spare

Tiles and sprites are 4 bits per pixel: nibble 0 is transparent, nibble n is
palette entry base + n. Every pixel below was drawn for this game, from the
text of E. T. A. Hoffmann's tale (1816, translated by Ascott R. Hope, 1892).
No image is traced or sampled.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from font8 import FONT  # noqa: E402
import art_backdrops as BD  # noqa: E402


def rgb565(c):
    r, g, b = c
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def gradient(stops, n):
    """stops: [(pos 0..1, rgb)] -> n colours."""
    out = []
    for i in range(n):
        t = i / (n - 1)
        for k in range(len(stops) - 1):
            p0, c0 = stops[k]
            p1, c1 = stops[k + 1]
            if p0 <= t <= p1:
                out.append(lerp(c0, c1, (t - p0) / (p1 - p0) if p1 > p0 else 0))
                break
    return out


def ramp(dark, light, n=5):
    return gradient([(0, dark), (1, light)], n)


# ---- fixed palette -----------------------------------------------------------
FIXED = [
    (0, 0, 0), (255, 255, 255), (14, 12, 36), (255, 214, 64),
    (184, 120, 24), (232, 40, 52), (120, 14, 34), (52, 184, 84),
    (206, 206, 222), (130, 130, 156), (62, 60, 88), (255, 222, 186),
    (204, 150, 112), (146, 84, 42), (72, 40, 22), (88, 148, 255),
]

# ---- sprite palettes (16 each, entry 0 unused: transparent) --------------------
P_NUT = [(0, 0, 0), (26, 12, 30), (84, 40, 120), (146, 92, 196), (196, 156, 236), (252, 252, 252),
         (190, 196, 220), (255, 212, 170), (220, 150, 110), (222, 32, 44), (34, 30, 44), (96, 92, 112),
         (176, 118, 60), (112, 70, 32), (255, 208, 60), (210, 232, 255)]
P_MURR = [(0, 0, 0), (26, 18, 18), (86, 74, 72), (150, 132, 120), (204, 186, 168), (246, 246, 246),
          (130, 236, 84), (255, 140, 162), (222, 30, 52), (132, 12, 32), (250, 202, 62),
          (60, 40, 30), (255, 255, 255), (100, 60, 140), (160, 110, 200), (40, 30, 60)]
P_MICE = [(0, 0, 0), (20, 16, 22), (78, 74, 92), (130, 126, 144), (182, 178, 194), (255, 150, 172),
          (255, 40, 40), (92, 40, 124), (146, 74, 186), (255, 212, 62), (190, 130, 20),
          (242, 242, 242), (10, 10, 12), (255, 222, 84), (212, 160, 40), (220, 40, 40)]
P_ITEM = [(0, 0, 0), (34, 22, 10), (210, 160, 98), (156, 104, 54), (100, 60, 28), (255, 222, 72),
          (204, 140, 22), (255, 255, 206), (150, 58, 172), (214, 122, 234), (60, 182, 64),
          (250, 246, 230), (255, 160, 40), (255, 242, 120), (232, 40, 44), (255, 255, 255)]
P_MISC = [(0, 0, 0), (12, 12, 22), (40, 64, 52), (62, 146, 104), (200, 232, 255), (255, 255, 255),
          (232, 32, 32), (244, 242, 222), (255, 212, 62), (252, 252, 255), (196, 202, 222),
          (255, 152, 42), (255, 222, 186), (204, 150, 112), (110, 70, 160), (60, 140, 230)]
P_FX = [(0, 0, 0), (255, 255, 255), (200, 226, 255), (255, 232, 110), (255, 150, 210),
        (150, 240, 255), (255, 255, 180), (232, 40, 52), (255, 120, 130), (120, 14, 34),
        (255, 214, 64), (140, 200, 255), (40, 40, 70), (190, 255, 190), (255, 190, 90), (90, 80, 130)]
P_TITLE = (gradient([(0, (255, 250, 210)), (0.45, (255, 210, 70)), (1, (170, 80, 10))], 16)
           + gradient([(0, (255, 200, 210)), (0.5, (230, 40, 60)), (1, (90, 6, 24))], 16))

# ---- stages ------------------------------------------------------------------
# Every stage: sky stops, far/mid layer ramps (4 each), lights (8), and the four
# tile sub-palettes (15 colours each; index 0 is never used).


def sub(*cols):
    cols = list(cols)
    while len(cols) < 15:
        cols.append(cols[-1])
    return [(0, 0, 0)] + cols[:15]


STAGES = [
    dict(  # 1. Christmas Eve: the Stahlbaum parlour at midnight
        name="CHRISTMAS EVE",
        sky=[(0, (22, 18, 52)), (0.6, (58, 34, 70)), (1, (96, 52, 60))],
        far=ramp((60, 34, 62), (98, 60, 92), 4), mid=ramp((12, 44, 30), (46, 116, 62), 4),
        lights=[(255, 230, 120), (255, 80, 80), (120, 220, 255), (140, 255, 140),
                (255, 250, 230), (255, 190, 80), (200, 200, 255), (40, 70, 40)],
        A=sub((40, 20, 10), (96, 52, 24), (142, 82, 38), (186, 116, 56), (226, 162, 92), (250, 210, 140),
              (62, 32, 16)),
        B=sub((30, 10, 14), (150, 16, 34), (214, 36, 52), (250, 90, 96), (255, 212, 62), (190, 128, 20),
              (255, 250, 200), (40, 90, 180), (90, 150, 240), (240, 236, 220), (60, 160, 80)),
        C=sub((16, 26, 16), (30, 100, 50), (52, 156, 76), (120, 210, 120), (230, 40, 52), (255, 212, 62),
              (200, 200, 220), (120, 120, 140), (190, 230, 255), (150, 100, 60), (90, 60, 34)),
        D=sub(*gradient([(0, (60, 100, 200)), (1, (200, 240, 255))], 15)),
    ),
    dict(  # 2. The glass cupboard: the battle on the toy shelves
        name="THE GLASS CUPBOARD",
        sky=[(0, (40, 22, 30)), (0.5, (86, 46, 40)), (1, (140, 80, 54))],
        far=ramp((70, 40, 30), (110, 70, 48), 4), mid=ramp((44, 24, 20), (80, 50, 36), 4),
        lights=[(255, 220, 110), (255, 120, 60), (255, 250, 230), (200, 160, 255),
                (255, 190, 80), (255, 230, 150), (180, 240, 255), (90, 50, 30)],
        A=sub((36, 16, 8), (110, 46, 18), (160, 76, 30), (204, 110, 50), (238, 160, 90), (255, 214, 150),
              (66, 26, 12)),
        B=sub((20, 14, 30), (40, 70, 160), (70, 120, 220), (140, 190, 255), (255, 212, 62), (190, 128, 20),
              (255, 250, 200), (200, 30, 50), (240, 90, 100), (240, 236, 220), (60, 160, 80)),
        C=sub((20, 10, 10), (110, 36, 28), (160, 60, 44), (200, 96, 70), (230, 40, 52), (255, 212, 62),
              (200, 200, 220), (120, 120, 140), (190, 230, 255), (150, 100, 60), (90, 60, 34)),
        D=sub(*gradient([(0, (100, 150, 200)), (1, (230, 250, 255))], 15)),
    ),
    dict(  # 3. The Tale of the Hard Nut: the King's kitchen, the night of the sausages
        name="THE HARD NUT",
        sky=[(0, (26, 18, 24)), (0.6, (66, 40, 38)), (1, (120, 66, 44))],
        far=ramp((48, 42, 50), (92, 84, 90), 4), mid=ramp((36, 26, 24), (78, 56, 40), 4),
        lights=[(255, 200, 90), (255, 140, 50), (255, 240, 200), (255, 180, 80),
                (255, 220, 140), (240, 110, 40), (255, 250, 230), (60, 40, 30)],
        A=sub((26, 22, 28), (66, 60, 68), (106, 100, 106), (146, 140, 140), (192, 186, 182), (236, 232, 226),
              (46, 40, 48)),
        B=sub((40, 22, 10), (100, 60, 30), (150, 96, 50), (200, 140, 80), (255, 212, 62), (190, 128, 20),
              (255, 250, 200), (230, 220, 190), (190, 176, 140), (140, 124, 90), (196, 104, 48), (250, 170, 100),
              (200, 40, 40), (240, 236, 220)),
        C=sub((20, 10, 10), (110, 46, 30), (160, 72, 48), (200, 110, 80), (230, 40, 52), (255, 212, 62),
              (200, 200, 220), (120, 120, 140), (190, 230, 255), (150, 100, 60), (90, 60, 34)),
        D=sub(*gradient([(0, (110, 56, 18)), (0.6, (200, 120, 40)), (1, (255, 200, 110))], 15)),
    ),
    dict(  # 4. Murr's rooftops: the educated cat's town under the snow
        name="MURR'S ROOFTOPS",
        sky=[(0, (8, 10, 34)), (0.5, (24, 32, 76)), (1, (60, 70, 120))],
        far=ramp((30, 34, 70), (52, 58, 100), 4), mid=ramp((18, 18, 40), (40, 40, 70), 4),
        lights=[(255, 230, 140), (255, 200, 90), (255, 250, 220), (240, 240, 210),
                (255, 220, 120), (250, 180, 80), (255, 255, 255), (60, 50, 40)],
        A=sub((20, 14, 20), (100, 30, 34), (150, 50, 50), (190, 80, 70), (220, 230, 255), (255, 255, 255),
              (160, 170, 210)),
        B=sub((20, 20, 30), (110, 100, 110), (160, 150, 160), (210, 200, 205), (255, 220, 120),
              (255, 250, 210), (220, 230, 255), (255, 255, 255), (60, 50, 60)),
        C=sub((24, 10, 10), (110, 46, 36), (156, 70, 52), (196, 104, 80), (220, 230, 255), (255, 255, 255),
              (60, 60, 70), (140, 140, 150)),
        D=sub(*gradient([(0, (30, 40, 80)), (1, (160, 180, 240))], 15)),
    ),
    dict(  # 5. Sugar-candy Meadow and the Almond and Raisin Gate
        name="SUGAR-CANDY MEADOW",
        sky=[(0, (120, 170, 255)), (0.55, (200, 210, 255)), (1, (255, 214, 236))],
        far=ramp((210, 160, 220), (240, 200, 240), 4), mid=ramp((140, 200, 160), (190, 240, 200), 4),
        lights=[(255, 255, 255), (255, 200, 240), (200, 240, 255), (255, 250, 180),
                (255, 255, 255), (255, 170, 200), (220, 255, 220), (255, 230, 120)],
        A=sub((60, 30, 40), (150, 90, 70), (196, 140, 110), (238, 196, 160), (120, 220, 160),
              (180, 255, 210), (255, 255, 255), (255, 160, 200), (90, 180, 130)),
        B=sub((60, 20, 40), (230, 70, 120), (255, 140, 180), (255, 210, 230), (255, 255, 255),
              (190, 130, 60), (230, 180, 110), (255, 230, 170), (120, 70, 40)),
        C=sub((50, 30, 20), (170, 120, 80), (220, 180, 130), (250, 230, 200), (120, 50, 60),
              (230, 50, 60), (255, 255, 255), (90, 200, 120), (200, 120, 255), (255, 220, 90)),
        D=sub(*gradient([(0, (255, 120, 20)), (1, (255, 230, 140))], 15)),
    ),
    dict(  # 6. Christmas-tree Wood: gold and silver fruit, hopping lamps
        name="CHRISTMAS-TREE WOOD",
        sky=[(0, (20, 30, 60)), (0.5, (60, 50, 110)), (1, (200, 110, 120))],
        far=ramp((30, 60, 70), (50, 90, 90), 4), mid=ramp((12, 44, 34), (30, 80, 56), 4),
        lights=[(255, 60, 60), (255, 220, 60), (80, 180, 255), (120, 255, 120),
                (255, 120, 220), (255, 255, 255), (255, 160, 40), (16, 40, 30)],
        A=sub((20, 16, 30), (80, 70, 100), (150, 150, 190), (220, 230, 255), (255, 255, 255),
              (120, 70, 40), (170, 110, 60), (60, 40, 30)),
        B=sub((40, 14, 10), (170, 90, 40), (220, 140, 70), (250, 200, 120), (255, 255, 255),
              (255, 212, 62), (200, 30, 50), (255, 240, 200), (100, 50, 20)),
        C=sub((10, 30, 20), (20, 90, 50), (40, 140, 70), (110, 200, 110), (230, 40, 52), (255, 255, 255),
              (255, 212, 62), (200, 200, 220), (90, 60, 34), (150, 100, 60)),
        D=sub(*gradient([(0, (220, 100, 20)), (1, (255, 220, 120))], 15)),
    ),
    dict(  # 7. Gingerbread Town on the Orange Brook
        name="GINGERBREAD TOWN",
        sky=[(0, (100, 140, 236)), (0.6, (246, 196, 160)), (1, (255, 232, 170))],
        far=ramp((196, 146, 110), (236, 196, 150), 4),
        mid=[(90, 46, 20), (140, 76, 34), (232, 222, 214), (255, 255, 250)],
        lights=[(255, 230, 120), (255, 120, 60), (255, 255, 255), (120, 220, 120),
                (255, 200, 90), (230, 60, 80), (200, 200, 255), (100, 50, 20)],
        A=sub((50, 24, 10), (120, 60, 24), (170, 96, 44), (210, 140, 74), (255, 255, 250), (220, 222, 232),
              (80, 40, 16)),
        B=sub((40, 20, 10), (150, 84, 36), (200, 130, 64), (240, 190, 120), (255, 212, 62), (190, 128, 20),
              (255, 250, 200), (255, 255, 250), (230, 40, 60), (60, 170, 80), (120, 60, 140), (220, 222, 232)),
        C=sub((40, 20, 10), (130, 70, 30), (180, 110, 56), (220, 160, 100), (255, 255, 250), (230, 40, 60),
              (200, 230, 255), (160, 200, 240), (255, 180, 210), (150, 100, 60), (90, 60, 34)),
        D=sub(*gradient([(0, (230, 96, 10)), (0.6, (255, 160, 40)), (1, (255, 220, 130))], 15)),
    ),
    dict(  # 8. The Lemonade Stream and Bonbonstown, besieged by the Fly-Sultan
        name="BONBONSTOWN",
        sky=[(0, (70, 170, 255)), (0.6, (170, 230, 255)), (1, (255, 250, 210))],
        far=ramp((150, 210, 230), (200, 240, 250), 4), mid=ramp((230, 170, 200), (255, 220, 235), 4),
        lights=[(255, 255, 255), (255, 120, 160), (120, 220, 255), (255, 240, 120),
                (180, 255, 180), (255, 180, 90), (220, 180, 255), (120, 80, 60)],
        A=sub((50, 30, 10), (160, 100, 40), (210, 150, 70), (240, 200, 120), (255, 236, 180),
              (120, 70, 30), (255, 255, 230)),
        B=sub((20, 20, 40), (240, 60, 110), (255, 150, 190), (255, 230, 240), (255, 255, 255),
              (70, 40, 20), (120, 70, 40), (170, 110, 70), (60, 170, 230), (150, 220, 255), (255, 212, 62)),
        C=sub((40, 30, 30), (200, 120, 140), (240, 170, 180), (255, 220, 225), (255, 255, 255),
              (130, 200, 255), (255, 240, 150), (120, 220, 140), (240, 60, 80)),
        D=sub(*gradient([(0, (200, 200, 60)), (0.6, (250, 250, 150)), (1, (255, 255, 240))], 15)),
    ),
    dict(  # 9. The Rose Lake and Confectionerbury: the Mouse King's last stand
        name="CONFECTIONERBURY",
        sky=[(0, (60, 30, 90)), (0.45, (200, 80, 140)), (1, (255, 190, 150))],
        far=ramp((150, 70, 130), (200, 110, 160), 4), mid=ramp((90, 40, 90), (140, 70, 120), 4),
        lights=[(255, 240, 180), (255, 160, 200), (255, 255, 255), (255, 210, 90),
                (255, 120, 160), (200, 160, 255), (255, 230, 220), (70, 30, 60)],
        A=sub((50, 20, 30), (170, 100, 90), (220, 150, 130), (250, 200, 180), (255, 236, 220),
              (130, 60, 60), (255, 255, 240)),
        B=sub((30, 10, 20), (90, 40, 30), (130, 70, 40), (180, 110, 60), (255, 212, 62), (255, 250, 200),
              (240, 70, 130), (255, 160, 200), (255, 255, 255)),
        C=sub((50, 20, 30), (210, 110, 140), (240, 160, 180), (255, 210, 220), (255, 255, 255),
              (255, 212, 62), (190, 128, 20), (130, 200, 255), (240, 60, 80)),
        D=sub(*gradient([(0, (200, 40, 110)), (0.6, (255, 140, 180)), (1, (255, 230, 240))], 15)),
    ),
]
THEME_OF_STAGE = [0, 0, 4, 2, 1, 1, 5, 3, 3]
for _st, (_pal, _props) in zip(STAGES, BD.STAGE_PROPS):
    _st["props"] = list(_pal)
    assert len(_st["props"]) == 15


def stage_palette(st):
    pal = gradient(st["sky"], 16)
    pal += [(0, 0, 0)] + st["props"]
    pal += st["far"] + st["mid"] + st["lights"]
    for k in "ABCD":
        pal += st[k]
    assert len(pal) == 112, len(pal)
    return pal


# ---- a tiny pixel canvas --------------------------------------------------------
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.p = [[0] * w for _ in range(h)]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h and c is not None:
            self.p[y][x] = c

    def get(self, x, y):
        return self.p[y][x] if 0 <= x < self.w and 0 <= y < self.h else 0

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def hline(self, x0, x1, y, c):
        for x in range(x0, x1 + 1):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(y0, y1 + 1):
            self.set(x, y, c)

    def blit(self, other, ox, oy):
        for y in range(other.h):
            for x in range(other.w):
                if other.p[y][x]:
                    self.set(ox + x, oy + y, other.p[y][x])

    def outline(self, c=1):
        """Draw an outline of colour c around every opaque pixel (4-neighbour)."""
        add = []
        for y in range(self.h):
            for x in range(self.w):
                if self.p[y][x] == 0 and any(self.get(x + dx, y + dy) not in (0, c)
                                             for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    add.append((x, y))
        for x, y in add:
            self.p[y][x] = c

    def flip(self):
        c = Canvas(self.w, self.h)
        c.p = [row[::-1] for row in self.p]
        return c


def from_art(rows, legend):
    h = len(rows)
    w = max(len(r) for r in rows)
    c = Canvas(w, h)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in legend:
                c.p[y][x] = legend[ch]
            elif ch not in ". ":
                raise SystemExit(f"unknown art char {ch!r}")
    return c


def hashf(x, y, s=0):
    v = (x * 374761393 + y * 668265263 + s * 2246822519) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return (v ^ (v >> 16)) & 0xFFFF


# ---- tiles ------------------------------------------------------------------------
# Local slot semantics, the same in every theme (the cartridge's flag table):
#  1 TOP solid   2 FILL solid   3 PLATFORM one-way   4 BLOCK solid   5 BLOCK2 solid
#  6 BRICK solid 7 DECOR1       8 HAZARD spikes      9 NUTBOX solid, breakable
# 10 WATER_TOP  11 WATER       12 DECOR2            13 PLATFORM2 one-way
# 14 BRICK_TOP solid           15 DECOR3
# Each tile pixel is (subpalette, nibble); a tile uses one subpalette.
SUBPAL = {"A": 0, "B": 1, "C": 2, "D": 3}


def tile(sub_name):
    c = Canvas(16, 16)
    c.sub = SUBPAL[sub_name]
    return c


def t_wood_top():
    c = tile("A")
    c.rect(0, 0, 16, 16, 3)
    c.hline(0, 15, 0, 6)
    c.hline(0, 15, 1, 5)
    c.hline(0, 15, 2, 4)
    for y in range(3, 16):
        for x in range(16):
            if hashf(x // 3, y, 1) % 7 == 0:
                c.set(x, y, 2)
    c.hline(0, 15, 8, 2)
    c.vline(5, 3, 7, 1)
    c.vline(12, 9, 15, 1)
    c.hline(0, 15, 15, 2)
    return c


def t_wood_fill():
    c = tile("A")
    c.rect(0, 0, 16, 16, 2)
    for y in (0, 8):
        c.hline(0, 15, y, 1)
    for y in range(16):
        for x in range(16):
            if hashf(x // 4, y, 2) % 6 == 0 and y not in (0, 8):
                c.set(x, y, 3)
    c.vline(3, 1, 7, 7)
    c.vline(10, 9, 15, 7)
    return c


def t_shelf():
    c = tile("A")
    c.rect(0, 0, 16, 5, 4)
    c.hline(0, 15, 0, 6)
    c.hline(0, 15, 4, 2)
    c.hline(0, 15, 5, 1)
    c.rect(2, 6, 2, 3, 2)
    c.rect(12, 6, 2, 3, 2)
    return c


def t_present(ribbon=5, box=3, dark=2, light=4, out=1, sub_name="B"):
    c = tile(sub_name)
    c.rect(0, 0, 16, 16, box)
    c.rect(0, 0, 16, 1, light)
    c.rect(0, 0, 1, 16, light)
    c.rect(15, 0, 1, 16, dark)
    c.rect(0, 15, 16, 1, dark)
    c.rect(7, 0, 2, 16, ribbon)
    c.rect(0, 7, 16, 2, ribbon)
    c.set(7, 7, 7)
    for y in range(1, 15):
        for x in range(1, 15):
            if c.get(x, y) == box and (x + y) % 6 == 0:
                c.set(x, y, light)
    return c


def t_books():
    c = tile("B")
    spines = [(2, 3), (8, 9), (3, 4), (11, 10), (2, 4), (8, 9)]
    x = 0
    for i, (a, b) in enumerate(spines):
        w = 3 if i % 2 == 0 else 2
        for yy in range(16):
            for xx in range(x, min(16, x + w)):
                c.set(xx, yy, a if xx == x else b)
        c.hline(x, min(15, x + w - 1), 3, 5)
        c.hline(x, min(15, x + w - 1), 12, 5)
        x += w
    c.hline(0, 15, 0, 1)
    c.hline(0, 15, 15, 1)
    return c


def t_bricks(sub_name, mortar, a, b, hi):
    c = tile(sub_name)
    c.rect(0, 0, 16, 16, mortar)
    for row in range(4):
        off = 0 if row % 2 == 0 else 4
        for bx in range(-8, 16, 8):
            x0 = bx + off
            for y in range(row * 4, row * 4 + 3):
                for x in range(x0, x0 + 7):
                    if 0 <= x < 16:
                        c.set(x, y, a if hashf(x0, row, 7) % 3 else b)
            c.hline(max(0, x0), min(15, x0 + 6), row * 4, hi)
    return c


def t_leg():
    c = tile("A")
    c.rect(5, 0, 6, 16, 3)
    c.vline(5, 0, 15, 4)
    c.vline(6, 0, 15, 5)
    c.vline(10, 0, 15, 2)
    c.rect(4, 6, 8, 3, 4)
    c.hline(4, 11, 8, 2)
    return c


def t_trap():
    c = tile("C")
    c.rect(1, 12, 14, 4, 10)       # wooden base
    c.hline(1, 14, 12, 11)
    c.hline(1, 14, 15, 1)
    c.hline(2, 13, 7, 7)           # the spring bar
    c.vline(2, 7, 12, 7)
    c.vline(13, 7, 12, 7)
    c.rect(6, 10, 4, 2, 6)         # the cheese bait
    for x in range(2, 14, 2):
        c.set(x, 6, 8)
    return c


def t_nutbox(sub_name="B"):
    c = tile(sub_name)
    c.rect(0, 0, 16, 16, 6)
    c.rect(1, 1, 14, 14, 5)
    c.hline(1, 14, 1, 7)
    c.vline(1, 1, 14, 7)
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.set(x, y, 6)
    # a walnut emblem
    nut = ["..1111..", ".133331.", "13433431", "13344331", "13433431", "13343331", ".133331.", "..1111.."]
    for y, row in enumerate(nut):
        for x, ch in enumerate(row):
            if ch != ".":
                c.set(4 + x, 4 + y, {"1": 1, "3": 6, "4": 7}[ch])
    return c


def t_glass():
    c = tile("C")
    c.rect(0, 0, 16, 4, 9)
    c.hline(0, 15, 0, 7)
    c.hline(0, 15, 3, 8)
    c.set(3, 1, 7)
    c.set(4, 1, 7)
    return c


def t_toyblock():
    c = tile("B")
    c.rect(0, 0, 16, 16, 9)
    c.rect(0, 0, 16, 1, 10)
    c.rect(15, 0, 1, 16, 8)
    c.rect(0, 15, 16, 1, 8)
    c.rect(2, 2, 12, 12, 10)
    letter = ["..1111..", ".11..11.", ".11..11.", ".111111.", ".11..11.", ".11..11.", ".11..11.", "........"]
    for y, row in enumerate(letter):
        for x, ch in enumerate(row):
            if ch == "1":
                c.set(4 + x, 4 + y, 2)
    return c


def t_frame():
    c = tile("B")
    c.rect(2, 2, 12, 10, 1)
    c.rect(3, 3, 10, 8, 8)
    c.rect(4, 7, 8, 4, 11)
    c.set(9, 4, 7)
    c.hline(2, 13, 2, 5)
    return c


def t_sugar_top():
    c = tile("A")
    c.rect(0, 0, 16, 16, 3)
    for x in range(16):
        h = 4 + (hashf(x, 0, 3) % 3)
        for y in range(h):
            c.set(x, y, 5 if y < h - 1 else 9)
        c.set(x, 0, 6 if hashf(x, 1, 3) % 3 else 7)
    for y in range(6, 16):
        for x in range(16):
            v = hashf(x, y, 4) % 9
            if v == 0:
                c.set(x, y, 4)
            elif v == 1:
                c.set(x, y, 2)
    c.set(4, 1, 8)
    c.set(11, 2, 8)
    return c


def t_sugar_fill():
    c = tile("A")
    c.rect(0, 0, 16, 16, 3)
    for y in range(16):
        for x in range(16):
            v = hashf(x, y, 5) % 10
            if v == 0:
                c.set(x, y, 4)
            elif v < 3:
                c.set(x, y, 2)
    c.set(5, 6, 7)
    c.set(12, 12, 8)
    return c


def t_cookie():
    c = tile("B")
    c.rect(0, 0, 16, 6, 7)
    c.hline(0, 15, 0, 8)
    c.hline(0, 15, 5, 6)
    c.hline(0, 15, 6, 9)
    for x in (2, 6, 10, 14):
        c.set(x, 2, 6)
        c.set(x + 1, 3, 9)
    return c


def t_candy_block():
    c = tile("B")
    for y in range(16):
        for x in range(16):
            c.set(x, y, 2 if ((x + y) // 4) % 2 == 0 else 4)
    c.hline(0, 15, 0, 5)
    c.vline(0, 0, 15, 5)
    c.hline(0, 15, 15, 1)
    c.vline(15, 0, 15, 1)
    return c


def t_almond_brick():
    c = t_bricks("C", 1, 3, 4, 4)
    for y in range(16):
        for x in range(16):
            if c.get(x, y) in (3, 4):
                v = hashf(x, y, 9) % 11
                if v == 0:
                    c.set(x, y, 2)          # almond
                elif v == 1:
                    c.set(x, y, 5)          # raisin
    return c


def t_cane():
    c = tile("C")
    for y in range(16):
        for x in range(6, 10):
            c.set(x, y, 7 if ((y + x) // 3) % 2 == 0 else 6)
    c.vline(6, 0, 15, 1)
    c.vline(9, 0, 15, 1)
    return c


def t_thistle():
    c = tile("C")
    for k in range(4):
        x0 = k * 4
        for y in range(8):
            w = y // 2
            for x in range(x0 + 2 - w, x0 + 2 + w):
                c.set(x, 15 - (7 - y), 7 if x == x0 + 1 else 9)
        c.set(x0 + 1, 8, 7)
    c.rect(0, 14, 16, 2, 8)
    return c


def t_lolli():
    c = tile("C")
    c.vline(7, 8, 15, 7)
    c.vline(8, 8, 15, 4)
    for y in range(8):
        for x in range(3, 13):
            dx, dy = x - 7.5, y - 4
            if dx * dx + dy * dy < 20:
                c.set(x, y, 9 if (int(dx * dx + dy * dy) // 4) % 2 else 10)
    return c


def t_trunk():
    c = tile("A")
    c.rect(5, 0, 6, 16, 7)
    c.vline(5, 0, 15, 8)
    c.vline(10, 0, 15, 6)
    for y in range(0, 16, 4):
        c.set(7, y, 8)
        c.set(8, y + 2, 8)
    return c


def t_meringue():
    c = tile("B")
    for x in range(16):
        top = 1 + int(2 * abs(((x % 8) - 3.5) / 3.5))
        for y in range(top, 7):
            c.set(x, y, 5 if y < top + 2 else 4)
    c.hline(0, 15, 7, 3)
    return c


def t_water_top():
    c = tile("D")
    for y in range(16):
        for x in range(16):
            c.set(x, y, 3 + ((x + y * 2) % 12))
    for x in range(16):
        h = 2 + int(1.5 * (1 + __import__("math").sin(x / 16 * 6.283)))
        for y in range(h):
            c.set(x, y, 0)
        c.set(x, h, 15)
    return c


def t_water():
    c = tile("D")
    for y in range(16):
        for x in range(16):
            c.set(x, y, 1 + ((x + y * 3 + (hashf(x, y, 11) % 2)) % 12))
    return c


def t_roof_top():
    c = tile("A")
    c.rect(0, 0, 16, 16, 3)
    for row in range(4):
        y0 = 5 + row * 3
        off = 0 if row % 2 else 2
        for x in range(16):
            c.set(x, y0, 2)
            if (x + off) % 4 == 0:
                c.vline(x, y0, y0 + 2, 2)
        c.hline(0, 15, y0 + 1, 4)
    # snow cap
    for x in range(16):
        h = 4 + (1 if hashf(x, 0, 12) % 3 == 0 else 0)
        c.vline(x, 0, h, 6)
        c.set(x, h, 7)
    c.hline(0, 15, 0, 5)
    return c


def t_roof_fill():
    c = tile("A")
    c.rect(0, 0, 16, 16, 3)
    for row in range(5):
        y0 = row * 3 + 1
        off = 0 if row % 2 else 2
        c.hline(0, 15, y0, 2)
        c.hline(0, 15, y0 + 1, 4)
        for x in range(16):
            if (x + off) % 4 == 0:
                c.vline(x, y0, y0 + 2, 2)
    return c


def t_ledge():
    c = tile("B")
    c.rect(0, 0, 16, 5, 3)
    c.rect(0, 0, 16, 2, 7)
    c.hline(0, 15, 0, 8)
    c.hline(0, 15, 4, 2)
    c.hline(1, 14, 5, 1)
    return c


def t_chimney_top():
    c = t_bricks("C", 1, 3, 4, 2)
    c.rect(0, 0, 16, 4, 7)
    c.hline(0, 15, 0, 6)
    c.hline(0, 15, 3, 8)
    return c


def t_window():
    c = tile("B")
    c.rect(0, 0, 16, 16, 3)
    c.rect(3, 3, 10, 10, 1)
    c.rect(4, 4, 8, 8, 5)
    c.rect(4, 4, 8, 3, 6)
    c.vline(7, 4, 11, 1)
    c.hline(4, 11, 7, 1)
    c.hline(2, 13, 13, 7)
    return c


def t_icicles():
    c = tile("B")
    c.hline(0, 15, 0, 8)
    c.hline(0, 15, 1, 7)
    for x0, L in ((1, 9), (5, 13), (9, 7), (13, 11)):
        for y in range(2, 2 + L):
            w = max(0, 1 - (y - 2) * 2 // L)
            for x in range(x0 - w, x0 + w + 1):
                c.set(x, y, 7 if x == x0 else 3)
    return c


def t_vane():
    c = tile("C")
    c.vline(8, 4, 15, 7)
    c.hline(4, 12, 6, 7)
    c.set(4, 5, 7)
    c.set(5, 5, 7)
    c.rect(9, 2, 4, 3, 8)
    c.set(13, 3, 8)
    return c


def t_gutter():
    c = tile("C")
    c.rect(0, 0, 16, 4, 7)
    c.hline(0, 15, 0, 8)
    c.hline(0, 15, 3, 1)
    return c


def t_wafer_top():
    c = tile("A")
    c.rect(0, 0, 16, 16, 3)
    c.rect(0, 0, 16, 3, 5)
    c.hline(0, 15, 0, 7)
    for y in range(4, 16, 4):
        c.hline(0, 15, y, 2)
    for x in range(0, 16, 4):
        c.vline(x, 3, 15, 2)
    for y in range(5, 16, 4):
        for x in range(1, 16, 4):
            c.set(x, y, 4)
    return c


def t_wafer_fill():
    c = tile("A")
    c.rect(0, 0, 16, 16, 3)
    for y in range(0, 16, 4):
        c.hline(0, 15, y, 2)
    for x in range(0, 16, 4):
        c.vline(x, 0, 15, 2)
    for y in range(1, 16, 4):
        for x in range(1, 16, 4):
            c.set(x, y, 4)
    return c


def t_bonbon():
    c = tile("B")
    # a wrapped sweet: twisted ends and a striped middle, a one-way raft
    for x in range(16):
        top = 0 if 4 <= x <= 11 else 1 + abs(x - (2 if x < 4 else 13)) // 2
        for y in range(top, 7 - top):
            if 4 <= x <= 11:
                c.set(x, y, 2 if (x // 2) % 2 == 0 else 4)
            else:
                c.set(x, y, 3)
    c.hline(4, 11, 0, 5)
    c.hline(4, 11, 6, 1)
    return c


def t_choc():
    c = tile("B")
    c.rect(0, 0, 16, 16, 7)
    for (x0, y0) in ((0, 0), (8, 0), (0, 8), (8, 8)):
        c.rect(x0 + 1, y0 + 1, 6, 6, 8)
        c.hline(x0 + 1, x0 + 6, y0 + 1, 8)
        c.hline(x0 + 2, x0 + 6, y0 + 6, 6)
        c.vline(x0 + 6, y0 + 2, y0 + 6, 6)
        c.set(x0 + 2, y0 + 2, 9)
    return c


def t_crenel():
    c = t_bricks("C", 1, 3, 2, 4)
    for x in range(16):
        if 4 <= x % 8 <= 7:
            for y in range(0, 5):
                c.set(x, y, 0)
    for x in range(16):
        for y in range(16):
            if c.get(x, y) and not c.get(x, y - 1):
                c.set(x, y, 5)
    return c


def t_crystals():
    c = tile("C")
    for k, (x0, h) in enumerate(((2, 9), (6, 13), (10, 8), (13, 11))):
        for y in range(16 - h, 16):
            w = (y - (16 - h)) // 3
            for x in range(x0 - w, x0 + w + 1):
                c.set(x, y, 5 if x <= x0 else 6 + k % 2)
        c.set(x0, 16 - h, 5)
    return c


def t_column():
    c = tile("C")
    c.rect(4, 0, 8, 16, 3)
    c.vline(5, 0, 15, 4)
    c.vline(6, 0, 15, 5)
    c.vline(10, 0, 15, 2)
    for y in range(0, 16, 5):
        c.hline(4, 11, y, 9)
    return c


def t_banner():
    c = tile("B")
    c.vline(3, 0, 15, 5)
    c.rect(4, 1, 9, 8, 7)
    for y in range(1, 9):
        c.set(12 - (y % 2), y, 0)
    c.rect(5, 3, 5, 3, 6)
    return c


def t_rose_flowers():
    c = tile("C")
    for (x0, y0) in ((3, 10), (10, 8), (7, 13)):
        c.vline(x0, y0, 15, 8)
        c.rect(x0 - 1, y0 - 2, 3, 3, 3)
        c.set(x0, y0 - 1, 4)
    return c


# ---- the King's kitchen (theme 4) -----------------------------------------------------
def t_flag_top():
    c = tile("A")
    c.rect(0, 0, 16, 16, 3)
    c.hline(0, 15, 0, 6)
    c.hline(0, 15, 1, 5)
    c.hline(0, 15, 2, 4)
    c.hline(0, 15, 8, 1)
    c.vline(6, 3, 7, 1)
    c.vline(13, 9, 15, 1)
    c.vline(2, 9, 15, 1)
    for y in range(3, 16):
        for x in range(16):
            v = hashf(x, y, 21) % 13
            if c.get(x, y) == 3 and v == 0:
                c.set(x, y, 2)
            elif c.get(x, y) == 3 and v == 1:
                c.set(x, y, 4)
    c.hline(7, 15, 3, 4)
    return c


def t_flag_fill():
    c = tile("A")
    c.rect(0, 0, 16, 16, 2)
    for y in (0, 8):
        c.hline(0, 15, y, 1)
    c.vline(4, 1, 7, 1)
    c.vline(11, 9, 15, 1)
    for y in range(16):
        for x in range(16):
            if c.get(x, y) == 2 and hashf(x, y, 22) % 9 == 0:
                c.set(x, y, 3)
    c.hline(5, 10, 1, 3)
    c.hline(0, 3, 9, 3)
    return c


def t_chopblock():
    c = tile("B")
    c.rect(0, 0, 16, 16, 3)
    c.rect(0, 0, 16, 4, 4)
    c.hline(0, 15, 0, 7)
    for r, col in ((6, 2), (4, 3), (2, 2)):
        for x in range(8 - r, 8 + r):
            c.set(x, 1 + (1 if abs(x - 8) > r - 2 else 0), col)
    c.vline(0, 0, 15, 2)
    c.vline(15, 0, 15, 1)
    c.hline(0, 15, 15, 1)
    for x in (3, 7, 11):
        c.vline(x, 5, 14, 2)
    return c


def t_sack():
    c = tile("B")
    for y in range(16):
        w = 6 if y < 3 else (7 if y < 6 else 8)
        for x in range(8 - w, 8 + w):
            c.set(x, y, 8 if x < 10 else 9)
    c.rect(6, 0, 4, 3, 10)
    c.hline(5, 10, 3, 2)
    for y in range(6, 15, 3):
        c.set(4 + y % 5, y, 9)
    c.rect(5, 8, 6, 4, 14)
    c.hline(6, 9, 9, 13)
    c.hline(0, 15, 15, 10)
    return c


def t_copperpot():
    c = tile("B")
    c.rect(3, 7, 10, 8, 11)
    c.rect(4, 8, 3, 6, 12)
    c.hline(2, 13, 6, 12)
    c.hline(3, 12, 15, 1)
    c.set(1, 8, 11), c.set(14, 8, 11)
    c.rect(6, 4, 4, 2, 2)
    return c


def t_sausage_string():
    c = tile("B")
    for k in range(4):
        x = 1 + k * 4
        c.rect(x, 9, 3, 6, 13)
        c.set(x, 9, 12)
        c.set(x + 1, 14, 1)
    c.hline(0, 15, 8, 9)
    return c


def t_table():
    c = tile("B")
    c.rect(0, 0, 16, 4, 3)
    c.hline(0, 15, 0, 4)
    c.hline(0, 15, 3, 1)
    c.rect(1, 4, 2, 12, 2)
    c.rect(13, 4, 2, 12, 2)
    c.hline(1, 14, 10, 2)
    return c


def t_bread():
    c = tile("B")
    for y in range(8, 16):
        w = 7 if y > 9 else 5
        for x in range(8 - w, 8 + w):
            c.set(x, y, 4 if y < 11 else 3)
    for x in (4, 8, 11):
        c.set(x, 9, 7)
        c.set(x + 1, 10, 2)
    c.hline(1, 14, 15, 1)
    return c


# ---- Gingerbread Town (theme 5) ---------------------------------------------------------
def t_ginger_top():
    c = tile("A")
    c.rect(0, 0, 16, 16, 3)
    for x in range(16):
        h = 3 + (hashf(x // 2, 0, 31) % 3)
        c.vline(x, 0, h, 5)
        c.set(x, h + 1, 6)
    c.hline(0, 15, 0, 6)
    for y in range(6, 16):
        for x in range(16):
            v = hashf(x, y, 32) % 11
            if v == 0:
                c.set(x, y, 2)
            elif v == 1:
                c.set(x, y, 4)
    c.set(4, 9, 7), c.set(11, 12, 7)
    return c


def t_ginger_fill():
    c = tile("A")
    c.rect(0, 0, 16, 16, 2)
    for y in range(16):
        for x in range(16):
            v = hashf(x, y, 33) % 9
            if v == 0:
                c.set(x, y, 3)
            elif v == 1:
                c.set(x, y, 7)
    c.set(5, 5, 4), c.set(12, 11, 4)
    return c


def t_biscuit():
    c = tile("B")
    c.rect(0, 0, 16, 6, 3)
    c.hline(0, 15, 0, 4)
    c.hline(0, 15, 5, 2)
    c.hline(1, 14, 6, 1)
    for x in (2, 6, 10, 14):
        c.set(x, 2, 2), c.set(x + 1, 3, 2)
    for x in range(0, 16, 2):
        c.set(x, 1, 8)
    return c


def t_ginger_block():
    c = tile("B")
    c.rect(0, 0, 16, 16, 2)
    c.rect(1, 1, 14, 14, 3)
    c.hline(1, 14, 1, 4)
    for k in range(1, 15):        # an iced lattice
        c.set(k, k, 8)
        c.set(15 - k, k, 8)
    c.rect(0, 0, 16, 1, 8)
    c.hline(0, 15, 15, 1)
    c.vline(15, 0, 15, 1)
    c.set(7, 7, 9), c.set(8, 8, 9), c.set(7, 8, 10), c.set(8, 7, 10)
    return c


def t_gumdrop():
    c = tile("B")
    for k, (x0, col) in enumerate(((4, 9), (11, 10), (8, 11))):
        y0 = 10 if k < 2 else 12
        for y in range(y0, 16):
            w = min(3, 1 + (y - y0))
            for x in range(x0 - w, x0 + w + 1):
                c.set(x, y, col)
        c.set(x0 - 1, y0 + 1, 7)
    return c


def t_pretzel():
    c = tile("B")
    c.rect(0, 1, 16, 4, 3)
    c.hline(0, 15, 1, 4)
    c.hline(0, 15, 4, 2)
    for x in range(1, 16, 3):
        c.set(x, 2, 8)
    c.hline(0, 15, 5, 1)
    return c


def t_icecane():
    c = tile("C")
    for y in range(4, 16):
        for x in range(7, 10):
            c.set(x, y, 5 if ((y + x) // 2) % 2 else 4)
    for x in range(7, 13):
        c.set(x, 3 if 8 <= x <= 11 else 4, 5 if x % 2 else 4)
    c.vline(12, 4, 6, 4)
    return c


def t_iced_crenel():
    c = t_bricks("C", 1, 2, 3, 3)
    c.rect(0, 0, 16, 3, 4)
    for x in range(0, 16, 3):
        c.vline(x, 3, 4 + hashf(x, 2, 34) % 2, 4)
    return c



def theme_tiles(theme):
    blank = tile("A")
    if theme == 0:   # the parlour
        T = [t_wood_top(), t_wood_fill(), t_shelf(),
             t_present(ribbon=5, box=3, dark=2, light=4),
             t_present(ribbon=3, box=11, dark=1, light=7, sub_name="C"),
             t_bricks("C", 1, 2, 3, 4), t_leg(), t_trap(), t_nutbox(),
             blank, blank, t_books(), t_glass(), t_toyblock(), t_frame()]
    elif theme == 1:   # sugar meadow and the Christmas wood
        T = [t_sugar_top(), t_sugar_fill(), t_cookie(), t_candy_block(),
             t_present(ribbon=5, box=2, dark=1, light=3),
             t_almond_brick(), t_cane(), t_thistle(), t_nutbox(),
             t_water_top(), t_water(), t_lolli(), t_meringue(), t_almond_brick(), t_trunk()]
    elif theme == 2:   # rooftops
        T = [t_roof_top(), t_roof_fill(), t_ledge(), t_bricks("C", 1, 2, 3, 4),
             t_present(ribbon=5, box=2, dark=1, light=3, sub_name="B"),
             t_bricks("C", 1, 3, 2, 4), t_window(), t_icicles(), t_nutbox(),
             t_water_top(), t_water(), t_vane(), t_gutter(), t_chimney_top(), t_window()]
    elif theme == 4:   # the King's kitchen of the Hard Nut
        T = [t_flag_top(), t_flag_fill(), t_shelf(), t_chopblock(), t_sack(),
             t_bricks("C", 1, 2, 3, 4), t_copperpot(), t_trap(), t_nutbox(),
             t_water_top(), t_water(), t_sausage_string(), t_table(), t_chimney_top(), t_bread()]
    elif theme == 5:   # Gingerbread Town on the Orange Brook
        T = [t_ginger_top(), t_ginger_fill(), t_biscuit(), t_ginger_block(), t_candy_block(),
             t_bricks("C", 1, 2, 3, 4), t_gumdrop(), t_crystals(), t_nutbox(),
             t_water_top(), t_water(), t_icecane(), t_pretzel(), t_iced_crenel(), t_gumdrop()]
    else:   # confection: Bonbonstown, the Rose Lake, Confectionerbury
        T = [t_wafer_top(), t_wafer_fill(), t_bonbon(), t_choc(), t_candy_block(),
             t_bricks("C", 1, 2, 3, 4), t_column(), t_crystals(), t_nutbox(),
             t_water_top(), t_water(), t_banner(), t_meringue(), t_crenel(), t_rose_flowers()]
    assert len(T) == 15
    return T


TILE_FLAGS = {  # cartridge flags per slot: 1 solid, 2 one-way, 4 hazard, 8 water, 16 breakable
    1: 1, 2: 1, 3: 2, 4: 1, 5: 1, 6: 1, 7: 0, 8: 4, 9: 1 | 16, 10: 8, 11: 8, 12: 0, 13: 2, 14: 1, 15: 0}


# ---- sprites ----------------------------------------------------------------------
NUT_LEG = {"k": 1, "V": 2, "v": 3, "l": 4, "W": 5, "w": 6, "S": 7, "s": 8, "R": 9, "B": 10,
           "b": 11, "O": 12, "o": 13, "G": 14, "X": 15}

# Hoffmann: "a lilac hussar's jacket with white cords and buttons, trousers of
# the same, the finest little boots; on his back a narrow, clumsy cloak that
# looked as if it were made of wood, and on his head a miner's cap". The big
# jaw and the white beard are the nutcracker's own.
NUT_TOP = [
    "..........kkkk..........",
    ".........kBBBBk.........",
    "........kBBBBBbk........",
    "........kBBGBBbk........",
    ".......kbbbbbbbbk.......",
    ".......kSSSSSSSsk.......",
    ".......kSWkSSWksk.......",
    ".......kSSSRRSSsk.......",
    ".......kWRkkkkRWk.......",
    ".......kWkWWWWkWk.......",
    ".......kWWwWWwWWk.......",
    "........kwWWWWwk........",
    "......kOVVlWWWWlVVOk....",
    ".....kOovWWWWWWWWvoOk...",
    ".....kOovvvGvvGvvvoOk...",
    ".....kOovWWWWWWWWvoOk...",
    ".....kOkvvvGvvGvvvkOk...",
    "......kkGGGGGGGGGGkk....",
    "......kVvvvvvvvvvvVk....",
]
NUT_LEGS = {
    "stand": ["......kvvvvkkvvvvk......", "......kvvvk..kvvvk......", "......kvvvk..kvvvk......",
              "......kBBBk..kBBBk......", ".....kBBBBk..kBBBBk....."],
    "walk1": ["......kvvvvkkvvvvk......", ".....kvvvk....kvvvk.....", "....kvvvk......kBBk.....",
              "...kBBBk.......kBBBk....", "...kkkkk.......kkkkk...."],
    "walk2": ["......kvvvvkkvvvvk......", "......kvvvkkvvvk........", ".......kvvkkvvk.........",
              ".......kBBkkBBBk........", "......kBBBkkBBBBk......."],
    "walk3": ["......kvvvvkkvvvvk......", ".....kvvvk....kvvvk.....", ".....kBBk......kvvvk....",
              "....kBBBk.......kBBBk...", "....kkkkk.......kkkkk..."],
    "jump": ["......kvvvvkkvvvvk......", ".....kvvvk...kvvvk......", "....kBBBk.....kvvvk.....",
             "....kkkk.......kBBBk....", "...............kkkk....."],
}


def nut_frame(legs, arm):
    rows = NUT_TOP + NUT_LEGS[legs]
    c = from_art(rows, NUT_LEG)
    # the left arm hangs by the cloak
    c.vline(4, 13, 17, 3)
    c.set(4, 18, 7)
    if arm == "rest":       # the sword held down at his side
        c.vline(20, 13, 15, 3)
        c.set(20, 16, 7)
        c.hline(19, 21, 17, 14)
        c.vline(21, 18, 23, 15)
    elif arm == "raise":    # the sword up behind the head
        c.vline(20, 12, 13, 3)
        c.set(20, 11, 7)
        c.hline(19, 21, 10, 14)
        c.vline(21, 0, 9, 15)
        c.vline(22, 1, 8, 6)
    elif arm == "slash":    # the sword thrust forward
        c.vline(20, 13, 14, 3)
        c.set(20, 15, 7)
        c.vline(17, 14, 16, 14)
        c.hline(18, 23, 15, 15)
        c.hline(18, 22, 16, 6)
    elif arm == "hurt":
        c.vline(20, 11, 13, 3)
        c.set(20, 10, 7)
        c.vline(22, 3, 10, 15)
    c.outline(1)
    return c


def nut_frames():
    return [nut_frame("stand", "rest"), nut_frame("walk1", "rest"), nut_frame("walk2", "rest"),
            nut_frame("walk3", "rest"), nut_frame("jump", "raise"), nut_frame("stand", "raise"),
            nut_frame("stand", "slash"), nut_frame("jump", "hurt")]


MURR_LEG = {"k": 1, "D": 2, "F": 3, "L": 4, "W": 5, "e": 6, "n": 7, "S": 8, "s": 9, "Y": 10}
MURR_BODY = [
    "........................",
    "..................k...k.",
    ".................kFk.kFk",
    ".................kFFkFFk",
    "..k..............kFFFFFk",
    ".kFk.............kFeFFek",
    ".kFk.............kFFFnFk",
    ".kDk.......kkkkkkkLWWWk.",
    "..kFk....kkFFDFFDSSSSk..",
    "..kDFk..kFFFDFFDFSYsSk..",
    "...kFkkkFFFFDFFDFFSSk...",
    "....kFFFFFDFFFDFFFWWk...",
    ".....kLLFFFFFFFFFFWk....",
]
MURR_LEGS = {
    "stand": [".....kFFk.kFk..kFFk.kFk.", ".....kFk..kFk...kFk.kFk.", ".....kWk..kWk...kWk.kWk.",
              ".....kk...kk....kk..kk.."],
    "walk1": [".....kFFk.kFk..kFFk.kFk.", "....kFk....kFk.kFk...kFk", "...kWk......kWkWk.....kW",
              "...kk........kkkk......k"],
    "walk2": ["......kFFkkFk...kFFkFk..", "......kFkkFk.....kFkFk..", "......kWkkWk.....kWkWk..",
              "......kk.kk......kk.kk.."],
    "walk3": [".....kFFk.kFk..kFFk.kFk.", "......kFk.kFk..kFk..kFk.", ".......kWkkWk.kWk..kWk..",
              ".......kk.kk..kk...kk..."],
    "jump": ["....kFFFFk....kFFFFFk...", "...kWk..........kWk.....", "........................",
             "........................"],
}


def murr_frame(legs, claw=False):
    rows = MURR_BODY + MURR_LEGS[legs]
    c = from_art(rows, MURR_LEG)
    if claw:   # a swipe of the paw, with three white scratches
        for i in range(3):
            c.set(21 + i % 2, 9 + i * 2, 5)
            c.set(22 + i % 2, 9 + i * 2, 12)
        c.rect(19, 11, 3, 2, 3)
    return c


def murr_frames():
    return [murr_frame("stand"), murr_frame("walk1"), murr_frame("walk2"), murr_frame("walk3"),
            murr_frame("jump"), murr_frame("stand", claw=True), murr_frame("walk2", claw=True),
            murr_frame("jump")]


MOUSE_LEG = {"k": 1, "D": 2, "F": 3, "L": 4, "p": 5, "e": 6, "J": 7, "j": 8, "G": 9, "g": 10,
             "W": 11, "K": 12, "C": 13, "c": 14, "R": 15}
MOUSE_TOP = [
    "................",
    ".....kk.........",
    "....kppk..kk....",
    "....kpLk.kFFk...",
    ".....kkkkFFFFk..",
    "......kFFFFeFk..",
    ".....kFFFFFFFFpk",
    ".....kFFFFFFFkk.",
    "...kkkJJGJJFk...",
    "..kD.kJjGJJk....",
    ".kD..kJJGJJkFk..",
    ".kD..kJjJJJkk...",
]
MOUSE_LEGS = {
    "w1": ["..kD.kJJJJk.....", "...kkkFkkFk.....", ".....kFk.kFk....", "....kkk..kkk...."],
    "w2": ["..kD.kJJJJk.....", "...kkkkFFk......", "......kFFk......", ".....kkkkk......"],
}


def mouse_frame(legs, hat=False, throw=False, squash=False):
    c = from_art(MOUSE_TOP + MOUSE_LEGS[legs], MOUSE_LEG)
    if hat:   # the grenadier's tall red cap
        c.rect(9, 0, 4, 4, 15)
        c.hline(9, 12, 3, 9)
        c.set(10, 0, 9)
    if throw:
        c.rect(12, 8, 2, 2, 3)
        c.rect(13, 5, 3, 3, 13)
    if squash:
        s = Canvas(16, 16)
        for y in range(8):
            for x in range(16):
                s.p[8 + y][x] = c.p[y * 2][x] or c.p[y * 2 + 1][x]
        c = s
    c.outline(1)
    return c


def mouse_frames():
    return [mouse_frame("w1"), mouse_frame("w2"), mouse_frame("w1", hat=True),
            mouse_frame("w2", hat=True, throw=True), mouse_frame("w1", squash=True)]


def king_frames():
    """The Mouse King: a royal robe, a sword, and seven heads on seven necks.
    The crowns are separate sprites, so they can be knocked off one by one."""
    frames = []
    for f in range(3):
        c = Canvas(48, 40)
        # robe
        for y in range(16, 38):
            w = 7 + (y - 16) // 2
            for x in range(24 - w, 24 + w):
                c.set(x, y, 7 if (x + y) % 9 else 8)
            c.set(24 - w, y, 8)
        c.rect(14, 16, 20, 3, 11)       # ermine collar
        for x in range(15, 33, 3):
            c.set(x, 17, 12)
        c.vline(24, 19, 37, 9)          # gold trim
        # feet
        dx = (0, 2, 0)[f]
        c.rect(14 - dx, 37, 7, 3, 3)
        c.rect(27 + dx, 37, 7, 3, 3)
        # sword arm
        c.rect(34, 22, 4, 4, 3)
        if f == 1:
            c.vline(38, 8, 26, 11)
            c.hline(36, 40, 24, 9)
        else:
            c.hline(38, 47, 24, 11)
            c.vline(38, 22, 26, 9)
        # necks and heads in an arc
        for i in range(7):
            hx = 6 + i * 6
            hy = 4 + abs(i - 3) * 2 + (1 if (i + f) % 2 else 0)
            c.vline(hx + 3, hy + 6, 16, 3)
            c.vline(hx + 2, hy + 6, 16, 2)
            for yy in range(6):
                for xx in range(7):
                    dx2, dy2 = xx - 3, yy - 3
                    if dx2 * dx2 + dy2 * dy2 <= 10:
                        c.set(hx + xx, hy + yy, 3 if yy < 4 else 4)
            c.set(hx + 1, hy - 1, 5)
            c.set(hx + 5, hy - 1, 5)
            c.set(hx + 2, hy + 2, 6 if f != 2 else 11)
            c.set(hx + 4, hy + 2, 6 if f != 2 else 11)
            c.set(hx + 3, hy + 5, 5)
        c.outline(1)
        frames.append(c)
    return frames


def crown_frame():
    c = from_art(["k.k.k.k", "kGkGkGk", "kGGGGGk", "kgRgRgk", "kkkkkkk"],
                 {"k": 1, "G": 9, "g": 10, "R": 15})
    return c


def cavalry_frames():
    """The Mouse King's cavalry: a mouse hussar on a grey rat, lance lowered."""
    frames = []
    for f in range(2):
        c = BD.Pic(28, 20)
        # the rat steed
        c.ellipse(13, 13, 9, 4.5, 3)
        c.ellipse(13, 15, 7, 2.5, 4)
        c.ellipse(23, 11, 4, 3, 3)
        c.set(26, 11, 5), c.set(27, 11, 5)
        c.set(23, 10, 6)
        c.ellipse(21, 7, 1.5, 2, 5)
        legs = ((7, 2), (11, -2), (16, 2), (19, -2)) if f == 0 else ((7, -2), (11, 2), (16, -2), (19, 2))
        for x, d in legs:
            c.line(x, 16, x + d, 19, 2)
        for k in range(6):   # the tail
            c.set(4 - k // 2, 12 + k % 3 - (1 if f else 0), 5)
        # saddle cloth and rider
        c.rect(8, 8, 9, 3, 7)
        c.hline(8, 16, 10, 9)
        c.rect(10, 1, 5, 7, 8)
        c.hline(10, 14, 4, 9)
        c.ellipse(15, 0, 2.5, 2.5, 3)
        c.set(16, 0, 6), c.set(13, -1, 5)
        c.rect(11, 0, 4, 1, 15)
        c.line(8, 6, 27, 4 + f, 11)      # the lance
        c.set(27, 4 + f, 13)
        c.outline(1)
        frames.append(c)
    return frames


def queen_frames():
    """Dame Mouserinks, queen of Mouseolia, mother of the seven-headed King,
    in a lace cap and a shawl: she ate the King's bacon in the Tale of the Hard Nut."""
    frames = []
    for f in range(3):
        c = BD.Pic(32, 34)
        c.ellipse(16, 23, 11, 10, 3)            # body
        c.ellipse(15, 25, 7, 7, 4)
        c.poly([(5, 15), (27, 15), (24, 27), (8, 27)], 7)   # the shawl
        c.poly([(9, 16), (23, 16), (16, 26)], 8)
        for x in range(7, 26, 3):
            c.set(x, 27, 9)
        c.ellipse(16, 10, 9, 7, 3)              # head
        c.ellipse(24, 12, 4, 3, 3)
        c.set(28, 12, 5), c.set(27, 13, 5)
        c.ellipse(7, 5, 4, 4, 3), c.ellipse(7, 5, 2, 2, 5)    # ears
        c.ellipse(25, 4, 4, 4, 3), c.ellipse(25, 4, 2, 2, 5)
        c.ellipse(16, 4, 8, 3, 11)              # the lace cap
        for x in range(8, 25, 2):
            c.set(x, 7, 11)
        c.set(16, 1, 15), c.set(15, 1, 15)
        eye = 6 if f != 2 else 11
        c.set(19, 10, eye), c.set(22, 10, eye)
        c.set(19, 9, 12 if f != 2 else 11)
        for k in range(3):                       # whiskers
            c.line(26, 13 + k, 31, 11 + k * 2, 2)
        dy = (0, 1, 0)[f]
        c.rect(9, 31 + dy if dy else 31, 5, 3, 5), c.rect(19, 31, 5, 3, 5)
        for k in range(8):                       # the tail
            c.set(3 - k // 3, 24 + k, 5)
        if f == 1:                               # claws out
            c.rect(26, 18, 4, 3, 3)
            c.set(30, 17, 11), c.set(30, 19, 11)
        c.outline(1)
        frames.append(c)
    return frames


def drosselmeier_frame():
    """Godfather Drosselmeier: lean, a black patch over his right eye, a wig of
    spun glass and a little yellow coat."""
    c = BD.Pic(18, 34)
    c.ellipse(9, 6, 6, 6, 4)                 # the glass wig
    c.ellipse(9, 5, 5, 4, 5)
    c.set(5, 3, 9), c.set(12, 4, 9), c.set(8, 2, 9)
    c.rect(6, 5, 7, 8, 12)                   # face
    c.vline(12, 6, 12, 13)
    c.rect(7, 7, 3, 2, 1)                    # the patch
    c.line(5, 6, 12, 5, 1)
    c.set(11, 8, 1)
    c.set(14, 9, 12), c.set(13, 9, 12)       # the long nose
    c.hline(9, 11, 11, 13)
    c.rect(4, 13, 11, 13, 8)                 # the yellow coat
    c.rect(11, 13, 4, 13, 11)
    c.vline(9, 13, 25, 11)
    for y in (15, 18, 21):
        c.set(8, y, 7)
    c.rect(7, 13, 4, 2, 9)                   # cravat
    c.rect(2, 14, 2, 10, 8), c.set(2, 24, 12)
    c.rect(15, 14, 2, 8, 11), c.set(16, 22, 12)
    c.rect(5, 26, 9, 3, 14)                  # breeches
    c.rect(6, 29, 3, 3, 10), c.rect(10, 29, 3, 3, 10)
    c.rect(5, 32, 4, 2, 1), c.rect(10, 32, 4, 2, 1)
    c.vline(17, 18, 33, 2)                   # his walking stick
    c.set(17, 17, 8)
    c.outline(1)
    return c


def pirlipat_frame():
    """Princess Pirlipat, with her little golden crown."""
    c = BD.Pic(16, 26)
    for x in (4, 7, 10):
        c.vline(x + 1, 0, 2, 8)
    c.rect(4, 2, 8, 2, 8)
    c.ellipse(8, 7, 5, 4, 8)
    c.rect(5, 6, 6, 6, 12)
    c.vline(10, 6, 11, 13)
    c.set(6, 8, 1), c.set(9, 8, 1)
    c.hline(7, 8, 10, 6)
    c.vline(3, 5, 12, 8), c.vline(12, 5, 12, 8)
    c.poly([(5, 12), (11, 12), (15, 25), (1, 25)], 14)
    c.poly([(6, 12), (10, 12), (8, 24)], 9)
    for x in range(1, 16, 2):
        c.set(x, 25, 9)
    c.rect(2, 13, 2, 4, 12), c.rect(12, 13, 2, 4, 12)
    c.outline(1)
    return c


def young_frame():
    """Young Mr Drosselmeier, the Nutcracker freed from the spell, in his
    lilac coat with white cords."""
    c = BD.Pic(18, 32)
    c.ellipse(9, 5, 5, 5, 10)
    c.rect(5, 4, 8, 8, 7)
    c.rect(5, 3, 8, 2, 10)
    c.vline(12, 5, 11, 8)
    c.set(7, 7, 1), c.set(10, 7, 1)
    c.hline(8, 9, 10, 9)
    c.vline(4, 4, 9, 10)
    c.rect(4, 12, 10, 12, 3)
    c.rect(11, 12, 3, 12, 2)
    for y in (14, 17, 20):
        c.hline(5, 12, y, 5)
    c.vline(9, 12, 23, 14)
    c.rect(7, 12, 4, 2, 5)
    c.rect(2, 13, 2, 9, 3), c.set(2, 22, 7)
    c.rect(14, 13, 2, 9, 2), c.set(15, 22, 7)
    c.rect(5, 24, 8, 2, 14)
    c.rect(5, 26, 3, 4, 2), c.rect(10, 26, 3, 4, 2)
    c.rect(4, 30, 4, 2, 10), c.rect(10, 30, 4, 2, 10)
    c.vline(16, 16, 29, 15)
    c.outline(1)
    return c


def miesmies_frame():
    """Miesmies, the pretty white cat Murr writes his verses for."""
    c = murr_frame("stand")
    return recolor(c, {3: 5, 2: 4, 4: 5, 9: 13, 8: 14})



ITEM_LEG = {"k": 1, "L": 2, "M": 3, "D": 4, "G": 5, "g": 6, "Y": 7, "P": 8, "p": 9, "V": 10,
            "C": 11, "O": 12, "y": 13, "R": 14, "W": 15}
WALNUT = ["....kkkk....", "..kkLLMMkk..", ".kLLMMDMMMk.", ".kLMMDMMDMk.", "kLMMDMMDMMDk", "kLMDMMDMMDMk",
          "kMMDMMDMMDMk", "kMDMMDMMDMMk", ".kMMDMMDMDk.", ".kDMMDMDMDk.", "..kkDDDDkk..", "....kkkk...."]
SUGARPLUM = [".....kkV....", "....kVVk....", "...kkkkkk...", "..kpPPPPPk..", ".kpWpPPPPPk.", ".kpppPPPPPk.",
             ".kPPPPPPPPk.", ".kPPPPPPPPk.", ".kPPPPPPPDk.", "..kPPPPPDk..", "...kkkkkk...", "............"]


def recolor(c, mapping):
    d = Canvas(c.w, c.h)
    d.p = [[mapping.get(v, v) for v in row] for row in c.p]
    return d


def item_frames():
    walnut = from_art(WALNUT, ITEM_LEG)
    golden = recolor(walnut, {2: 7, 3: 5, 4: 6})
    golden.set(3, 3, 15)
    golden.set(4, 3, 15)
    plum = from_art(SUGARPLUM, ITEM_LEG)
    candle0 = Canvas(12, 16)
    candle1 = Canvas(12, 16)
    for c in (candle0, candle1):
        c.rect(4, 6, 4, 9, 11)
        c.vline(4, 6, 14, 15)
        c.vline(7, 6, 14, 3)
        c.rect(2, 14, 8, 2, 6)
        c.hline(2, 9, 14, 5)
        c.vline(6, 4, 5, 1)
    candle1.rect(5, 0, 2, 4, 12)
    candle1.set(5, 1, 13)
    candle1.set(6, 2, 13)
    candle1.set(6, 0, 13)
    candle0.outline(1)
    candle1.outline(1)
    cheese = from_art(["..kkkk..", ".kyyyyk.", "kyyRyyyk", "kyyyyRyk", "kRyyyyyk", ".kyyyyk.", "..kkkk..", "........"],
                      {"k": 1, "y": 13, "R": 12})
    return [walnut, golden, plum, candle0, candle1, cheese]


MISC_LEG = {"k": 1, "D": 2, "B": 3, "w": 4, "W": 5, "e": 6, "T": 7, "G": 8, "S": 9, "s": 10,
            "O": 11, "K": 12, "k2": 13, "P": 14, "b": 15}


def fly_frames():
    up = [".....wwW........", "....wWWWw..ww...", "....wWWWwwwWWw..", ".....wwwkwWWWw..",
          "......kTTk.ww...", ".....kTGTTk.....", "...kkDBBBBDk....", "..kDBBBBBBBekk..",
          "..kDBDBDBBBBk...", "...kkBkBkkkk....", "....k.k.k.......", "................"]
    down = ["................", "................", "................", "......kkk.......",
            "......kTTk......", ".....kTGTTk.....", "...kkDBBBBDk....", "..kDBBBBBBBekk..",
            "..kDBDBDBBBBkw..", "..wwkBkBkkwWWw..", ".wWWWw.k..wWWw..", "..www.....ww...."]
    return [from_art(up, MISC_LEG), from_art(down, MISC_LEG)]


def swan_frame():
    c = Canvas(32, 16)
    for y in range(7, 15):
        for x in range(2, 28):
            dx, dy = (x - 14) / 13, (y - 10) / 5
            if dx * dx + dy * dy <= 1 and not (y < 9 and x < 8):
                c.set(x, y, 9 if y < 12 else 10)
    for y in range(0, 9):    # the neck and the head
        c.set(25 - y // 3, y + 2, 9)
        c.set(26 - y // 3, y + 2, 9)
    c.rect(25, 0, 4, 3, 9)
    c.set(29, 1, 11)
    c.set(30, 1, 11)
    c.set(27, 1, 1)
    c.hline(23, 26, 6, 8)     # the golden band round the neck
    for x in range(6, 22, 3):  # wings
        c.set(x, 9, 10)
        c.set(x + 1, 10, 10)
    c.outline(1)
    return c


def raft_frame():
    c = Canvas(32, 10)
    for x in range(32):
        end = min(x, 31 - x)
        t = 0 if end >= 5 else 3 - end // 2
        for y in range(t, 9 - t):
            if end >= 5:
                c.set(x, y, 14 if (x // 3) % 2 else 9)
            else:
                c.set(x, y, 15)
    c.hline(5, 26, 1, 5)
    c.outline(1)
    return c


MARY_LEG = {"k": 1, "H": 11, "h": 13, "S": 12, "s": 13, "W": 9, "w": 10, "P": 14, "B": 15, "R": 6,
            "e": 2}
MARY = [
    "......kkkk......",
    ".....kHHHHk.....",
    "....kHHHHHHk....",
    "...kHHSSSSHHk...",
    "...kHSeSSeSHk...",
    "...kHSSSSSSHk...",
    "...kHHSRRSHHk...",
    "....kHkSSkHk....",
    "....kkWWWWkk....",
    "...kWWWPPWWWk...",
    "..kWWWWPPWWWWk..",
    "..kSkWWWWWWkSk..",
    "..kSkWWwWWWkSk..",
    "...kkWWWWWWkk...",
    "...kWWwWWWWWk...",
    "...kWWWWWwWWk...",
    "..kWWwWWWWWWWk..",
    "..kWWWWWWwWWWk..",
    ".kWWWWWwWWWWWWk.",
    ".kkkkkkkkkkkkkk.",
    ".....kSk.kSk....",
    ".....kSk.kSk....",
    "....kkkk.kkkk...",
    "................",
]


def mary_frame():
    return from_art(MARY, MARY_LEG)


def fx_frames():
    sparkle = []
    for r in range(3):
        c = Canvas(8, 8)
        L = r + 1
        for d in range(-L, L + 1):
            c.set(3 + d, 3, 1 if abs(d) < L else 3)
            c.set(3, 3 + d, 1 if abs(d) < L else 3)
        if r == 2:
            for d in (1, 2):
                c.set(3 + d, 3 + d, 3)
                c.set(3 - d, 3 - d, 3)
                c.set(3 + d, 3 - d, 3)
                c.set(3 - d, 3 + d, 3)
        sparkle.append(c)
    heart = from_art([".kk.kk..", "kRRkRRk.", "kRWRRRk.", "kRRRRRk.", ".kRRRk..", "..kRk...", "...k....",
                      "........"], {"k": 9, "R": 7, "W": 8})
    heart_empty = from_art([".kk.kk..", "kddkddk.", "kdddddk.", "kdddddk.", ".kdddk..", "..kdk...",
                            "...k....", "........"], {"k": 12, "d": 15})
    snow = from_art(["..1.", ".121", "..1.", "...."], {"1": 2, "2": 1})
    puff = []
    for r in range(3):
        c = Canvas(12, 12)
        for y in range(12):
            for x in range(12):
                dx, dy = x - 5.5, y - 5.5
                d = dx * dx + dy * dy
                if (r * 3) ** 2 <= d <= (r * 3 + 3) ** 2 and hashf(x, y, r) % 3:
                    c.set(x, y, 1 if r < 2 else 2)
        puff.append(c)
    return sparkle + [heart, heart_empty, snow] + puff


def icon_frames():
    """8x8 lives icons for the HUD: the Nutcracker's head and Murr's head."""
    nut = from_art(["..kkk...", ".kBBGk..", "kbbbbbk.", "kSkSkSk.", "kSSRSSk.", "kWkkkWk.", ".kWWWk..",
                    "..kkk..."], NUT_LEG)
    murr = from_art(["k.....k.", "kFk.kFk.", "kFFFFFk.", "kFeFeFk.", "kFFnFFk.", ".kWWWk..", "..kkk...",
                     "........"], MURR_LEG)
    return [nut, murr]


# ---- encoding ---------------------------------------------------------------------
def pack4(c):
    out = bytearray()
    if c.w % 2:
        for row in c.p:
            row.append(0)
        c.w += 1
    for y in range(c.h):
        for x in range(0, c.w, 2):
            a, b = c.p[y][x], c.p[y][x + 1]
            assert 0 <= a < 16 and 0 <= b < 16
            out.append((a << 4) | b)
    return bytes(out)


def c_array(name, data, ctype="uint8_t", per=24):
    lines = [f"static const {ctype} {name}[{len(data)}] = {{"]
    for i in range(0, len(data), per):
        chunk = data[i:i + per]
        if ctype == "uint16_t":
            lines.append("    " + ", ".join(f"0x{v:04x}" for v in chunk) + ",")
        else:
            lines.append("    " + ", ".join(str(v) for v in chunk) + ",")
    lines.append("};")
    return "\n".join(lines)


def main():
    out = []
    out.append("/* Generated by tools/build_art.py: do not edit. */")
    # palettes
    fixed = [rgb565(c) for c in FIXED]
    sprite_pal = []
    for p in (P_NUT, P_MURR, P_MICE, P_ITEM, P_MISC, P_FX):
        sprite_pal += [rgb565(c) for c in p]
    sprite_pal += [rgb565(c) for c in P_TITLE]
    assert len(sprite_pal) == 128
    stage_pal = []
    for st in STAGES:
        stage_pal += [rgb565(c) for c in stage_palette(st)]
    out.append(f"#define NUM_STAGES {len(STAGES)}")
    out.append(c_array("pal_fixed", fixed, "uint16_t", 8))
    out.append(c_array("pal_sprites", sprite_pal, "uint16_t", 8))
    out.append(c_array("pal_stages", stage_pal, "uint16_t", 8))
    out.append(c_array("stage_theme", THEME_OF_STAGE))

    # font: ASCII 32..95 (capitals), 8 bytes per glyph, MSB = left
    glyphs = bytearray()
    for code in range(32, 96):
        rows = FONT.get(chr(code), FONT[" "]).split("|")
        for y in range(8):
            row = rows[y] if y < len(rows) else ""
            b = 0
            for x, ch in enumerate(row[:8]):
                if ch == "#":
                    b |= 0x80 >> x
            glyphs.append(b)
    out.append(c_array("font8", glyphs))

    # tiles
    tiles = bytearray()
    tinfo = []
    all_tiles = []
    for theme in range(6):
        T = theme_tiles(theme)
        tiles += bytes(128)           # slot 0: empty
        tinfo.append(0)
        all_tiles.append(None)
        for i, t in enumerate(T, start=1):
            tiles += pack4(t)
            tinfo.append(TILE_FLAGS[i] | (t.sub << 6))
            all_tiles.append(t)
    out.append(c_array("tile_px", tiles))
    out.append(c_array("tile_info", tinfo))

    # sprites: one big pixel array and a frame table (offset, w, h, palette base)
    groups = [
        ("NUT", nut_frames(), 128), ("MURR", murr_frames(), 144), ("MOUSE", mouse_frames(), 160),
        ("KING", king_frames(), 160), ("CROWN", [crown_frame()], 160), ("ITEM", item_frames(), 176),
        ("FLY", fly_frames(), 192), ("SWAN", [swan_frame()], 192), ("RAFT", [raft_frame()], 176),
        ("MARY", [mary_frame()], 192), ("FX", fx_frames(), 208), ("ICON", icon_frames(), 128),
        ("CAVALRY", cavalry_frames(), 160), ("QUEEN", queen_frames(), 160),
        ("DROSS", [drosselmeier_frame()], 192), ("PIRLIPAT", [pirlipat_frame()], 192),
        ("YOUNG", [young_frame()], 128), ("MIES", [miesmies_frame()], 144),
    ]
    px = bytearray()
    off, ws, hs, pals = [], [], [], []
    defs = []
    n = 0
    sheet_frames = []
    for name, frames, base in groups:
        defs.append(f"#define SPR_{name} {n}")
        for k, f in enumerate(frames):
            if name == "ICON" and k == 1:
                base = 144
            off.append(len(px))
            ws.append(f.w)
            hs.append(f.h)
            pals.append(base)
            px += pack4(f)
            sheet_frames.append((f, base))
            n += 1
    defs.append(f"#define SPR_COUNT {n}")
    out += defs
    out.append(c_array("spr_px", px))
    out.append(c_array("spr_off", off, "uint16_t", 12))
    out.append(c_array("spr_w", ws))
    out.append(c_array("spr_h", hs))
    out.append(c_array("spr_pal", pals))
    assert len(px) < 65536

    # backdrop props: 4 bpp pictures on the prop palette (32..47) and where each
    # stage places them (tools/art_backdrops.py)
    names = []
    for _, places in BD.STAGE_PROPS:
        for pl in places:
            if pl[0] not in names:
                names.append(pl[0])
    ppx = bytearray()
    poff, pw, ph = [], [], []
    props = {}
    for nm in names:
        pic = BD.PROPS[nm]()
        props[nm] = pic
        poff.append(len(ppx))
        ppx += pack4(pic)
        pw.append(pic.w)
        ph.append(pic.h)
    place, pstart = [], [0]
    for _, places in BD.STAGE_PROPS:
        for nm, layer, period, offset, ybot, mirror in places:
            place += [names.index(nm), layer | (mirror << 1), period, offset, ybot]
        pstart.append(len(place) // 5)
    out.append(f"#define PROP_COUNT {len(names)}")
    out.append(c_array("prop_px", ppx))
    out.append(c_array("prop_off", poff, "uint16_t", 12))
    out.append(c_array("prop_w", pw))
    out.append(c_array("prop_h", ph))
    out.append(c_array("prop_place", place, "uint16_t", 10))
    out.append(c_array("prop_start", pstart))
    assert len(ppx) < 65536

    gen = ROOT / "src/gen"
    gen.mkdir(parents=True, exist_ok=True)
    (gen / "art.inc").write_text("\n".join(out) + "\n")
    print(f"art: {len(px)} sprite bytes in {n} frames, {len(tiles)} tile bytes, "
          f"{len(glyphs)} font bytes, {len(ppx)} prop bytes in {len(names)} props, "
          f"palettes {len(stage_pal)} + 144 entries")

    # contact sheet
    try:
        from PIL import Image
    except ImportError:
        return
    full = []
    for st in STAGES[:1]:
        full = FIXED + stage_palette(st) + P_NUT + P_MURR + P_MICE + P_ITEM + P_MISC + P_FX + P_TITLE
    scale = 3
    W = 640
    img = Image.new("RGB", (W, 1900), (40, 40, 60))
    x = y = 4
    rowh = 0
    for f, base in sheet_frames:
        if x + f.w * scale > W:
            x = 4
            y += rowh + 4
            rowh = 0
        for yy in range(f.h):
            for xx in range(f.w):
                v = f.p[yy][xx]
                if v:
                    col = full[base + v]
                    for sy in range(scale):
                        for sx in range(scale):
                            img.putpixel((x + xx * scale + sx, y + yy * scale + sy), col)
        x += f.w * scale + 4
        rowh = max(rowh, f.h * scale)
    y += rowh + 8
    # tiles of every theme with the first stage of that theme
    for theme in range(6):
        st = STAGES[THEME_OF_STAGE.index(theme)]
        pal = FIXED + stage_palette(st)
        x = 4
        for i in range(1, 16):
            t = all_tiles[theme * 16 + i]
            for yy in range(16):
                for xx in range(16):
                    v = t.p[yy][xx]
                    col = pal[64 + t.sub * 16 + v] if v else (20, 20, 30)
                    for sy in range(2):
                        for sx in range(2):
                            img.putpixel((x + xx * 2 + sx, y + yy * 2 + sy), col)
            x += 36
        y += 36
    # the backdrop props, each with the palette of its stage
    x, rowh = 4, 0
    y += 6
    for si, (pal15, places) in enumerate(BD.STAGE_PROPS):
        pal = [(0, 0, 0)] + list(pal15)
        for nm in dict.fromkeys(pl[0] for pl in places):
            pic = props[nm]
            if x + pic.w * 2 > W:
                x = 4
                y += rowh + 4
                rowh = 0
            for yy in range(pic.h):
                for xx in range(pic.w):
                    v = pic.p[yy][xx]
                    if v:
                        for sy in range(2):
                            for sx in range(2):
                                img.putpixel((x + xx * 2 + sx, y + yy * 2 + sy), pal[v])
            x += pic.w * 2 + 4
            rowh = max(rowh, pic.h * 2)
    img = img.crop((0, 0, W, min(1900, y + rowh + 4)))
    (ROOT / "assets/png").mkdir(parents=True, exist_ok=True)
    img.save(ROOT / "assets/png/sheet.png")


if __name__ == "__main__":
    main()
