#!/usr/bin/env python3
"""Lay out the thirteen stages of The Nuthacker.

  python3 tools/build_levels.py          writes src/gen/levels.inc
  python3 tools/build_levels.py --check  also proves every stage can be crossed

A stage is 13 tiles high (16 px each) and up to 255 tiles wide. It is built
from sections (flat ground, steps, pits, shelves, nut boxes, mousetraps,
lemonade...) chosen by a seeded generator and a few set pieces placed by hand,
so it is the same at every build.

Encoding, column by column: a run byte n (1..255) followed by 7 bytes holding
the 13 tile nibbles of a column (top first, high nibble first) that repeats n
times; a run byte 0 ends the stage. Entities: 3 bytes each (type, x tile,
y tile | param << 4), sorted by x, ended by type 0.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
H = 13

# tile slots (see tools/build_art.py)
E_, TOP, FILL, PLAT, BLOCK, BLOCK2, BRICK, DEC1, HAZ, NUTBOX, WTOP, WATER, DEC2, PLAT2, BRICKTOP, DEC3 = range(16)
SOLID = {TOP, FILL, BLOCK, BLOCK2, BRICK, NUTBOX, BRICKTOP}
ONEWAY = {PLAT, PLAT2}

# entity types (the cartridge's ET_* enum)
ENT = dict(MOUSE=1, GRENADIER=2, HOPPER=3, FLY=4, KING=5, WALNUT=6, GOLDNUT=7, PLUM=8, CANDLE=9,
           RAFT=10, SWAN=11, LIFT=12, EXIT=13, CAVALRY=19, QUEEN=20)

# jump envelope of the slower hero (the Nutcracker), in tiles
MAX_GAP = 4        # horizontal tiles cleared from a running jump
MAX_RISE = 3       # tiles of height gained by a jump


class Stage:
    def __init__(self, width, seed):
        self.w = width
        self.t = [[E_] * width for _ in range(H)]
        self.ents = []
        self.rng = random.Random(seed)
        self.ground = [0] * width   # ground height per column (0 = pit)

    def put(self, x, y, v):
        if 0 <= x < self.w and 0 <= y < H:
            self.t[y][x] = v

    def get(self, x, y):
        return self.t[y][x] if 0 <= x < self.w and 0 <= y < H else E_

    def column_ground(self, x, h, top=TOP, fill=FILL):
        self.ground[x] = h
        for y in range(H):
            self.t[y][x] = E_
        for k in range(h):
            y = H - 1 - k
            self.t[y][x] = top if k == h - 1 else fill

    def ent(self, kind, x, y, param=0):
        self.ents.append((ENT[kind], x, y, param))

    def surface(self, x):
        """Row a hero walks on: the highest ground, stair or one-way tile
        that has free space above it, or H for a pit."""
        for y in range(1, H):
            if self.t[y][x] in (TOP, FILL, PLAT, PLAT2, HAZ) or (
                    self.t[y][x] in SOLID and self.t[y][x] != NUTBOX and self.t[y + 1][x] in SOLID
                    if y + 1 < H else False):
                return y
        return H

    def encode(self):
        cols = []
        for x in range(self.w):
            nib = [self.t[y][x] for y in range(H)] + [0]
            cols.append(bytes((nib[i] << 4) | nib[i + 1] for i in range(0, 14, 2)))
        out = bytearray()
        i = 0
        while i < len(cols):
            j = i
            while j < len(cols) and cols[j] == cols[i] and j - i < 255:
                j += 1
            out.append(j - i)
            out += cols[i]
            i = j
        out.append(0)
        ents = bytearray()
        for kind, x, y, p in sorted(self.ents, key=lambda e: (e[1], e[2])):
            ents += bytes((kind, x, (y & 15) | ((p & 15) << 4)))
        ents.append(0)
        return bytes(out), bytes(ents)


# ---- the generator ---------------------------------------------------------------
def build(width, seed, style):
    s = Stage(width, seed)
    r = s.rng
    h = 3
    x = 0
    # the start: a safe flat run
    for _ in range(12):
        s.column_ground(x, h)
        x += 1
    checkpoint_done = False
    enemy_kinds = style["enemies"]
    end = width - style.get("end", 18)
    while x < end:
        if not checkpoint_done and x > width // 2:
            for _ in range(6):
                s.column_ground(x, h)
                x += 1
            s.ent("CANDLE", x - 3, H - 1 - h)
            checkpoint_done = True
            continue
        kind = r.choices(list(style["sections"]), weights=list(style["sections"].values()))[0]
        if kind == "flat":
            n = r.randint(5, 10)
            for k in range(n):
                s.column_ground(x + k, h)
            if r.random() < 0.7:
                s.ent(r.choice(enemy_kinds), x + n // 2, H - 2 - h)
            if r.random() < 0.5:   # walnuts in an arc
                for k in range(3):
                    s.ent("WALNUT", x + 1 + k, H - 3 - h - (1 if k == 1 else 0))
            if r.random() < 0.35 and n >= 6:
                s.put(x + 2, H - 1 - h, style["decor"][r.randrange(len(style["decor"]))])
            x += n
        elif kind == "step":
            nh = max(2, min(6, h + r.choice((-2, -1, 1, 1, 2))))
            h = nh
            n = r.randint(4, 7)
            for k in range(n):
                s.column_ground(x + k, h)
            x += n
        elif kind == "pit":
            gap = r.randint(2, 3)
            for k in range(gap):
                s.column_ground(x + k, 0)
            if style.get("water"):
                for k in range(gap):
                    s.put(x + k, H - 2, WTOP)
                    s.put(x + k, H - 1, WATER)
            for k in range(3):
                s.ent("WALNUT", x + k * gap // 2, H - 5 - h)
            x += gap
            for k in range(4):
                s.column_ground(x + k, h)
            x += 4
        elif kind == "shelves":     # a wide pit crossed on one-way shelves
            gap = r.randint(7, 10)
            for k in range(gap):
                s.column_ground(x + k, 0)
                if style.get("water"):
                    s.put(x + k, H - 2, WTOP)
                    s.put(x + k, H - 1, WATER)
            py = H - 1 - h - 1
            k = 1
            while k < gap - 1:
                for j in range(3):
                    if k + j < gap:
                        s.put(x + k + j, py, r.choice(style["plat"]))
                s.ent("WALNUT", x + k + 1, py - 1)
                k += r.randint(4, 5)
                py += r.choice((-1, 0, 1)) if py < H - 3 else -1
            x += gap
            for k in range(4):
                s.column_ground(x + k, h)
            x += 4
        elif kind == "raft" and style.get("raft"):
            gap = r.randint(9, 12)
            for k in range(gap):
                s.column_ground(x + k, 0)
                s.put(x + k, H - 2, WTOP)
                s.put(x + k, H - 1, WATER)
            s.ent(style["raft"], x + 1, H - 2 - h, param=gap - 3)
            x += gap
            for k in range(4):
                s.column_ground(x + k, h)
            x += 4
        elif kind == "blocks":
            n = r.randint(7, 10)
            for k in range(n):
                s.column_ground(x + k, h)
            by = H - 1 - h - 3
            bx = x + 2
            for k in range(r.randint(3, 4)):
                s.put(bx + k, by, NUTBOX if (k % 2 == 1 or r.random() < 0.3) else style["block"])
            if r.random() < 0.3:
                s.ent("GOLDNUT", bx + 1, by - 1)
            else:
                s.ent("WALNUT", bx + 1, by - 1)
                s.ent("WALNUT", bx + 2, by - 1)
            if r.random() < 0.6:
                s.ent(r.choice(enemy_kinds), x + n - 2, H - 2 - h)
            x += n
        elif kind == "stairs":
            up = r.randint(2, 3)
            for k in range(up):
                for j in range(2):
                    s.column_ground(x, h)
                    for q in range(k + 1):
                        s.put(x, H - 1 - h - q, style["block"] if q < k else style["blocktop"])
                    x += 1
            if r.random() < 0.5:
                s.ent("PLUM", x - 1, H - 2 - h - up - 1)
            for k in range(3):
                s.column_ground(x + k, h)
            x += 3
        elif kind == "hazard":
            n = r.randint(6, 9)
            for k in range(n):
                s.column_ground(x + k, h)
            for k in range(2, 2 + r.randint(1, 2)):
                s.put(x + k, H - 1 - h, HAZ)
            if r.random() < 0.5:
                for k in range(n - 3, n - 1):
                    s.put(x + k, H - 1 - h, HAZ)
            x += n
        elif kind == "fly":
            n = r.randint(7, 10)
            for k in range(n):
                s.column_ground(x + k, h)
            s.ent("FLY", x + n // 2, H - 5 - h)
            x += n
        elif kind == "chimney":     # rooftops: a chimney stack to jump over
            n = r.randint(6, 8)
            for k in range(n):
                s.column_ground(x + k, h)
            ch = r.randint(1, 2)
            for k in (2, 3):
                for q in range(ch):
                    s.put(x + k, H - 1 - h - q, BRICK if q < ch - 1 else BRICKTOP)
            s.ent("WALNUT", x + 2, H - 2 - h - ch)
            s.ent("WALNUT", x + 3, H - 2 - h - ch)
            x += n
        elif kind == "lift" and style.get("lift"):
            gap = 6
            for k in range(gap):
                s.column_ground(x + k, 0)
                if style.get("water"):
                    s.put(x + k, H - 2, WTOP)
                    s.put(x + k, H - 1, WATER)
            s.ent("LIFT", x + 2, H - h, param=4)
            x += gap
            nh = min(6, h + 2)
            h = nh
            for k in range(4):
                s.column_ground(x + k, h)
            x += 4
    # the end
    if style.get("arena"):
        h = 3
        start = x
        while x < width:
            s.column_ground(x, h)
            x += 1
        for y in range(H - 1 - h):
            s.put(width - 1, y, BRICK)
        s.ent(style["arena"], width - 8, H - 4 - h)
        s.ent("PLUM", start + 3, H - 3 - h)
        if style["arena"] == "KING":
            # a candle before the last battle, and two ledges above its shock waves
            s.ent("CANDLE", start + 1, H - 1 - h)
            for x0 in (width - 17, width - 7):
                for k in range(3):
                    s.put(x0 + k, H - 1 - h - 2, PLAT if k % 2 == 0 else PLAT2)
    else:
        while x < width:
            s.column_ground(x, h)
            x += 1
        s.ent("EXIT", width - 6, H - 2 - h)
    if style.get("patrols"):
        populate(s, style, end)
    # the first screen is friendly
    s.ents = [e for e in s.ents if e[1] > 14 or e[0] in
              (ENT["WALNUT"], ENT["CANDLE"], ENT["RAFT"], ENT["SWAN"], ENT["LIFT"])]
    return s


def populate(s, style, end):
    """Patrols and walnuts on the level ground the sections left empty."""
    r = random.Random(style["seed"] + 1)
    foe = True
    x = 18
    while x < end - 4:
        h = s.ground[x]
        clear = h and all(s.ground[x + k] == h and s.get(x + k, H - 1 - h) == E_ for k in range(-2, 4))
        near = any(abs(e[1] - x) < 6 for e in s.ents)
        if clear and not near:
            if foe:
                s.ent(r.choice(style["enemies"]), x, H - 2 - h)
            else:
                for k in range(4):
                    s.ent("WALNUT", x - 1 + k, H - 2 - h - (1 if k in (1, 2) else 0))
            foe = not foe or r.random() < 0.35
            x += r.randint(5, 8)
        else:
            x += 1


STYLES = [
    dict(name="christmas eve", seed=1816, width=150,
         sections={"flat": 4, "step": 3, "pit": 2, "shelves": 2, "blocks": 3, "stairs": 2, "hazard": 2},
         enemies=["MOUSE", "MOUSE", "MOUSE"], decor=[DEC1, DEC2, DEC3], plat=[PLAT, PLAT2],
         block=BLOCK, blocktop=BLOCK2),
    dict(name="glass cupboard", seed=1892, width=160,
         sections={"flat": 3, "step": 3, "pit": 2, "shelves": 3, "blocks": 3, "stairs": 2, "hazard": 2},
         enemies=["MOUSE", "GRENADIER", "MOUSE", "CAVALRY"], decor=[DEC1, DEC2, DEC3], plat=[PLAT2, PLAT],
         block=BLOCK2, blocktop=BLOCK),
    dict(name="mouseolia", seed=1297, patrols=True, width=176,
         sections={"flat": 4, "step": 4, "pit": 2, "shelves": 3, "blocks": 3, "stairs": 1, "hazard": 3},
         enemies=["MOUSE", "MOUSE", "CAVALRY", "HOPPER"], decor=[DEC1, DEC2, DEC3], plat=[PLAT, PLAT2],
         block=BLOCK, blocktop=BLOCK2, water=True),
    dict(name="the hard nut", seed=1776, width=170, end=26,
         sections={"flat": 4, "step": 3, "pit": 2, "shelves": 3, "blocks": 3, "stairs": 2, "hazard": 3},
         enemies=["MOUSE", "HOPPER", "MOUSE", "GRENADIER"], decor=[DEC1, DEC2, DEC3], plat=[PLAT, PLAT2],
         block=BLOCK, blocktop=BLOCK2, water=True, arena="QUEEN"),
    dict(name="nuremberg market", seed=1255, patrols=True, width=180,
         sections={"flat": 4, "step": 3, "pit": 3, "shelves": 3, "blocks": 4, "stairs": 3, "hazard": 1},
         enemies=["MOUSE", "GRENADIER", "HOPPER", "MOUSE"], decor=[DEC1, DEC2, DEC3], plat=[PLAT, PLAT2],
         block=BLOCK, blocktop=BLOCK2),
    dict(name="murr's rooftops", seed=79, width=170,
         sections={"flat": 3, "step": 4, "pit": 3, "shelves": 2, "blocks": 2, "chimney": 3, "hazard": 1},
         enemies=["MOUSE", "HOPPER", "MOUSE"], decor=[DEC1, DEC2, DEC3], plat=[PLAT, PLAT2],
         block=BRICK, blocktop=BRICKTOP),
    dict(name="sugar meadow", seed=61, width=170,
         sections={"flat": 4, "step": 3, "pit": 2, "shelves": 2, "blocks": 3, "stairs": 2, "hazard": 2},
         enemies=["MOUSE", "HOPPER", "GRENADIER"], decor=[DEC1, DEC2, DEC3], plat=[PLAT, PLAT2],
         block=BLOCK, blocktop=BRICKTOP, water=False),
    dict(name="christmas-tree wood", seed=62, width=180,
         sections={"flat": 4, "step": 3, "pit": 3, "shelves": 2, "blocks": 2, "stairs": 2, "hazard": 2, "fly": 1},
         enemies=["MOUSE", "HOPPER", "GRENADIER"], decor=[DEC1, DEC2, DEC3], plat=[PLAT2, PLAT],
         block=BLOCK, blocktop=BRICKTOP, water=True),
    dict(name="lake of almond milk", seed=2340, patrols=True, width=190,
         sections={"flat": 3, "step": 2, "pit": 2, "shelves": 3, "blocks": 2, "stairs": 1, "fly": 2, "raft": 5},
         enemies=["MOUSE", "HOPPER"], decor=[DEC1, DEC2, DEC3], plat=[PLAT2, PLAT],
         block=BLOCK, blocktop=BRICKTOP, water=True, raft="SWAN"),
    dict(name="gingerbread town", seed=1817, width=184,
         sections={"flat": 4, "step": 3, "pit": 3, "shelves": 2, "blocks": 3, "stairs": 2, "hazard": 2,
                   "raft": 2},
         enemies=["MOUSE", "CAVALRY", "GRENADIER", "HOPPER"], decor=[DEC1, DEC2, DEC3], plat=[PLAT, PLAT2],
         block=BLOCK, blocktop=BRICKTOP, water=True, raft="RAFT"),
    dict(name="bonbonstown", seed=63, width=190,
         sections={"flat": 3, "step": 2, "pit": 2, "shelves": 2, "blocks": 2, "stairs": 2, "hazard": 1,
                   "fly": 3, "raft": 3, "lift": 1},
         enemies=["MOUSE", "GRENADIER"], decor=[DEC1, DEC2, DEC3], plat=[PLAT, PLAT2],
         block=BLOCK, blocktop=BLOCK2, water=True, raft="RAFT", lift=True),
    dict(name="chocolate-town", seed=1949, patrols=True, width=200,
         sections={"flat": 5, "step": 3, "pit": 2, "shelves": 2, "blocks": 3, "stairs": 2, "hazard": 3,
                   "fly": 1, "raft": 1, "lift": 1},
         enemies=["CAVALRY", "GRENADIER", "MOUSE", "CAVALRY", "HOPPER"], decor=[DEC1, DEC2, DEC3],
         plat=[PLAT, PLAT2], block=BLOCK, blocktop=BLOCK2, water=True, raft="RAFT", lift=True),
    dict(name="confectionerbury", seed=65, width=180, end=30,
         sections={"flat": 3, "step": 2, "pit": 2, "shelves": 2, "blocks": 2, "stairs": 2, "hazard": 2,
                   "fly": 2, "raft": 3, "lift": 1},
         enemies=["MOUSE", "GRENADIER", "HOPPER", "CAVALRY"], decor=[DEC1, DEC2, DEC3], plat=[PLAT, PLAT2],
         block=BLOCK, blocktop=BRICKTOP, water=True, raft="SWAN", lift=True, arena="KING"),
]


def check(s, name):
    """Walk the stage as a hero would: every pit and step must be within the jump envelope."""
    problems = []
    last_x, last_y = 0, s.surface(0)
    x = 1
    while x < s.w - 1:
        y = s.surface(x)
        if y < H and s.get(x, y) != HAZ:
            gap = x - last_x - 1
            rise = last_y - y
            has_mover = any(e[0] in (ENT["RAFT"], ENT["SWAN"], ENT["LIFT"]) and last_x - 2 <= e[1] <= x
                            for e in s.ents)
            if not has_mover and (gap > MAX_GAP or rise > MAX_RISE):
                problems.append(f"x={x}: gap {gap}, rise {rise}")
            last_x, last_y = x, y
        x += 1
    return problems


def main():
    out = ["/* Generated by tools/build_levels.py: do not edit. */", "#define LEVEL_H 13"]
    maps, ents, moff, eoff, widths = bytearray(), bytearray(), [], [], []
    fail = 0
    for st in STYLES:
        s = build(st["width"], st["seed"], st)
        m, e = s.encode()
        moff.append(len(maps))
        eoff.append(len(ents))
        widths.append(s.w)
        maps += m
        ents += e
        probs = check(s, st["name"])
        if probs:
            fail = 1
            print(f"{st['name']}: " + "; ".join(probs))
        if "--print" in sys.argv:
            print(st["name"])
            for y in range(H):
                print("".join(" =#-BbX'^N~w\"_T,"[s.t[y][x]] for x in range(s.w)))
    def arr(name, data, ctype="uint8_t"):
        return f"static const {ctype} {name}[{len(data)}] = {{" + ", ".join(map(str, data)) + "};"
    out.append(arr("level_map", maps))
    out.append(arr("level_ents", ents))
    out.append(arr("level_map_off", moff, "uint16_t"))
    out.append(arr("level_ent_off", eoff, "uint16_t"))
    out.append(arr("level_width", widths))
    (ROOT / "src/gen/levels.inc").write_text("\n".join(out) + "\n")
    print(f"levels: {len(STYLES)} stages, map {len(maps)} bytes, entities {len(ents)} bytes")
    return fail


if __name__ == "__main__":
    raise SystemExit(main())
