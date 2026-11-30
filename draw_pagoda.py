"""Draw the pagoda blueprint sheet. Run: python draw_pagoda.py  ->  pagoda-blueprint.png

All numbers are metres. Plan origin = central column. x: east is +. y: SOUTH is + (north is up on the sheet).
Edit the tables below, then run again. The checks at the bottom stop the run if rooms overlap or leave the walls.
"""
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, S = 3840, 2160, 52  # sheet pixels, pixels per metre (same on both axes, all 6 drawings)
BG, INK, SOFT, GRID = (17, 50, 98), (240, 246, 255), (165, 198, 236), (30, 68, 121)

WIDTH = [14, 13, 12, 11, 10]  # outer width of floors 1..5
CEIL = [2.8, 3.0, 3.2, 2.4, 2.7]
SLAB, WALL, PART = 0.3, 0.2, 0.1
LEVEL = [round(sum(c + SLAB for c in CEIL[:i]), 2) for i in range(5)]
EAVE = [1.4, 1.2, 0.6, 0.9, 1.5]  # roof overhang; floor 3 short so the living room stays bright
SILL = [(0.9, 1.2), (0.8, 1.5), (0.45, 2.3), (0.9, 0.9), (0.0, 2.2)]  # floor 5 openings are sliding doors to the deck; window sill, window height
DECK = 1.0
CORE = (-1.5, -1.5, 1.5, 1.5)
TITLES = ["ENTRY + BATH", "KITCHEN + DINING", "LIVING + LIBRARY", "BEDROOMS", "TEA ROOM + STUDY"]
MOODS = ["calm arrival", "inviting", "bright + welcoming", "cozy + relaxing", "quiet reflection"]

# name, (x0, y0, x1, y1), walled
ROOMS = [
    [("UTILITY", (-6.8, -6.8, -2.4, -2.1), True), ("ENTRY HALL", (-6.8, -2.0, -2.4, 2.4), True),
     ("FAMILY BATH", (2.4, -3.0, 6.8, 2.4), True), ("INDOOR GARDEN", (-6.8, 3.0, 6.8, 6.8), True), ("CUPBOARD", (-6.8, 2.45, -2.4, 2.95), False),
     ("WC", (4.8, -6.8, 6.8, -5.0), True),
     ("OPEN HALL", (-2.3, -6.8, 4.7, -3.1), False)],
    [("WC", (-6.3, -6.3, -4.3, -4.5), True), ("KITCHEN", (-6.3, -3.5, -2.4, 3.5), False),
     ("DINING", (1.6, -4.0, 6.3, 4.0), False)],
    [("LIBRARY", (-5.8, -5.8, -2.4, 5.8), False), ("LIVING ROOM", (1.6, -5.8, 5.8, 5.8), False)],
    [("CHILD 1", (0.8, -5.3, 5.3, -2.4), True), ("PARENTS", (2.5, -2.3, 5.3, 2.3), True),
     ("CHILD 2", (0.8, 2.4, 5.3, 5.3), True), ("CORRIDOR", (1.5, -2.4, 2.4, 2.4), False),
     ("BATHROOM", (-5.3, -5.3, -2.3, -1.8), True), ("STORAGE", (-5.3, -1.7, -2.9, 1.2), True),
     ("LAUNDRY", (-5.3, 2.4, -2.9, 5.3), True), ("FAMILY STUDY", (-2.8, 2.4, 0.7, 5.3), False),
     ("LANDING", (-2.2, -5.3, 0.7, -2.4), False)],
    [("STUDY", (-4.8, -4.8, -1.6, 4.8), True), ("TEA ROOM", (1.6, -4.8, 4.8, 4.8), True),
     ("MIZUYA", (-1.5, -4.8, 1.5, -1.6), False), ("ARRIVAL", (-1.5, 1.6, 1.5, 4.8), False)],
]
BEDROOMS = ("CHILD 1", "PARENTS", "CHILD 2")

# wall side, centre along that wall, width
WINDOWS = [
    [("E", -0.3, 3.0), ("S", 0.0, 11.0), ("W", -4.4, 1.2), ("N", 2.0, 2.0)],
    [("E", 0, 6.0), ("N", 3, 2.0), ("N", -2.5, 1.5), ("S", 3, 2.0), ("S", -3, 1.5), ("W", 0, 3.0)],
    [("E", 0, 9.0), ("N", 0, 7.0), ("S", 0, 7.0), ("W", 0, 7.0)],
    [("E", -3.85, 1.2), ("E", -1.2, 1.6), ("E", 1.0, 0.8), ("E", 3.85, 1.2), ("N", -3.8, 0.8), ("N", 3.4, 0.8),
     ("S", 3.4, 0.8), ("S", -1.0, 1.2), ("W", 0, 0.8)],
    [("E", 0, 6.0), ("W", 0, 6.0), ("N", -3.0, 2.0), ("S", -3.0, 2.0), ("S", 3.0, 2.0)],
]
# door on a room wall: floor index, orientation of the wall ('h' or 'v'), fixed coordinate, start, width
DOORS = [
    (0, "h", -2.1, -3.6, 0.9), (0, "v", -2.4, -0.5, 0.8), (0, "v", 2.4, 0.9, 0.9), (0, "h", 3.0, -0.6, 1.4), (0, "v", 4.8, -6.4, 0.8),
    (1, "v", -4.3, -5.8, 0.8),
    (3, "h", -2.4, 1.4, 0.9, -1), (3, "v", 2.5, -1.9, 0.9), (3, "h", 2.4, 1.4, 0.9),
    (3, "v", -2.3, -3.2, 0.8), (3, "v", -2.9, -0.4, 0.8), (3, "h", 2.4, -4.5, 0.8),
    (4, "v", -1.6, 2.3, 1.2), (4, "v", 1.6, 2.3, 1.2), (4, "v", 1.6, -3.2, 0.9),
]

# ---------------------------------------------------------------- checks
def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 1e-9 and min(a[3], b[3]) - max(a[1], b[1]) > 1e-9


for i, rooms in enumerate(ROOMS):
    half = WIDTH[i] / 2 - WALL
    boxes = [("STAIR", CORE)] + [(n, r) for n, r, _ in rooms]
    for k, (n, r) in enumerate(boxes):
        assert r[0] < r[2] and r[1] < r[3] and all(-half - 1e-9 <= v <= half + 1e-9 for v in r), (i + 1, n, "outside")
        for m, q in boxes[k + 1:]:
            assert not overlap(r, q), (i + 1, n, m, "overlap")
    for n, r, _ in rooms:
        if n in BEDROOMS:
            dx, dy = r[2] - r[0], r[3] - r[1]
            assert dx * dy >= 11.5 and min(dx, dy) >= (2.75 if n == "PARENTS" else 2.55) - 1e-9, (n, dx, dy)
            assert abs(r[2] - half) < 1e-9, (n, "no east wall")

# ---------------------------------------------------------------- drawing helpers
im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)
for x in range(0, W, S):
    d.line([(x, 0), (x, H)], fill=GRID)
for y in range(0, H, S):
    d.line([(0, y), (W, y)], fill=GRID)


def font(size, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/%s.ttf" % ("arialbd" if bold else "arial"), size)


def text(x, y, s, size=30, bold=False, fill=INK, anchor="mm", maxw=None):
    while maxw and size > 20 and d.textlength(s, font=font(size, bold)) > maxw:
        size -= 1
    f = font(size, bold)
    d.rectangle(d.textbbox((x, y), s, font=f, anchor=anchor), fill=BG)
    d.text((x, y), s, font=f, fill=fill, anchor=anchor)


def dashed(p, q, fill=SOFT, width=2, dash=14):
    n = max(1, int(math.dist(p, q) // dash))
    for k in range(0, n, 2):
        a, b = k / n, min(1, (k + 1) / n)
        d.line([(p[0] + (q[0] - p[0]) * a, p[1] + (q[1] - p[1]) * a),
                (p[0] + (q[0] - p[0]) * b, p[1] + (q[1] - p[1]) * b)], fill=fill, width=width)


FURNITURE = []  # floor, "rect" or "circle", plan numbers, (bottom, top) above the floor: each shape that has z=


class Plan:
    def __init__(self, i, cx, cy):
        self.i, self.cx, self.cy = i, cx, cy

    def p(self, x, y):
        return (round(self.cx + x * S), round(self.cy + y * S))

    def rect(self, r, outline=SOFT, width=2, fill=None, z=None, kind=None):
        if z:
            FURNITURE.append((self.i, "rect", r, z, kind))
        d.rectangle([self.p(r[0], r[1]), self.p(r[2], r[3])], outline=outline, width=width, fill=fill)

    def line(self, a, b, fill=SOFT, width=2):
        d.line([self.p(*a), self.p(*b)], fill=fill, width=width)

    def circle(self, x, y, r, outline=SOFT, width=2, z=None, kind=None):
        if z:
            FURNITURE.append((self.i, "circle", (x, y, r), z, kind))
        d.ellipse([self.p(x - r, y - r), self.p(x + r, y + r)], outline=outline, width=width)

    def label(self, x, y, s, size=28, bold=True, maxw=None):
        text(*self.p(x, y), s, size, bold, maxw=maxw * S if maxw else None)


def stair(pl):
    pl.rect(CORE, INK, 3)
    pl.rect((-0.6, -0.6, 0.6, 0.6), SOFT, 2)
    for k in range(5):  # 4 treads of 0.3 m between the 0.9 m corner landings, on all 4 sides
        t = -0.6 + 0.3 * k
        for a, b in (((t, -1.5), (t, -0.6)), ((t, 0.6), (t, 1.5)), ((-1.5, t), (-0.6, t)), ((0.6, t), (1.5, t))):
            pl.line(a, b)
    pl.circle(0, 0, 0.22, INK, 5)
    if pl.i < 4:
        pl.label(0, -0.38, "UP", 22)


def plan(i, cx, cy):
    pl = Plan(i, cx, cy)
    o = WIDTH[i] / 2
    half = o - WALL
    if i == 4:  # deck on all 4 sides
        e = o + DECK
        pl.rect((-e, -e, e, e), INK, 3)
        k = -e + 0.35
        while k < e:
            pl.line((k, -e), (k, -o), GRID if abs(k) > o else SOFT, 1)
            pl.line((k, o), (k, e), SOFT, 1)
            k += 0.35
        pl.label(0, o + DECK / 2, "DECK 1.0 m, ALL 4 SIDES", 24)
    pl.rect((-o, -o, o, o), INK, round(WALL * S), BG)

    for name, r, walled in ROOMS[i]:
        if walled:
            g = PART / 2
            pl.rect((r[0] - g, r[1] - g, r[2] + g, r[3] + g), INK, round(PART * S))
    furniture(pl)
    stair(pl)

    for floor, kind, c, a, w, *swing in DOORS:
        turn = swing[0] if swing else 1
        if floor != i:
            continue
        if kind == "h":
            d.rectangle([pl.p(a, c - 0.12), pl.p(a + w, c + 0.12)], fill=BG)
            pl.line((a, c), (a, c + turn * w * 0.7), INK, 2)
            dashed(pl.p(a, c + turn * w * 0.7), pl.p(a + w, c))
        else:
            d.rectangle([pl.p(c - 0.12, a), pl.p(c + 0.12, a + w)], fill=BG)
            pl.line((c, a), (c + w * 0.7, a), INK, 2)
            dashed(pl.p(c + w * 0.7, a), pl.p(c, a + w))

    for side, c, w in WINDOWS[i]:
        a, b = c - w / 2, c + w / 2
        sgn = -1 if side in "NW" else 1
        f0, f1 = sorted((sgn * o, sgn * half))
        if side in "NS":
            d.rectangle([pl.p(a, f0), pl.p(b, f1)], fill=BG, outline=INK, width=2)
            pl.line((a, (f0 + f1) / 2), (b, (f0 + f1) / 2), INK, 2)
        else:
            d.rectangle([pl.p(f0, a), pl.p(f1, b)], fill=BG, outline=INK, width=2)
            pl.line(((f0 + f1) / 2, a), ((f0 + f1) / 2, b), INK, 2)
    if i == 0:  # front door, west
        d.rectangle([pl.p(-o - 0.05, -0.6), pl.p(-half + 0.05, 0.6)], fill=BG)
        pl.line((-half, -0.6), (-half + 0.9, -0.6), INK, 3)
        dashed(pl.p(-half + 0.9, -0.6), pl.p(-half, 0.6))
        pl.label(-5.0, -1.45, "< front door", 22, False)

    for name, r, walled in ROOMS[i]:
        mx, my = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        w = r[2] - r[0]
        if name in ("CORRIDOR", "CUPBOARD"):
            continue
        dx, dy = LABEL_AT.get((i, name), (mx, my))
        pl.label(dx, dy, name, 28, maxw=max(w - 0.2, 1.6))
        if walled and name != "WC":
            pl.label(dx, dy + 0.6, "%.1f x %.1f" % (w, r[3] - r[1]), 24, False)

    top = cy - (o + (DECK if i == 4 else 0)) * S
    text(cx, top - 96, "FLOOR %d: %s" % (i + 1, TITLES[i]), 36, True)
    text(cx, top - 58, "%s  |  ceiling %.1f m" % (MOODS[i], CEIL[i]), 26, fill=SOFT)
    # overall dimensions of the outer walls: top and left
    y = top - 24
    x0, x1 = cx - o * S, cx + o * S
    d.line([(x0, y), (x1, y)], fill=INK, width=2)
    for x in (x0, x1):
        d.line([(x, y - 12), (x, y + 12)], fill=INK, width=2)
    text(cx, y, "  %.1f m  " % WIDTH[i], 28, True)
    x = cx - (o + (DECK if i == 4 else 0)) * S - 34
    y0, y1 = cy - o * S, cy + o * S
    d.line([(x, y0), (x, y1)], fill=INK, width=2)
    for y in (y0, y1):
        d.line([(x - 12, y), (x + 12, y)], fill=INK, width=2)
    lab = Image.new("RGB", (150, 36), BG)
    ImageDraw.Draw(lab).text((75, 18), "%.1f m" % WIDTH[i], font=font(28, True), fill=INK, anchor="mm")
    im.paste(lab.rotate(90, expand=True), (int(x - 18), int(cy - 75)))
    return (round(x0), round(x1), round(y0), round(y1))


LABEL_AT = {
    (0, "INDOOR GARDEN"): (3.6, 3.9), (0, "WC"): (5.8, -5.4), (0, "OPEN HALL"): (2.2, -5.2), (0, "FAMILY BATH"): (4.6, -1.9),
    (0, "UTILITY"): (-4.4, -4.6), (0, "ENTRY HALL"): (-4.5, 0.2),
    (1, "WC"): (-5.3, -4.9), (1, "KITCHEN"): (-3.9, 0.0), (1, "DINING"): (3.7, -3.4),
    (2, "LIBRARY"): (-4.1, -4.9), (2, "LIVING ROOM"): (3.2, -4.3),
    (3, "CHILD 1"): (3.4, -3.6), (3, "CHILD 2"): (3.4, 3.3), (3, "PARENTS"): (3.9, -0.9),
    (3, "BATHROOM"): (-3.8, -3.2), (3, "STORAGE"): (-4.1, -0.3), (3, "LAUNDRY"): (-4.1, 3.2),
    (3, "FAMILY STUDY"): (-1.05, 3.1), (3, "LANDING"): (-0.75, -3.8),
    (4, "STUDY"): (-2.8, -0.3), (4, "ARRIVAL"): (0, 3.6), (4, "MIZUYA"): (0.0, -3.2), (4, "TEA ROOM"): (3.2, -0.3),
}


def furniture(pl):
    i = pl.i
    if i == 0:
        pl.rect((4.9, -0.6, 6.6, 1.8), z=(0, 0.55), kind="tub")  # bath tub
        pl.rect((5.05, -0.45, 6.45, 1.65))
        for y in (-0.6, 0.0, 0.6):
            pl.circle(3.3, y, 0.22, z=(0, 0.35), kind="stool")  # wash stools
        pl.label(4.15, 0.0, "stools", 20, False)
        pl.circle(6.2, -6.0, 0.25, z=(0, 0.42), kind="toilet")  # toilet
        pl.rect((6.5, -6.45, 6.7, -5.55), z=(0, 0.8), kind="tank")
        pl.rect((-6.7, -6.7, -6.0, -3.6), z=(0, 0.9), kind="counter")  # utility counter
        pl.rect((-6.65, 0.9, -6.1, 2.3), z=(0, 0.45), kind="bench")  # bench, west wall
        for x in (-5.9, -4.8, -3.7):  # shoe cupboard doors
            pl.rect((x, 2.45, x + 1.1, 2.95), SOFT, 2, z=(0, 2.1), kind="cupboard")
        pl.label(-4.2, 2.7, "shoe cupboard", 20, False)
        for x, y, r in ((-5.4, 5.2, 0.7), (-3.0, 6.1, 0.35)):
            pl.circle(x, y, r, z=(0, 0.3), kind="moss")
            for t in range(0, 360, 45):
                pl.line((x, y), (x + r * math.cos(math.radians(t)), y + r * math.sin(math.radians(t))), SOFT, 1)
        for x, y in ((-4.2, 4.2), (-3.3, 4.6), (-2.4, 4.3), (-1.5, 4.0)):
            pl.circle(x, y, 0.25, z=(0, 0.06), kind="stepstone")
        pl.label(-3.9, 5.2, "moss", 22, False)
        pl.line((-2.6, -1.9), (-2.6, 2.2), INK, 3)
        pl.label(-4.6, 1.3, "stone floor, step up", 22, False)
        pl.rect((0.0, 4.2, 1.6, 6.4), z=(0, 0.04), kind="pond")  # pond
        pl.label(0.8, 5.3, "pond", 22, False)
        for x, y, r in ((5.6, 5.4, 1.0), (-0.5, 6.3, 0.35), (6.3, 3.5, 0.35)):
            pl.circle(x, y, r, z=(0, 1.2 if r == 1.0 else 0.4), kind="garden_plant")
            for t in range(0, 360, 45):
                pl.line((x, y), (x + r * math.cos(math.radians(t)), y + r * math.sin(math.radians(t))), SOFT, 1)
        pl.label(5.6, 6.0, "maple", 22, False)
        for x, y in ((2.2, 5.5), (2.9, 5.2), (3.6, 5.5), (4.2, 5.2)):
            pl.circle(x, y, 0.25, z=(0, 0.06), kind="stepstone")
        pl.label(3.2, 6.2, "stepping stones", 20, False)
    elif i == 1:
        pl.rect((-6.2, -3.4, -5.5, 3.4), z=(0, 0.9), kind="counter")  # counter
        pl.rect((-6.05, -1.9, -5.65, -1.2), z=(0.9, 0.92), kind="sink")  # sink
        for x in (-6.0, -5.7):
            for y in (1.2, 1.7):
                pl.circle(x, y, 0.12, z=(0.9, 0.92), kind="hob")
        pl.rect((-3.2, -2.9, -2.6, -1.1), z=(0, 0.9), kind="island")  # island
        pl.rect((3.7, -2.6, 4.8, 2.6), INK, 3, z=(0.68, 0.75), kind="table")  # long table
        for y in (-2.1, -1.05, 0.0, 1.05, 2.1):
            pl.circle(3.35, y, 0.25, z=(0, 0.45), kind="seat")
            pl.circle(5.15, y, 0.25, z=(0, 0.45), kind="seat")
        pl.rect((1.75, -0.65, 2.75, 0.65), INK, 3, z=(0, 0.35), kind="hearth")  # hearth
        pl.rect((2.0, -0.4, 2.5, 0.4), z=(0.35, 0.37), kind="hearth_top")
        pl.label(2.25, 1.05, "HEARTH", 22)
        pl.label(4.25, 3.4, "long table", 22, False)
        pl.circle(-5.7, -5.8, 0.25, z=(0, 0.42), kind="toilet")  # toilet
        pl.rect((-6.2, -6.25, -5.2, -6.05), z=(0, 0.8), kind="tank")
    elif i == 2:
        for x in (-5.0, -3.4):  # double-sided bookshelves
            for y0, y1 in ((-3.9, -1.0), (1.0, 3.9)):
                pl.rect((x, y0, x + 0.5, y1), INK, 2, z=(0, 2.0), kind="bookshelf")
                pl.line((x + 0.25, y0), (x + 0.25, y1))
        pl.rect((-4.7, 4.5, -3.0, 5.4), z=(0, 0.75), kind="desk")  # reading desk
        pl.label(-4.1, 0.0, "double-sided", 22, False)
        pl.label(-4.1, 0.45, "bookshelves", 22, False)
        pl.label(-3.85, 4.95, "desk", 22, False)
        pl.rect((5.2, -4.5, 5.75, 4.5), INK, 2, z=(0, 0.45), kind="window_seat")  # window seat
        for y0 in (-2.0, 1.2):
            pl.rect((2.4, y0, 4.6, y0 + 0.8), z=(0, 0.45), kind="sofa")
        pl.rect((2.9, -0.5, 4.1, 0.5), z=(0, 0.35), kind="low_table")
        pl.label(3.7, 3.2, "window seat >", 22, False)
        pl.label(3.0, -2.5, "seats face each other", 22, False)
    elif i == 3:
        for y0 in (-5.2, 4.2):  # child alcove beds
            pl.rect((1.0, y0, 3.1, y0 + 1.0), INK, 3, z=(0, 0.45), kind="bed_base")
            pl.rect((1.1, y0 + 0.15, 1.6, y0 + 0.85), z=(0.45, 0.55), kind="pillow")
        for y0 in (-4.3, 3.3):
            pl.rect((4.65, y0, 5.2, y0 + 1.0), z=(0, 0.75), kind="desk")  # desk at the window
        pl.rect((3.3, -0.2, 5.2, 2.2), INK, 3, z=(0, 0.25), kind="bed_base")  # parents' alcove
        pl.rect((3.45, 0.0, 5.05, 2.0), z=(0.25, 0.45), kind="mattress")
        pl.rect((3.55, 1.5, 4.15, 1.9), z=(0.45, 0.55), kind="pillow")
        pl.rect((4.35, 1.5, 4.95, 1.9), z=(0.45, 0.55), kind="pillow")
        pl.label(4.25, 0.6, "alcove", 22, False)
        pl.label(2.05, -4.7, "alcove", 20, False)
        pl.label(2.05, 4.7, "alcove", 20, False)
        pl.rect((-5.2, -5.2, -4.3, -3.6), z=(0, 0.55), kind="tub")  # tub
        pl.circle(-2.9, -4.8, 0.25, z=(0, 0.42), kind="toilet")  # wc
        pl.circle(-3.7, -4.9, 0.2, z=(0, 0.85), kind="basin")  # basin
        for x in (-5.2, -4.45):  # washer, dryer
            pl.rect((x, 4.5, x + 0.65, 5.15), z=(0, 0.85), kind="washer")
            pl.circle(x + 0.325, 4.825, 0.2)
        pl.rect((-2.2, 4.3, -0.2, 5.0), z=(0, 0.75), kind="desk")  # study table
    else:
        for c in range(3):  # tatami, 0.9 x 1.8 m
            for r in range(4):
                x, y = 1.85 + 0.9 * c, -3.6 + 1.8 * r
                pl.rect((x, y, x + 0.9, y + 1.8), SOFT, 2, z=(0, 0.03), kind="tatami")
        pl.rect((2.2, -4.75, 4.2, -4.0), INK, 3, z=(0, 0.18), kind="tokonoma")  # tokonoma
        pl.label(3.2, -4.37, "tokonoma", 22, False)
        pl.rect((-1.35, -4.65, 0.2, -4.1), z=(0, 0.85), kind="counter")  # mizuya sink counter
        pl.circle(-0.95, -4.38, 0.18)
        pl.rect((0.45, -4.65, 1.35, -4.25), z=(0, 1.2), kind="shelves")  # utensil shelves
        pl.label(-0.1, -2.6, "tea preparation", 20, False)
        pl.rect((2.95, 1.5, 3.45, 2.0), INK, 3, z=(0.03, 0.06), kind="tea_hearth")  # tea hearth
        pl.label(3.7, 2.4, "tea hearth", 20, False)
        pl.label(0, -5.5, "all openings: sliding doors to deck", 22, False)
        pl.rect((-4.7, -1.6, -4.0, 1.0), z=(0, 0.75), kind="desk")  # desk on the west wall
        pl.circle(-3.6, -0.9, 0.28, z=(0, 0.45), kind="seat")
        pl.rect((-4.7, -4.7, -2.4, -4.2), z=(0, 1.4), kind="shelves")  # shelves


# ---------------------------------------------------------------- 5 plans
CELL = 913
centres = [(CELL * 0.5, 560), (CELL * 1.5, 560), (CELL * 2.5, 560), (CELL * 0.5, 1640), (CELL * 1.5, 1640)]
outer = [plan(i, round(cx), cy) for i, (cx, cy) in enumerate(centres)]

# ---------------------------------------------------------------- south elevation (east is right)
EX, GY = 3310, 1520


def e(x, z):
    return (round(EX + x * S), round(GY - z * S))


def poly(pts, width=3):
    d.polygon([e(*p) for p in pts], fill=BG)
    d.line([e(*p) for p in pts + pts[:1]], fill=INK, width=width)


text(EX, 250, "SOUTH ELEVATION", 40, True)
text(EX, 296, "same scale as the plans  |  cedar shingle roofs", 26, fill=SOFT)
for i in range(5):
    o, z, h = WIDTH[i] / 2, LEVEL[i], CEIL[i]
    poly([(-o, z), (o, z), (o, z + h + SLAB), (-o, z + h + SLAB)])
    for side, c, w in WINDOWS[i]:
        if side != "S":
            continue
        sill, wh = SILL[i]
        d.rectangle([e(c - w / 2, z + sill + wh), e(c + w / 2, z + sill)], outline=INK, width=3)
        n = max(2, round(w / 0.8))
        for k in range(1, n):  # timber screens
            x = c - w / 2 + w * k / n
            d.line([e(x, z + sill), e(x, z + sill + wh)], fill=SOFT, width=2)
for i in range(4):
    o, up, z, h = WIDTH[i] / 2, WIDTH[i + 1] / 2, LEVEL[i], CEIL[i]
    tip, eave_z = o + EAVE[i], z + h - 0.1
    inner, inner_z = (o, LEVEL[i + 1] - 0.05) if i == 3 else (up, LEVEL[i + 1] + 0.35)
    right = [(inner, inner_z), (tip, eave_z + 0.3), (tip - 0.4, eave_z - 0.05), (o, z + h - 0.15)]
    for s in (1, -1):
        poly([(s * x, y) for x, y in right])
    poly([(-inner, inner_z), (inner, inner_z), (tip, eave_z + 0.3), (tip - 0.5, eave_z - 0.05),
          (-tip + 0.5, eave_z - 0.05), (-tip, eave_z + 0.3)])
    for k in range(1, 4):  # shingle rows
        t = k / 4
        x = inner + (tip - inner) * t
        y = inner_z + (eave_z + 0.3 - inner_z) * t
        d.line([e(-x + 0.1, y - 0.12 * t), e(x - 0.1, y - 0.12 * t)], fill=SOFT, width=1)
# deck and rail at floor 5
dk = WIDTH[4] / 2 + DECK
poly([(-dk, LEVEL[4] - 0.05), (dk, LEVEL[4] - 0.05), (dk, LEVEL[4] + 0.12), (-dk, LEVEL[4] + 0.12)])
d.line([e(-dk, LEVEL[4] + 1.0), e(dk, LEVEL[4] + 1.0)], fill=INK, width=3)
k = -dk
while k <= dk + 1e-9:
    d.line([e(k, LEVEL[4] + 0.12), e(k, LEVEL[4] + 1.0)], fill=SOFT, width=2)
    k += 0.5
# top roof and spire
top_z, tip = LEVEL[4] + CEIL[4], WIDTH[4] / 2 + EAVE[4]
APEX = top_z + 2.6
poly([(0, APEX), (1.4, top_z + 1.5), (3.6, top_z + 0.6), (tip, top_z + 0.35), (tip - 0.5, top_z - 0.05),
      (-tip + 0.5, top_z - 0.05), (-tip, top_z + 0.35), (-3.6, top_z + 0.6), (-1.4, top_z + 1.5)])
SPIRE = APEX + 3.0
d.line([e(0, APEX), e(0, SPIRE)], fill=INK, width=5)
for k in range(6):
    z, r = APEX + 0.5 + 0.35 * k, 0.45 - 0.04 * k
    d.line([e(-r, z), e(r, z)], fill=INK, width=4)
d.ellipse([e(-0.15, SPIRE + 0.3), e(0.15, SPIRE)], outline=INK, width=3)
# ground, levels, direction
d.line([e(-9.5, 0), e(9.6, 0)], fill=INK, width=5)
for i, z in enumerate(LEVEL + [round(top_z + SLAB, 2)]):
    x = 2790
    y = GY - z * S
    dashed((x - 40, y), (e(-8.5, 0)[0], y))
    text(x - 8, y - 18, "+%.1f" % z, 26, True)
    if i < 5:
        text(x - 8, y - CEIL[i] * S / 2 - 6, "F%d" % (i + 1), 26, fill=SOFT)
for k, y in enumerate((1560, 1580, 1600)):
    dashed((3420 + 30 * k, y), (3800 - 20 * k, y))
d.line([(3480, 1740), (3590, 1640), (3620, 1665), (3665, 1625), (3800, 1740)], fill=INK, width=3)
d.line([(3555, 1672), (3585, 1690), (3600, 1668), (3640, 1688), (3665, 1660), (3700, 1675)], fill=SOFT, width=2)
text(3330, 1780, "EAST (right): lake, then a far snow-capped mountain", 28, True)
text(3330, 1820, "greenery all around, trees kept low on the east side", 26, fill=SOFT)

# ---------------------------------------------------------------- title block
bx, by = 1860, 1180
d.rectangle([bx, by, 2680, 2100], fill=BG, outline=INK, width=4)
text(bx + 30, by + 50, "PAGODA HOUSE", 52, True, anchor="lm")
text(bx + 30, by + 105, "5 floors, one family: 2 adults, 2 children", 30, anchor="lm")
for k, s in enumerate((
        "Dimensions in metres.",
        "Floor widths = outer face of walls.",
        "Room sizes: east-west x north-south.",
        "Outer walls 0.2  |  floor structure 0.3",
        "North is up on every plan.",
        "Stair turns around a central timber column.",
        "Floors 1 to 4: 20 risers each (1 full turn).",
        "Floor 4 to 5: 15 risers (3/4 turn).",
        "Up = counter-clockwise from south-east corner.",
        "If built for real: sprinklers throughout",
        "and a protected stair.")):
    text(bx + 30, by + 170 + 44 * k, s, 28, anchor="lm")
# north arrow, east marker, 5 m scale bar
ax, ay = bx + 90, by + 750
d.polygon([(ax, ay - 80), (ax - 24, ay - 20), (ax, ay - 34), (ax + 24, ay - 20)], fill=INK)
d.line([(ax, ay - 34), (ax, ay + 40)], fill=INK, width=4)
text(ax, ay - 108, "N", 40, True)
text(ax + 90, ay - 10, "EAST > lake + mountain", 32, True, anchor="lm")
sx, sy = bx + 60, by + 850
for k in range(5):
    d.rectangle([sx + k * S, sy, sx + (k + 1) * S, sy + 18], fill=INK if k % 2 == 0 else BG, outline=INK, width=2)
text(sx, sy + 46, "0", 28)
text(sx + 5 * S, sy + 46, "5 m", 28)

im.save(os.path.join(HERE, "pagoda-blueprint.png"))
# the same tables for the Blender build (Blender's Python has no PIL, so it cannot import this file)
os.makedirs(os.path.join(HERE, "pagoda_blender"), exist_ok=True)
with open(os.path.join(HERE, "pagoda_blender", "pagoda.json"), "w") as f:
    json.dump({"WIDTH": WIDTH, "CEIL": CEIL, "LEVEL": LEVEL, "EAVE": EAVE, "SILL": SILL, "SLAB": SLAB, "WALL": WALL,
               "DECK": DECK, "CORE": CORE, "PART": PART, "FURNITURE": FURNITURE, "ROOMS": ROOMS, "WINDOWS": WINDOWS, "DOORS": DOORS,
               "FRONT_DOOR": ["W", 0, 1.2]}, f, indent=1)
x0, x1, y0, y1 = outer[0]
print("IMW, IMH = %d, %d" % (W, H))
print("PX0, PX1, PY0, PY1 = %d, %d, %d, %d  # floor 1 outer wall faces, %.1f m both ways" % (x0, x1, y0, y1, WIDTH[0]))
print("levels", LEVEL, "roof apex %.1f spire %.1f" % (APEX, SPIRE + 0.3))
for i, rooms in enumerate(ROOMS):
    print("F%d" % (i + 1), "; ".join("%s %.1fx%.1f" % (n, r[2] - r[0], r[3] - r[1]) for n, r, _ in rooms))
