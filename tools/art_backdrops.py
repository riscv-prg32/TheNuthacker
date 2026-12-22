"""Painted backdrop props of The Nuthacker: the big pictures behind the play.

Imported by tools/build_art.py. Every prop is drawn here, in code, from the text
of Hoffmann's tale: the grandfather clock with Godfather Drosselmeier's gilt
owl, the parlour fireplace, Mary's doll and Fred's drum in the glass cupboard,
the royal kitchen of the Hard Nut, the church spire over Murr's roofs, the
Almond and Raisin Gate, a Christmas tree hung with gold and silver fruit,
the houses of Gingerbread Town, the towers of Bonbonstown and the Marzipan
Castle of Confectionerbury.

A prop is 4 bits per pixel; nibble n is entry n of its stage's 16-colour prop
palette (palette entries 32..47), nibble 0 is transparent. Entries 12..14 of
every prop palette are cycled by the cartridge where they are flames.
"""
from __future__ import annotations

import math


class Pic:
    """A small canvas with the primitives a pixel painter needs."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.p = [[0] * w for _ in range(h)]

    def set(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h and c is not None:
            self.p[y][x] = c      # 0 erases: windows and arches are cut out

    def get(self, x, y):
        return self.p[y][x] if 0 <= x < self.w and 0 <= y < self.h else 0

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def hline(self, x0, x1, y, c):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.set(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)

    def ellipse(self, cx, cy, rx, ry, c, shade=None):
        """Filled ellipse; shade(dx, dy) may return a colour per pixel."""
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                dx, dy = (x + 0.5 - cx) / max(rx, 0.5), (y + 0.5 - cy) / max(ry, 0.5)
                if dx * dx + dy * dy <= 1.0:
                    self.set(x, y, shade(dx, dy) if shade else c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
                if (y0 <= y + 0.5 < y1) or (y1 <= y + 0.5 < y0):
                    xs.append(x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(math.ceil(xs[k] - 0.5)), int(math.floor(xs[k + 1] - 0.5)) + 1):
                    self.set(x, y, c)

    def outline(self, c=1):
        add = []
        for y in range(self.h):
            for x in range(self.w):
                if self.p[y][x] == 0 and any(self.get(x + dx, y + dy) not in (0, c)
                                             for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    add.append((x, y))
        for x, y in add:
            self.p[y][x] = c

    def shade_v(self, x, y, w, h, cols):
        """Vertical bands of colours, dithered at the seams (a 2x2 checker)."""
        n = len(cols)
        for yy in range(h):
            t = yy * (n - 1) * 2 / max(h - 1, 1)
            i, f = int(t // 2), t % 2
            for xx in range(w):
                c = cols[min(i + (1 if f >= 1 and (xx + yy) & 1 else 0), n - 1)]
                if self.get(x + xx, y + yy):
                    self.set(x + xx, y + yy, c)

    def recolor(self, frm, to, x0=0, y0=0, x1=None, y1=None):
        x1 = self.w if x1 is None else x1
        y1 = self.h if y1 is None else y1
        for y in range(y0, y1):
            for x in range(x0, x1):
                if self.p[y][x] == frm:
                    self.p[y][x] = to


def hashf(x, y, s=0):
    v = (x * 374761393 + y * 668265263 + s * 2246822519) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return (v ^ (v >> 16)) & 0xFFFF


# ---- 0. the parlour: the grandfather clock with the gilt owl, the fireplace ---------------
PAL_PARLOUR = [(20, 12, 8), (60, 32, 16), (100, 56, 26), (146, 90, 42), (196, 138, 70), (130, 90, 20),
               (210, 160, 50), (255, 226, 120), (238, 230, 208), (110, 44, 32), (166, 72, 50),
               (150, 30, 10), (240, 110, 30), (255, 214, 90), (140, 130, 124)]


def clock():
    """The tall clock of the Stahlbaums' parlour, with Drosselmeier's gilt owl
    on top, its wings spread over the clock, at midnight."""
    W, H = 32, 104
    c = Pic(W, H)
    # the owl, wings spread down over the hood
    c.poly([(16, 4), (2, 18), (4, 22), (16, 14), (28, 22), (30, 18)], 6)
    for k in range(4):   # feathers
        c.line(16 - 3 - k * 3, 9 + k * 2, 16 - 4 - k * 3, 13 + k * 2, 5)
        c.line(16 + 3 + k * 3, 9 + k * 2, 16 + 4 + k * 3, 13 + k * 2, 5)
    c.ellipse(16, 9, 5, 6, 7)
    c.ellipse(16, 11, 3, 3, 6)
    c.set(14, 7, 1), c.set(18, 7, 1)          # eyes
    c.set(13, 6, 8), c.set(19, 6, 8)
    c.set(16, 9, 5)                             # beak
    c.set(13, 2, 6), c.set(19, 2, 6), c.set(13, 3, 7), c.set(19, 3, 7)   # ear tufts
    # the hood with an arched top
    c.rect(5, 16, 22, 26, 3)
    c.ellipse(16, 18, 11, 5, 3)
    c.rect(4, 38, 24, 3, 4)
    c.hline(5, 26, 16, 4)
    # the dial: white, gold ring, numerals as dots, hands at twelve
    c.ellipse(16, 28, 9, 9, 6)
    c.ellipse(16, 28, 8, 8, 8)
    for i in range(12):
        a = i * math.pi / 6
        c.set(16 + round(6.5 * math.sin(a)), 28 - round(6.5 * math.cos(a)), 1 if i % 3 == 0 else 14)
    c.vline(16, 22, 28, 1)
    c.vline(17, 24, 28, 1)
    c.set(16, 28, 6)
    # the trunk with the pendulum window
    c.rect(8, 41, 16, 48, 2)
    c.vline(8, 41, 88, 3)
    c.vline(23, 41, 88, 1)
    c.rect(11, 46, 10, 34, 1)
    c.rect(12, 47, 8, 32, 2)
    c.vline(16, 47, 70, 6)
    c.ellipse(16, 72, 3, 3, 7)
    c.set(15, 71, 8)
    for y in range(48, 78, 6):
        c.set(13, y, 3)
    # the plinth
    c.rect(5, 89, 22, 12, 3)
    c.rect(5, 89, 22, 2, 4)
    c.rect(4, 100, 24, 4, 2)
    c.rect(7, 92, 18, 6, 2)
    c.outline(1)
    return c


def fireplace():
    W, H = 80, 64
    c = Pic(W, H)
    # brick surround
    c.rect(4, 14, 72, 50, 10)
    for y in range(14, 64, 4):
        off = 0 if (y // 4) % 2 else 4
        c.hline(4, 75, y, 9)
        for x in range(4 + off, 76, 8):
            c.vline(x, y, y + 3, 9)
    # the mantel shelf
    c.rect(0, 8, 80, 6, 3)
    c.hline(0, 79, 8, 4)
    c.hline(0, 79, 13, 1)
    c.rect(2, 14, 76, 2, 2)
    # candlesticks and a clock on the mantel
    for x in (10, 66):
        c.rect(x, 4, 3, 4, 6)
        c.rect(x - 1, 6, 5, 2, 6)
        c.rect(x + 1, 0, 1, 4, 8)
        c.set(x + 1, 0, 13)
    c.ellipse(40, 4, 5, 4, 6)
    c.ellipse(40, 4, 3, 3, 8)
    c.set(40, 3, 1), c.set(40, 4, 1)
    # the hearth opening
    c.poly([(18, 64), (18, 30), (22, 24), (58, 24), (62, 30), (62, 64)], 1)
    c.rect(16, 24, 48, 3, 15)
    # logs and the fire (cycled 12..14)
    c.rect(24, 56, 32, 4, 2)
    c.rect(28, 53, 24, 3, 3)
    for k in range(9):
        x = 26 + k * 3
        h = 10 + (hashf(k, 1, 7) % 12)
        for y in range(53 - h, 53):
            t = (53 - y) / h
            c.set(x + (1 if t > 0.6 else 0), y, 14 if t < 0.35 else (13 if t < 0.7 else 12))
            c.set(x + 1, y, 13 if t < 0.5 else 12)
    # the fender
    c.hline(16, 63, 62, 6)
    c.hline(16, 63, 63, 5)
    for x in range(18, 63, 5):
        c.vline(x, 59, 61, 6)
    # three stockings hanging from the mantel
    for i, x in enumerate((24, 38, 52)):
        col = (11, 8, 11)[i]
        c.rect(x, 16, 5, 9, col)
        c.rect(x, 24, 8, 4, col)
        c.hline(x, x + 4, 16, 8)
        c.hline(x, x + 4, 17, 8)
    c.outline(1)
    return c


# ---- 1. the glass cupboard: Mary's doll Clara and Fred's drum ----------------------------
PAL_CUPBOARD = [(24, 14, 10), (70, 40, 24), (120, 74, 40), (176, 116, 64), (255, 212, 62), (170, 120, 30),
                (255, 222, 196), (220, 160, 130), (230, 90, 130), (150, 40, 90), (250, 250, 250),
                (60, 90, 190), (30, 40, 110), (220, 40, 50), (130, 190, 250)]


def doll():
    """Miss Clara, Mary's new doll, sitting on her shelf in a pink silk dress."""
    c = Pic(36, 52)
    c.ellipse(18, 36, 14, 12, 9)        # the skirt, spread as she sits
    c.ellipse(18, 35, 12, 10, 8)
    for x in range(8, 30, 4):
        c.line(x, 28, x - 2 + (x - 18) // 4, 46, 9)
    c.rect(4, 44, 28, 4, 10)           # lace hem
    for x in range(4, 32, 2):
        c.set(x, 47, 11)
    c.rect(13, 18, 10, 12, 8)          # bodice
    c.hline(13, 22, 18, 10)
    c.rect(16, 20, 4, 6, 10)
    c.rect(8, 20, 5, 3, 6), c.rect(23, 20, 5, 3, 6)    # arms
    c.rect(6, 22, 3, 3, 6), c.rect(27, 22, 3, 3, 6)
    c.ellipse(18, 10, 7, 8, 6)         # the head
    c.ellipse(18, 6, 8, 6, 5)          # golden curls
    for x in (10, 11, 25, 26):
        c.vline(x, 6, 16, 5)
    c.set(15, 10, 12), c.set(21, 10, 12)
    c.set(15, 9, 10), c.set(21, 9, 10)
    c.set(18, 14, 13), c.set(17, 14, 13)
    c.set(13, 12, 7), c.set(23, 12, 7)
    c.ellipse(18, 2, 6, 2, 13)         # a red ribbon
    c.rect(12, 47, 4, 4, 13), c.rect(20, 47, 4, 4, 13)    # shoes
    c.outline(1)
    return c


def drum():
    c = Pic(26, 26)
    c.rect(2, 6, 22, 16, 13)
    c.ellipse(13, 6, 11, 4, 10)
    c.ellipse(13, 6, 9, 3, 11)
    c.ellipse(13, 22, 11, 3, 4)
    c.rect(2, 7, 22, 2, 4), c.rect(2, 19, 22, 2, 4)
    for k in range(6):
        x = 3 + k * 4
        c.line(x, 9, x + 2, 18, 11)
        c.line(x + 2, 9, x, 18, 11)
    c.line(4, 0, 12, 5, 3), c.line(22, 0, 15, 5, 3)    # the sticks
    c.set(4, 0, 4), c.set(22, 0, 4)
    c.outline(1)
    return c


def hussar():
    """One of Fred's toy hussars, wooden, with a shako and a sabre."""
    c = Pic(16, 36)
    c.rect(5, 0, 6, 7, 12)
    c.hline(5, 10, 6, 5)
    c.rect(7, 1, 2, 2, 4)
    c.rect(5, 7, 6, 5, 7)
    c.set(6, 9, 1), c.set(9, 9, 1)
    c.hline(6, 9, 11, 1)
    c.rect(4, 12, 8, 10, 13)
    for y in range(13, 21, 2):
        c.hline(5, 10, y, 5)
    c.rect(4, 22, 8, 8, 11)
    c.vline(7, 24, 29, 12)
    c.rect(4, 30, 3, 5, 1), c.rect(9, 30, 3, 5, 1)
    c.rect(2, 13, 2, 8, 13), c.rect(12, 13, 2, 8, 13)
    c.vline(14, 6, 20, 11)
    c.rect(1, 34, 14, 2, 3)
    c.outline(1)
    return c


# ---- 2. the King's kitchen of the Hard Nut -------------------------------------------
PAL_KITCHEN = [(16, 12, 12), (58, 54, 60), (98, 94, 100), (150, 144, 140), (120, 56, 24), (196, 104, 48),
               (250, 170, 100), (130, 36, 36), (196, 80, 66), (80, 48, 24), (140, 90, 50),
               (150, 30, 10), (240, 110, 30), (255, 214, 90), (240, 230, 200)]


def hearth():
    """The great hearth where the Queen made the sausages for the King's feast,
    the night Dame Mouserinks ate the bacon."""
    W, H = 96, 80
    c = Pic(W, H)
    # the stone chimney breast
    c.rect(6, 0, 84, 80, 3)
    for y in range(0, 80, 8):
        off = 0 if (y // 8) % 2 else 8
        c.hline(6, 89, y, 2)
        for x in range(6 + off, 90, 16):
            c.vline(x, y, y + 7, 2)
            if hashf(x, y, 3) % 3 == 0:
                c.hline(x + 1, x + 6, y + 1, 4)
    # the great arch
    c.poly([(16, 80), (16, 38), (24, 28), (36, 22), (60, 22), (72, 28), (80, 38), (80, 80)], 1)
    for k, (x, y) in enumerate(((16, 38), (21, 31), (28, 26), (37, 22), (48, 21), (59, 22), (68, 26), (75, 31), (80, 38))):
        c.rect(x - 3, y - 3, 6, 5, 4 if k % 2 else 3)
        c.hline(x - 3, x + 2, y - 3, 4)
    # fire and logs
    c.rect(28, 72, 40, 5, 10)
    c.rect(34, 68, 28, 4, 11)
    for k in range(12):
        x = 30 + k * 3
        h = 12 + hashf(k, 2, 9) % 14
        for y in range(70 - h, 70):
            t = (70 - y) / h
            c.set(x, y, 14 if t < 0.3 else (13 if t < 0.65 else 12))
            c.set(x + 1, y, 13 if t < 0.5 else 12)
    # the cauldron on a chain
    c.vline(48, 22, 46, 2)
    for y in range(24, 46, 3):
        c.set(47, y, 3)
    c.ellipse(48, 54, 13, 9, 1)
    c.ellipse(48, 52, 11, 6, 2)
    c.ellipse(48, 47, 11, 3, 15)
    c.hline(36, 60, 46, 1)
    c.set(42, 52, 3), c.set(43, 51, 3)
    # copper pans hanging on the breast
    for x, r in ((8, 5), (86, 6)):
        c.ellipse(x, 18, r, r, 5)
        c.ellipse(x, 18, r - 1, r - 1, 6)
        c.set(x - 2, 16, 7), c.set(x - 1, 15, 7)
        c.vline(x, 4, 18 - r, 11)
    c.outline(1)
    return c


def sausages():
    """A rack under the rafters, hung with sausages, a ham and copper pots."""
    W, H = 72, 40
    c = Pic(W, H)
    c.rect(0, 0, 72, 4, 10)
    c.hline(0, 71, 0, 11)
    c.vline(2, 0, 3, 1), c.vline(69, 0, 3, 1)
    # a string of sausages, in loops
    for k in range(8):
        x = 4 + k * 5
        y = 6 + int(4 * math.sin(k * 0.9))
        c.ellipse(x + 2, y + 4, 2.5, 4.5, 9)
        c.vline(x + 1, y + 2, y + 5, 8)
        c.set(x + 3, y + 2, 15)
        c.vline(x + 2, 3, y, 15)
    # a ham
    c.ellipse(52, 16, 6, 10, 8)
    c.ellipse(52, 15, 5, 8, 9)
    c.vline(52, 3, 7, 15)
    c.rect(51, 25, 3, 3, 15)
    # two pots
    for x, w in ((60, 9), (45, 0)):
        if not w:
            continue
        c.vline(x + 4, 3, 22, 1)
        c.rect(x, 22, w, 8, 6)
        c.hline(x - 1, x + w, 22, 7)
        c.rect(x + 1, 29, w - 2, 2, 5)
    # garlic and onions
    for k in range(3):
        c.ellipse(36 + k * 3, 30 + k, 2, 2.5, 15)
        c.vline(36 + k * 3, 3, 28 + k, 10)
    c.outline(1)
    return c


# ---- 3. Murr's rooftops: the church spire --------------------------------------------
PAL_ROOFS = [(8, 8, 20), (24, 26, 56), (40, 44, 84), (62, 68, 112), (92, 98, 146), (200, 210, 240),
             (250, 250, 255), (255, 220, 110), (200, 140, 50), (255, 212, 62), (150, 110, 30),
             (120, 60, 40), (170, 90, 60), (210, 130, 90), (160, 170, 200)]


def spire():
    W, H = 44, 136
    c = Pic(W, H)
    # the needle with snow on its ribs
    c.poly([(22, 6), (14, 54), (30, 54)], 3)
    c.poly([(22, 6), (22, 54), (30, 54)], 2)
    for y in range(14, 54, 8):
        w = (y - 6) * 8 // 48
        c.hline(22 - w, 22 + w, y, 6)
        c.hline(22 - w, 22, y + 1, 5)
    c.vline(22, 0, 6, 10)
    c.hline(19, 25, 2, 10)
    c.set(22, 0, 9)
    # the belfry with its clock (lit)
    c.rect(12, 54, 20, 30, 4)
    c.rect(12, 54, 20, 3, 6)
    c.rect(26, 57, 6, 27, 3)
    c.ellipse(22, 66, 6, 6, 10)
    c.ellipse(22, 66, 5, 5, 8)
    c.vline(22, 62, 66, 1), c.hline(22, 25, 66, 1)
    for x in (15, 25):
        c.rect(x, 74, 4, 8, 1)
        c.rect(x, 76, 4, 6, 9 if x == 15 else 8)
        c.ellipse(x + 2, 75, 2, 2, 1)
    # the tower
    c.rect(8, 84, 28, 52, 3)
    c.rect(8, 84, 28, 3, 6)
    c.rect(28, 87, 8, 49, 2)
    for y in range(90, 136, 6):
        c.hline(8, 35, y, 2)
    for y, x in ((96, 14), (112, 20), (96, 26)):
        c.rect(x, y, 4, 9, 1)
        c.rect(x, y + 2, 4, 7, 8)
        c.set(x + 1, y + 3, 7)
    c.outline(1)
    return c


def lamp():
    c = Pic(12, 60)
    c.vline(5, 14, 58, 3)
    c.vline(6, 14, 58, 2)
    c.rect(3, 56, 6, 4, 2)
    c.poly([(2, 4), (10, 4), (9, 12), (3, 12)], 8)
    c.rect(4, 5, 4, 6, 7)
    c.hline(1, 10, 3, 2)
    c.hline(2, 9, 12, 2)
    c.hline(1, 10, 2, 6)
    c.rect(4, 13, 4, 2, 2)
    c.outline(1)
    return c


# ---- 4. the Sugar-candy Meadow: the Almond and Raisin Gate -------------------------------
PAL_MEADOW = [(70, 40, 40), (150, 104, 70), (200, 150, 110), (236, 200, 160), (255, 240, 220),
              (90, 40, 80), (140, 70, 120), (255, 150, 190), (255, 200, 226), (90, 180, 120),
              (160, 230, 170), (230, 60, 90), (255, 255, 255), (255, 214, 90), (200, 170, 240)]


def gate_half():
    """The left half of the Almond and Raisin Gate (drawn mirrored)."""
    W, H = 52, 100
    c = Pic(W, H)
    # the tower
    c.rect(2, 22, 22, 78, 3)
    c.rect(18, 22, 6, 78, 2)
    c.rect(0, 18, 26, 6, 4)
    for x in range(0, 26, 6):
        c.rect(x, 12, 4, 6, 4)
    # a cone roof of pink sugar
    c.poly([(13, 0), (1, 12), (25, 12)], 8)
    c.poly([(13, 0), (13, 12), (25, 12)], 7)
    c.set(13, 0, 13)
    # the arch and the wall
    c.rect(24, 38, 28, 62, 3)
    c.rect(24, 32, 28, 6, 4)
    for x in range(26, 52, 6):
        c.rect(x, 27, 4, 5, 4)
    c.poly([(52, 100), (52, 54), (44, 56), (38, 62), (34, 72), (34, 100)], 0)
    for k, (x, y) in enumerate(((34, 72), (36, 64), (40, 58), (46, 55), (52, 54))):
        c.ellipse(x, y, 3, 2, 4 if k % 2 else 2)
    # almonds and raisins studding the stone
    for y in range(26, 100, 6):
        for x in range(2, 52, 7):
            if c.get(x, y) in (3, 2):
                v = hashf(x, y, 4) % 5
                if v < 2:
                    c.ellipse(x + 2, y + 1, 2.5, 1.5, 2 if v == 0 else 4)
                elif v == 2:
                    c.ellipse(x + 2, y + 1, 1.5, 1.5, 6)
                    c.set(x + 2, y + 2, 5)
    # a window with sugar glass
    c.rect(9, 40, 8, 12, 0)
    c.ellipse(13, 40, 4, 3, 0)
    c.rect(10, 41, 6, 11, 15)
    c.ellipse(13, 41, 3, 2, 15)
    c.vline(13, 39, 51, 0)
    # a pennant
    c.vline(13, -6, 0, 1)
    c.outline(1)
    return c


def candy_tree():
    c = Pic(26, 52)
    c.rect(11, 22, 4, 30, 12)
    for y in range(22, 52, 4):
        c.hline(11, 14, y, 11)
        c.hline(11, 14, y + 1, 11)
    c.ellipse(13, 12, 12, 11, 7)
    c.ellipse(13, 12, 10, 9, 8)
    for a in range(0, 360, 30):
        r = 8 - (a // 30) % 3 * 2
        c.set(13 + round(r * math.cos(math.radians(a))), 12 + round(r * math.sin(math.radians(a))), 12)
    for k in range(5):
        c.ellipse(5 + k * 4, 5 + (k % 2) * 13, 1.5, 1.5, 11 if k % 2 else 14)
    c.outline(1)
    return c


# ---- 5. the Christmas-tree Wood: a tree hung with gold and silver fruit --------------------
PAL_WOOD = [(8, 24, 16), (16, 56, 36), (30, 90, 52), (54, 130, 70), (100, 180, 100), (100, 60, 30),
            (60, 34, 16), (255, 212, 62), (180, 120, 20), (230, 236, 250), (150, 160, 190),
            (200, 80, 20), (255, 170, 40), (255, 250, 190), (220, 40, 50)]


def fruit_tree():
    W, H = 72, 112
    c = Pic(W, H)
    c.rect(32, 92, 8, 20, 6)
    c.vline(33, 92, 111, 7)
    for tier in range(5):
        top = 4 + tier * 18
        half = 10 + tier * 6
        bot = top + 26
        c.poly([(36, top), (36 - half, bot), (36 + half, bot)], 3)
        c.poly([(36, top), (36 + 1, top), (36 + half, bot), (36 + half // 2, bot)], 2)
        for x in range(36 - half, 36 + half + 1, 3):     # needles at the hem
            c.set(x, bot, 4)
            c.set(x + 1, bot + 1, 3)
        for k in range(half // 3):
            x = 36 - half + 2 + (hashf(k, tier, 5) % (2 * half - 3))
            y = top + 10 + hashf(k, tier, 6) % 14
            if c.get(x, y) in (2, 3):
                c.set(x, y, 5 if hashf(x, y, 1) % 2 else 4)
    c.poly([(36, 0), (34, 4), (38, 4)], 8)
    c.ellipse(36, 3, 3, 3, 8)
    c.set(36, 2, 14)
    # gold and silver fruit, nuts and candles
    for k in range(18):
        tier = k % 5
        top = 4 + tier * 18
        half = 10 + tier * 6
        y = top + 14 + hashf(k, 3, 2) % 10
        span = max(2, half * (y - top) // 26 - 3)
        x = 36 - span + hashf(k, 4, 2) % (2 * span + 1)
        kind = k % 3
        if kind == 0:
            c.ellipse(x, y, 2.5, 2.5, 8)
            c.set(x - 1, y - 1, 14)
        elif kind == 1:
            c.ellipse(x, y, 2.5, 2.5, 11)
            c.set(x - 1, y - 1, 10)
        else:
            c.rect(x, y - 3, 2, 4, 10)
            c.set(x, y - 5, 13), c.set(x, y - 4, 12), c.set(x + 1, y - 4, 12)
    c.outline(1)
    return c


# ---- 6. Gingerbread Town on the Orange Brook -----------------------------------------
PAL_GINGER = [(40, 20, 10), (100, 50, 20), (150, 84, 36), (196, 124, 60), (230, 170, 100), (255, 255, 250),
              (210, 220, 235), (230, 40, 60), (60, 170, 80), (255, 220, 90), (255, 140, 40),
              (120, 60, 140), (255, 170, 60), (255, 240, 160), (90, 150, 230)]


def ginger_house():
    W, H = 68, 68
    c = Pic(W, H)
    # walls
    c.rect(8, 30, 52, 38, 3)
    c.rect(48, 30, 12, 38, 2)
    # roof with icing snow
    c.poly([(34, 2), (2, 32), (66, 32)], 2)
    c.poly([(34, 2), (34, 32), (66, 32)], 1)
    for y in range(8, 32, 6):        # biscuit tiles
        w = (y - 2)
        for x in range(34 - w, 34 + w, 6):
            c.set(x + (y // 6) % 2 * 3, y, 4)
    c.line(34, 2, 2, 32, 6)
    c.line(34, 2, 66, 32, 6)
    c.line(34, 3, 3, 33, 5)
    c.line(34, 3, 65, 33, 5)
    for x in range(4, 65, 4):         # icing drips
        c.vline(x, 32, 33 + hashf(x, 1, 2) % 3, 5)
    # chimney
    c.rect(48, 8, 7, 14, 2)
    c.rect(47, 6, 9, 3, 5)
    # gumdrops along the eaves
    for k, x in enumerate(range(8, 62, 7)):
        c.ellipse(x, 35, 2.5, 2, (7, 8, 11, 10)[k % 4])
    # door and windows with candlelight
    c.rect(28, 48, 12, 20, 1)
    c.ellipse(34, 48, 6, 5, 1)
    c.rect(30, 49, 8, 19, 4)
    c.set(36, 58, 9)
    for x in (13, 45):
        c.rect(x, 42, 10, 10, 5)
        c.rect(x + 1, 43, 8, 8, 12)
        c.rect(x + 1, 43, 8, 3, 9)
        c.vline(x + 5, 43, 50, 5)
        c.hline(x + 1, x + 8, 47, 5)
    # icing scallops on the walls
    for x in range(8, 60, 4):
        c.set(x, 39, 5)
        c.set(x + 1, 40, 5)
        c.set(x + 2, 39, 5)
    c.outline(1)
    return c


def ginger_man():
    c = Pic(16, 22)
    c.ellipse(8, 4, 4, 4, 3)
    c.rect(4, 8, 8, 8, 3)
    c.rect(0, 9, 16, 3, 3)
    c.rect(4, 15, 3, 7, 3), c.rect(9, 15, 3, 7, 3)
    c.set(6, 3, 0), c.set(10, 3, 0)
    c.hline(6, 10, 6, 5)
    for y in (10, 13):
        c.set(8, y, 7)
    c.hline(1, 3, 10, 5), c.hline(12, 14, 10, 5)
    c.outline(1)
    return c


# ---- 7. Bonbonstown: a sugar tower with an onion dome --------------------------------
PAL_BONBON = [(60, 40, 60), (240, 120, 160), (255, 170, 200), (255, 220, 235), (255, 255, 255),
              (120, 200, 240), (190, 235, 255), (255, 212, 62), (200, 140, 30), (150, 220, 150),
              (90, 170, 110), (255, 240, 150), (230, 60, 80), (160, 110, 200), (110, 70, 160)]


def candy_tower():
    W, H = 36, 120
    c = Pic(W, H)
    c.ellipse(18, 18, 13, 13, 13)
    c.ellipse(16, 16, 10, 10, 14)
    c.poly([(18, 0), (10, 12), (26, 12)], 14)
    c.set(14, 12, 4), c.set(13, 13, 4)
    c.vline(18, 0, 3, 8)
    c.set(18, 0, 7)
    c.rect(9, 28, 18, 4, 7)
    c.rect(7, 32, 22, 88, 3)
    c.rect(22, 32, 7, 88, 2)
    for y in range(36, 120, 12):       # candy stripes
        for x in range(7, 29):
            yy = y + (x - 7) // 3
            c.set(x, yy, 12 if x < 22 else 1)
            c.set(x, yy + 1, 12 if x < 22 else 1)
    for y in (44, 74):
        c.rect(14, y, 8, 12, 0)
        c.ellipse(18, y, 4, 3, 0)
        c.rect(15, y + 1, 6, 11, 6)
        c.ellipse(18, y + 1, 3, 2, 6)
        c.set(16, y + 3, 4)
    c.outline(1)
    return c


def fountain():
    c = Pic(40, 36)
    c.ellipse(20, 30, 19, 5, 3)
    c.ellipse(20, 29, 16, 3, 6)
    c.rect(18, 12, 4, 16, 3)
    c.ellipse(20, 14, 8, 3, 3)
    c.ellipse(20, 13, 6, 2, 11)
    for k in range(5):
        a = math.pi * (0.15 + 0.7 * k / 4)
        for t in range(10):
            x = 20 + round((k - 2) * t * 0.9)
            y = 10 - round(6 * math.sin(t / 9 * math.pi)) - (2 if k == 2 else 0)
            c.set(x, y, 11 if t % 3 else 4)
    c.outline(1)
    return c


# ---- 8. Confectionerbury: the Marzipan Castle -------------------------------------------
PAL_MARZIPAN = [(70, 30, 50), (200, 130, 120), (240, 180, 160), (255, 220, 200), (255, 245, 235),
                (255, 212, 62), (190, 128, 20), (255, 250, 200), (130, 200, 255), (60, 100, 170),
                (240, 70, 130), (255, 150, 190), (140, 190, 120), (90, 140, 80), (255, 255, 255)]


def castle_half():
    """The left half of the Marzipan Castle (drawn mirrored): towers of
    marzipan with golden domes, rose windows and a great door."""
    W, H = 72, 112
    c = Pic(W, H)
    # the great keep (towards the middle)
    c.rect(44, 36, 28, 76, 3)
    c.rect(44, 36, 4, 76, 4)
    c.ellipse(72, 30, 20, 16, 6)       # the central dome, cut by the mirror line
    c.ellipse(70, 27, 17, 13, 5)
    c.ellipse(64, 22, 5, 5, 8)
    c.vline(71, 2, 14, 6)
    c.ellipse(71, 2, 2, 2, 5)
    c.rect(44, 33, 28, 4, 2)
    for x in range(45, 72, 4):
        c.rect(x, 36, 2, 3, 4)
    # the door
    c.rect(60, 82, 12, 30, 0)
    c.ellipse(72, 82, 12, 10, 0)
    c.rect(62, 84, 10, 28, 6)
    c.ellipse(72, 84, 10, 8, 6)
    c.vline(64, 86, 111, 5)
    c.vline(68, 82, 111, 5)
    # a rose window
    c.ellipse(60, 56, 7, 7, 1)
    c.ellipse(60, 56, 6, 6, 8)
    for a in range(0, 360, 45):
        c.set(60 + round(4 * math.cos(math.radians(a))), 56 + round(4 * math.sin(math.radians(a))), 11)
    c.set(60, 56, 10)
    # the curtain wall with crenels
    c.rect(18, 62, 28, 50, 2)
    c.rect(18, 62, 28, 50, 3)
    c.rect(18, 58, 28, 4, 2)
    for x in range(18, 46, 6):
        c.rect(x, 53, 4, 5, 3)
    for x in (24, 34):
        c.rect(x, 72, 5, 9, 9)
        c.ellipse(x + 2, 72, 2, 2, 9)
        c.set(x + 1, 74, 8)
    # the outer tower with a pointed golden roof
    c.rect(4, 34, 18, 78, 3)
    c.rect(4, 34, 4, 78, 4)
    c.rect(18, 34, 4, 78, 2)
    c.poly([(13, 4), (2, 34), (24, 34)], 6)
    c.poly([(13, 4), (13, 34), (24, 34)], 7)
    for y in range(10, 34, 6):
        w = (y - 4) * 11 // 30
        c.hline(13 - w, 13 + w, y, 5)
    c.vline(13, 0, 4, 6)
    c.rect(11, 0, 4, 2, 10)
    for y in (44, 70, 92):
        c.rect(10, y, 6, 10, 0)
        c.ellipse(13, y, 3, 2, 0)
        c.rect(11, y + 1, 4, 9, 8)
        c.set(11, y + 2, 15)
    # sugar-icing bands
    for y in (50, 84):
        c.hline(4, 71, y, 15)
        for x in range(4, 72, 3):
            c.set(x, y + 1, 4)
    for y in range(100, 112, 3):
        for x in range(0, 72, 5):
            if not c.get(x, y):
                c.set(x, y, 13 if (x + y) % 2 else 12)
    c.outline(1)
    return c


def rose_bush():
    c = Pic(28, 18)
    c.ellipse(14, 11, 13, 7, 13)
    c.ellipse(13, 10, 11, 6, 12)
    for k in range(7):
        x = 4 + hashf(k, 1, 8) % 20
        y = 6 + hashf(k, 2, 8) % 8
        c.ellipse(x, y, 2, 2, 10)
        c.set(x, y - 1, 11)
    c.outline(1)
    return c


# ---- the catalogue ---------------------------------------------------------------------
# Each stage: its prop palette and its placements:
#   (prop name, layer 0 far (1/4 speed) or 1 mid (1/2 speed), period px, offset px,
#    screen row of the prop's bottom, mirrored)
PROPS = {
    "clock": clock, "fireplace": fireplace, "doll": doll, "drum": drum, "hussar": hussar,
    "hearth": hearth, "sausages": sausages, "spire": spire, "lamp": lamp,
    "gate": gate_half, "candytree": candy_tree, "fruittree": fruit_tree,
    "gingerhouse": ginger_house, "gingerman": ginger_man, "tower": candy_tower, "fountain": fountain,
    "castle": castle_half, "rosebush": rose_bush,
}



def tint(pal, k, by):
    """A prop palette moved a fraction k towards a colour: the same pictures by another light."""
    return [tuple(int(round(c[i] + (by[i] - c[i]) * k)) for i in range(3)) for c in pal]


STAGE_PROPS = [
    (PAL_PARLOUR, [("clock", 1, 512, 88, 168, 0), ("fireplace", 1, 512, 380, 168, 0)]),
    (PAL_CUPBOARD, [("doll", 0, 384, 40, 128, 0), ("drum", 0, 384, 120, 128, 0), ("hussar", 0, 192, 170, 128, 0),
                    ("hussar", 0, 384, 300, 128, 0)]),
    # Mouseolia: the mice's stolen larder
    (tint(PAL_KITCHEN, 0.28, (40, 90, 50)), [("sausages", 0, 224, 30, 60, 0), ("sausages", 1, 300, 190, 44, 0),
                                             ("hearth", 1, 900, 420, 168, 0)]),
    (PAL_KITCHEN, [("hearth", 1, 448, 120, 168, 0), ("sausages", 0, 320, 40, 52, 0), ("sausages", 1, 448, 300, 46, 0)]),
    # Nuremberg: spires and lamps at dusk
    (tint(PAL_ROOFS, 0.22, (200, 110, 90)), [("spire", 0, 420, 90, 150, 0), ("spire", 0, 420, 250, 164, 0),
                                             ("lamp", 1, 180, 60, 170, 0)]),
    (PAL_ROOFS, [("spire", 0, 640, 200, 150, 0), ("lamp", 1, 300, 80, 170, 0)]),
    (PAL_MEADOW, [("gate", 0, 768, 180, 150, 1), ("candytree", 1, 352, 60, 168, 0), ("candytree", 1, 352, 230, 172, 0)]),
    (PAL_WOOD, [("fruittree", 1, 420, 130, 178, 0)]),
    # the Lake of Almond Milk: a moonlit fountain and rose bushes
    (tint(PAL_BONBON, 0.3, (60, 130, 180)), [("fountain", 1, 420, 70, 172, 0), ("fountain", 0, 360, 220, 150, 0)]),
    (PAL_GINGER, [("gingerhouse", 1, 360, 70, 170, 0), ("gingerman", 1, 360, 200, 170, 0),
                  ("gingerman", 1, 360, 222, 170, 0)]),
    (PAL_BONBON, [("tower", 0, 300, 40, 150, 0), ("fountain", 1, 480, 260, 172, 0)]),
    # Chocolate-town: the houses and towers against the fires
    (tint(PAL_GINGER, 0.42, (50, 14, 14)), [("gingerhouse", 1, 300, 40, 172, 0), ("gingerhouse", 0, 260, 150, 150, 0),
                                            ("hussar", 1, 300, 220, 170, 0)]),
    (PAL_MARZIPAN, [("castle", 0, 640, 140, 150, 1), ("rosebush", 1, 300, 40, 176, 0)]),
]
