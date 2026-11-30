"""Pagoda interiors: floors, ceilings, shoji, furniture, lamps and the floor 1 indoor garden.

build.py calls build(its globals). All positions are PLAN numbers (x east, y south, origin at the column). Furniture
positions and sizes come from pagoda.json (FURNITURE, drawn by draw_pagoda.py); only the detail inside them is here.
"""
import math
import random

import bmesh


def build(ns):
    K, P = ns["K"], ns["P"]
    C, LEVEL, CEIL, WIDTH, WALL, SLAB = ns["C"], ns["LEVEL"], ns["CEIL"], ns["WIDTH"], ns["WALL"], ns["SLAB"]
    box, pieces, material, TIMBER = ns["box"], ns["pieces"], ns["material"], ns["TIMBER"]
    TIMBER_LEVEL, PLASTER = ns["TIMBER_LEVEL"], ns["PLASTER"]
    rnd = random.Random(11)

    # ------------------------------------------------------------ materials
    def flat(name, color, rough=0.6, metal=0.0):
        return K.principled(name, color, rough, metal)

    def cloth(name, color):
        return K.fabric(name, color) if "rough_linen" in K.ASSETS else flat(name, color, 0.92)

    OAK = material("oak", "oak_veneer_01", (0.66, 0.45, 0.25), 0.45, 0.9, keep=0.65, value=1.1, sat=0.75, rough=(0.4, 0.22))
    DARKWOOD = flat("darkwood", (0.045, 0.022, 0.012), 0.35)
    TATAMI = material("tatami", "tatami_mat", (0.50, 0.40, 0.18), 0.8, 1.8, keep=0.8, value=0.95, sat=0.7,
                      tint=(1.0, 0.9, 0.7), rough=(0.6, 0.3))
    STONE = material("stone", "japanese_stone_wall", (0.12, 0.115, 0.105), 0.55, 1.9, keep=0.6, value=0.6, sat=0.3,
                     rough=(0.4, 0.3))
    ROCK = material("rock", "mossy_rock", (0.13, 0.13, 0.10), 0.7, 1.2, keep=0.8, value=0.6, sat=0.6, rough=(0.5, 0.3))
    MOSS = material("moss", "mossy_rock", (0.055, 0.11, 0.018), 0.95, 0.5, keep=0.25, value=0.8, sat=1.3, rough=(0.2, 0.8))
    GRAVEL = material("gravel", "leaf_scattered_gravel", (0.42, 0.38, 0.30), 0.9, 1.8, keep=0.35, rough=(0.3, 0.6))
    WATER = flat("pond_water", (0.012, 0.022, 0.018), 0.03)
    IRON = flat("iron", (0.018, 0.016, 0.015), 0.45, 0.7)
    CERAMIC = flat("ceramic", (0.62, 0.58, 0.50), 0.22)
    GLAZE = flat("glaze", (0.09, 0.045, 0.02), 0.18)
    WHITE = flat("white", (0.72, 0.72, 0.70), 0.3)
    ASH = flat("ash", (0.18, 0.16, 0.14), 1.0)
    HERI = cloth("heri", (0.025, 0.022, 0.018))
    LINEN = cloth("linen", (0.66, 0.59, 0.46))
    SAGE = cloth("sage", (0.16, 0.20, 0.12))
    RUST = cloth("rust", (0.30, 0.09, 0.035))
    INDIGO = cloth("indigo", (0.035, 0.055, 0.12))
    RUG = cloth("rug", (0.38, 0.30, 0.19))
    SHOJI = K.paper("shoji", (0.93, 0.89, 0.80), (1.0, 0.66, 0.36), 0.12, 0.6)
    LANTERN = K.paper("lantern", (0.95, 0.88, 0.72), (1.0, 0.62, 0.28), 2.2, 0.6)
    BOOK = flat("book", (0.5, 0.5, 0.5), 0.65)
    N, L = BOOK.node_tree.nodes, BOOK.node_tree.links
    spine = K.ramp(N, L, N.new("ShaderNodeNewGeometry").outputs["Random Per Island"],
                   [(0.0, (0.55, 0.48, 0.34)), (0.17, (0.08, 0.10, 0.16)), (0.34, (0.30, 0.07, 0.04)), (0.5, (0.68, 0.64, 0.55)),
                    (0.67, (0.10, 0.17, 0.09)), (0.84, (0.40, 0.22, 0.07))], "CONSTANT")
    L.new(spine, N["Principled BSDF"].inputs["Base Color"])
    ns["SHOJI_MAT"], ns["LANTERN_MAT"] = SHOJI, LANTERN

    # ------------------------------------------------------------ small shapes
    def stage(i):
        K.STAGE[0] = "floor%d" % (i + 1)

    def cyl(name, x, y, r, z0, z1, mat, r2=None, verts=32):
        return K.cyl(name, C + x, C - y, r, z0, z1, mat, verts=verts, r2=r2)

    def ball(name, x, y, z, r, mat, squash=1.0):
        return K.sphere(name, C + x, C - y, z, r, mat, squash=squash, seg=20)

    def soft(name, x0, x1, y0, y1, z0, z1, mat, r=0.05):
        """A cushion: a box with a wide round edge."""
        o = K.box(name, C + x0, C + x1, C - y1, C - y0, z0, z1, mat, bevel=r, seg=4)
        return o

    def legs(name, x0, x1, y0, y1, z0, z1, mat, t=0.045):
        for x in (x0 + t, x1 - 2 * t):
            for y in (y0 + t, y1 - 2 * t):
                box(name, x, x + t, y, y + t, z0, z1, mat)

    def lamp(name, x, y, z, watts, r=0.0, color=(1.0, 0.70, 0.42)):
        o = K.light(name, "POINT", (C + x, C - y, z), watts, color, size=max(0.05, r * 0.5))
        return o

    def lantern(i, x, y, z, r=0.22, watts=25.0, cord=True):
        """A paper lantern with its light. z is the centre height above the floor."""
        stage(i)
        zc, top = LEVEL[i] + z, LEVEL[i] + CEIL[i]
        o = ball("lantern", x, y, zc, r, LANTERN, 0.78)
        o.visible_shadow = False
        for dz in (-0.78 * r, 0.78 * r):
            cyl("lantern_ring", x, y, r * 0.35, zc + dz - 0.012, zc + dz + 0.012, DARKWOOD)
        if cord:
            cyl("lantern_cord", x, y, 0.006, zc + 0.78 * r, top, IRON, verts=8)
        lamp("lamp_f%d" % (i + 1), x, y, zc, watts, r)

    def floor_lamp(i, x, y, watts=12.0):
        stage(i)
        z = LEVEL[i]
        cyl("andon_base", x, y, 0.16, z, z + 0.03, DARKWOOD)
        o = cyl("andon_paper", x, y, 0.13, z + 0.08, z + 0.52, LANTERN)
        o.visible_shadow = False
        for k in range(4):
            a = k * math.pi / 2
            px, py = x + 0.135 * math.cos(a), y + 0.135 * math.sin(a)
            box("andon_leg", px - 0.008, px + 0.008, py - 0.008, py + 0.008, z + 0.03, z + 0.56, DARKWOOD)
        lamp("lamp_f%d" % (i + 1), x, y, z + 0.3, watts, 0.1)

    def pot(x, y, z, r, h, mat=GLAZE):
        ball("pot", x, y, z + h * 0.45, r, mat, h / (2 * r) * 1.1)
        cyl("pot_neck", x, y, r * 0.42, z + h * 0.82, z + h * 1.05, mat)

    def branch(x, y, z, h):
        """A flowering twig for a vase."""
        tips = [(0.0, 0.0, 0.0), (0.04, 0.01, h * 0.35), (-0.02, 0.0, h * 0.65), (0.1, 0.02, h)]
        for a, b in zip(tips, tips[1:] ):
            K.tube("twig", (C + x + a[0], C - y + a[1], z + a[2]), (C + x + b[0], C - y + b[1], z + b[2]), 0.006, DARKWOOD, verts=6)
        for k in range(14):
            t = rnd.choice(tips[1:])
            ball("blossom", x + t[0] + rnd.uniform(-0.07, 0.07), y + rnd.uniform(-0.05, 0.05), z + t[2] + rnd.uniform(-0.08, 0.06), 0.016, CERAMIC)

    def books(x0, x1, y0, y1, z, h, along_y):
        """One mesh: a row of books standing on a shelf."""
        slabs, t, end = [], (y0 if along_y else x0), (y1 if along_y else x1)
        while t < end - 0.03:
            w = rnd.uniform(0.022, 0.05)
            if rnd.random() < 0.08:
                t += rnd.uniform(0.05, 0.15)
                continue
            tall = h * rnd.uniform(0.65, 0.95)
            a, b = t, min(t + w - 0.003, end)
            xa, xb, ya, yb = (x0, x1, a, b) if along_y else (a, b, y0, y1)
            slabs.append(tuple((C + px, C - py, z + tall) for px, py in ((xa, yb), (xb, yb), (xb, ya), (xa, ya))) + (tall,))
            t += w
        bm = bmesh.new()
        for *top, tall in slabs:
            v = [bm.verts.new(p) for p in top] + [bm.verts.new((p[0], p[1], p[2] - tall)) for p in top]
            for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
                bm.faces.new([v[k] for k in f])
        if slabs:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            K._obj("books", bm, [BOOK])
        else:
            bm.free()

    def shoji(name, kind, c, a, b, z0, z1, face=1, cell=0.3, paper=True):
        """A paper screen on a wall line: kind 'h' runs along x at y = c, 'v' runs along y at x = c."""
        def part(n, a0, a1, h0, h1, d0, d1, mat):
            lo, hi = sorted((c + face * d0, c + face * d1))
            if kind == "h":
                box(n, a0, a1, lo, hi, h0, h1, mat)
            else:
                box(n, lo, hi, a0, a1, h0, h1, mat)

        if paper:
            part(name + "_paper", a, b, z0, z1, 0.0, 0.006, SHOJI)
        n = max(1, round((b - a) / (cell * 3)))
        for k in range(n + 1):  # stiles
            x = a + (b - a - 0.035) * k / n
            part(name + "_stile", x, x + 0.035, z0, z1, 0.006, 0.026, TIMBER)
        for z in (z0, z1 - 0.04):
            part(name + "_rail", a, b, z, z + 0.04, 0.006, 0.024, TIMBER_LEVEL)
        m = max(1, round((b - a) / cell))
        for k in range(1, m):
            x = a + (b - a) * k / m
            part(name + "_kumiko", x - 0.005, x + 0.005, z0, z1, 0.006, 0.016, TIMBER)
        rows = max(1, round((z1 - z0) / (cell * 1.4)))
        for k in range(1, rows):
            z = z0 + (z1 - z0) * k / rows
            part(name + "_kumiko", a, b, z - 0.005, z + 0.005, 0.006, 0.015, TIMBER_LEVEL)

    # ------------------------------------------------------------ floors: boards and tiles
    def boards(i, areas, holes, width=0.19, mat=OAK):
        """Boards run north to south in each (x0, y0, x1, y1) area, cut round the holes."""
        stage(i)
        z = LEVEL[i]
        for x0, y0, x1, y1 in areas:
            x = x0
            while x < x1 - 0.01:
                xb = min(x + width, x1)
                spans = [(y0, y1)]
                for hx0, hy0, hx1, hy1 in holes:
                    if hx0 < xb - 1e-3 and hx1 > x + 1e-3:
                        spans = [s for a, b in spans for s in ((a, min(b, hy0)), (max(a, hy1), b)) if s[1] - s[0] > 0.02]
                for a, b in spans:
                    y = a
                    while y < b - 0.02:
                        yb = min(y + rnd.uniform(1.5, 2.8), b)
                        box("ita", x + 0.001, xb - 0.001, y + 0.001, yb - 0.001, z, z + 0.012, mat)
                        y = yb
                x = xb

    def tiles(i, x0, y0, x1, y1, size, mat=STONE):
        stage(i)
        z = LEVEL[i]
        nx, ny = max(1, round((x1 - x0) / size)), max(1, round((y1 - y0) / size))
        for a in range(nx):
            for b in range(ny):
                box("tile", x0 + (x1 - x0) * a / nx + 0.004, x0 + (x1 - x0) * (a + 1) / nx - 0.004,
                    y0 + (y1 - y0) * b / ny + 0.004, y0 + (y1 - y0) * (b + 1) / ny - 0.004, z, z + 0.014, mat)

    core = (-1.5, -1.5, 1.5, 1.5)
    h = [w / 2 - WALL for w in WIDTH]
    # floor 1: stone entry and utility in the west, timber after the step, stone in the bath and WC, gravel in the garden
    tiles(0, -h[0], -h[0], -2.5, 2.4, 0.6)
    boards(0, [(-2.5, -h[0], h[0], 3.0)], [(2.4, -3.0, h[0], 2.4), (4.8, -h[0], h[0], -5.0)])
    tiles(0, 2.4, -3.0, h[0], 2.4, 0.45)
    tiles(0, 4.8, -h[0], h[0], -5.0, 0.3)
    tiles(0, -h[0], 2.4, -2.5, 3.0, 0.3)
    stage(0)
    box("gravel", -h[0], h[0], 3.0, h[0], 0.0, 0.01, GRAVEL)
    box("garden_kerb", -h[0], h[0], 2.97, 3.05, 0.0, 0.07, ROCK)
    boards(1, [(-h[1], -h[1], h[1], h[1])], [core])
    boards(2, [(-h[2], -h[2], h[2], h[2])], [core])
    boards(3, [(-h[3], -h[3], h[3], h[3])], [core, (-h[3], -5.3, -2.3, -1.8)])
    tiles(3, -h[3], -5.3, -2.3, -1.8, 0.3)
    boards(4, [(-h[4], -h[4], h[4], h[4])], [core])

    # ------------------------------------------------------------ ceilings: boards on beams
    for i in range(5):
        stage(i)
        top, o = LEVEL[i] + CEIL[i], h[i]
        hole = [core] if i < 4 else []
        x = -o
        while x < o - 0.01:  # ceiling boards, 0.3 wide
            xb = min(x + 0.3, o)
            spans = [(-o, o)]
            for hx0, hy0, hx1, hy1 in hole:
                if hx0 < xb - 1e-3 and hx1 > x + 1e-3:
                    spans = [(-o, hy0), (hy1, o)]
            for a, b in spans:
                box("ceil_board", x + 0.002, xb - 0.002, a, b, top - 0.012, top, TIMBER)
            x = xb
        y = -o + 0.7
        while y < o - 0.3:  # beams run east to west and stop at the stair
            spans = [(-o, -1.5), (1.5, o)] if hole and -1.58 < y < 1.5 else [(-o, o)]
            for a, b in spans:
                box("beam", a, b, y, y + 0.09, top - 0.125, top - 0.012, TIMBER_LEVEL)
            y += 1.45

    # ------------------------------------------------------------ paper screens
    stage(4)  # tea room: the west wall is a run of screens, as refs/2_tea_room.png
    z = LEVEL[4]
    for a, b in ((-4.8, -3.2), (-2.3, 2.3), (3.5, 4.8)):
        shoji("tea", "v", 1.65, a, b, z + 0.05, z + 2.1)
    stage(3)  # floor 4: a paper screen slid over half of each small window
    z, o = LEVEL[3], WIDTH[3] / 2 - WALL
    for side, c, w in P["WINDOWS"][3]:
        sill, wh = P["SILL"][3]
        kind = "h" if side in "NS" else "v"
        wall_at = -o if side in "NW" else o
        shoji("mado", kind, wall_at, c - w / 2, c, z + sill - 0.03, z + sill + wh + 0.03, face=1 if side in "NW" else -1, cell=0.2)

    # ------------------------------------------------------------ furniture
    def rect_item(i, kind, r, z0, z1, n):
        x0, y0, x1, y1 = r
        mx, my, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
        a, b = LEVEL[i] + z0, LEVEL[i] + z1
        name = "furn_" + kind
        along_y = d > w
        if kind == "tub":
            t = 0.07
            box(name, x0, x1, y0, y0 + t, a, b, OAK)
            box(name, x0, x1, y1 - t, y1, a, b, OAK)
            box(name, x0, x0 + t, y0 + t, y1 - t, a, b, OAK)
            box(name, x1 - t, x1, y0 + t, y1 - t, a, b, OAK)
            box(name, x0 + t, x1 - t, y0 + t, y1 - t, a, a + 0.05, OAK)
            box("water", x0 + t, x1 - t, y0 + t, y1 - t, b - 0.12, b - 0.11, WATER)
        elif kind == "tank":
            soft(name, x0, x1, y0, y1, a, b, WHITE, 0.02)
        elif kind in ("counter", "island"):
            box(name, x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, a, b - 0.04, OAK)
            box(name, x0, x1, y0, y1, b - 0.04, b, STONE if kind == "island" else TIMBER_LEVEL)
            length = d if along_y else w
            m = max(1, round(length / 0.55))
            for k in range(m):  # door fronts on both long faces
                p0, p1 = k * length / m + 0.015, (k + 1) * length / m - 0.015
                for face in (0, 1):
                    if along_y:
                        fx = x1 - 0.02 if face else x0 + 0.008
                        box(name + "_door", fx, fx + 0.012, y0 + p0, y0 + p1, a + 0.08, b - 0.07, TIMBER)
                        box(name + "_pull", fx - 0.004, fx + 0.016, y0 + (p0 + p1) / 2 - 0.05, y0 + (p0 + p1) / 2 + 0.05, b - 0.13, b - 0.115, IRON)
                    else:
                        fy = y1 - 0.02 if face else y0 + 0.008
                        box(name + "_door", x0 + p0, x0 + p1, fy, fy + 0.012, a + 0.08, b - 0.07, TIMBER)
            if i == 1:
                for k in range(3):
                    pot(mx + rnd.uniform(-0.12, 0.12), y0 + 0.25 + k * 0.28 + (0 if kind == "island" else 5.5), b, 0.07, 0.17)
        elif kind == "bench":
            box(name, x0, x1, y0, y1, b - 0.06, b, TIMBER_LEVEL)
            for p in (y0 + 0.08, y1 - 0.14):
                box(name, x0 + 0.03, x1 - 0.03, p, p + 0.06, a, b - 0.06, TIMBER)
            soft(name + "_cushion", x0 + 0.02, x1 - 0.02, y0 + 0.1, y0 + 0.6, b, b + 0.05, INDIGO, 0.02)
        elif kind == "cupboard":
            box(name, x0 + 0.01, x1 - 0.01, y0 + 0.03, y1, a, b, OAK)
            shoji(name + "_front", "h", y0 + 0.03, x0 + 0.02, x1 - 0.02, a + 0.12, b - 0.05, face=-1, cell=0.14)
        elif kind == "pond":
            for p0, p1, q0, q1 in ((x0, x1, y0, y0 + 0.14), (x0, x1, y1 - 0.14, y1), (x0, x0 + 0.14, y0 + 0.14, y1 - 0.14),
                                   (x1 - 0.14, x1, y0 + 0.14, y1 - 0.14)):
                soft(name + "_rim", p0, p1, q0, q1, a, a + 0.11, ROCK, 0.045)
            box(name + "_water", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, a, a + 0.045, WATER)
        elif kind == "sink":
            box(name, x0, x1, y0, y1, a, b, IRON)
            K.tube(name + "_tap", (C + x0 - 0.04, C - my, b), (C + x0 - 0.04, C - my, b + 0.3), 0.016, IRON, verts=10)
            K.tube(name + "_tap", (C + x0 - 0.04, C - my, b + 0.3), (C + x0 + 0.16, C - my, b + 0.3), 0.014, IRON, verts=10)
        elif kind == "hearth":  # irori: a timber frame round a bed of ash, an iron kettle on a hanging hook
            t = 0.13
            for p0, p1, q0, q1 in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
                box(name, p0, p1, q0, q1, a, b, DARKWOOD)
            box(name, x0 + t, x1 - t, y0 + t, y1 - t, a, b - 0.08, ASH)
            for k in range(7):
                ball("ember", mx + rnd.uniform(-0.1, 0.1), my + rnd.uniform(-0.15, 0.15), b - 0.08, 0.025,
                     K.emissive("ember", (1.0, 0.22, 0.03), 5.0) if k == 0 else DARKWOOD, 0.7)
            ball("kettle", mx, my, b + 0.17, 0.14, IRON, 0.75)
            cyl("kettle_lid", mx, my, 0.06, b + 0.27, b + 0.30, IRON)
            cyl("hook", mx, my, 0.014, b + 0.30, LEVEL[i] + CEIL[i], IRON, verts=8)
            lamp("lamp_f2", mx, my, b + 0.05, 5.0, 0.1, (1.0, 0.4, 0.12))
        elif kind == "hearth_top":
            pass
        elif kind == "table":
            box(name, x0, x1, y0, y1, a, b, TIMBER_LEVEL)
            for p in (y0 + 0.45, y1 - 0.55):
                box(name, x0 + 0.12, x1 - 0.12, p, p + 0.1, LEVEL[i], a, TIMBER)
            box(name, mx - 0.05, mx + 0.05, y0 + 0.55, y1 - 0.55, LEVEL[i] + 0.2, LEVEL[i] + 0.28, TIMBER_LEVEL)
            for k in range(4):
                py = y0 + 0.55 + k * 1.37
                for px in (x0 + 0.22, x1 - 0.22):
                    cyl("bowl", px, py, 0.055, b, b + 0.06, CERAMIC, r2=0.085)
                    cyl("cup", px + 0.02, py + 0.2, 0.032, b, b + 0.08, GLAZE)
            pot(mx, my, b, 0.11, 0.27)
            branch(mx, my, b + 0.26, 0.45)
        elif kind == "bookshelf":  # open on both long sides, a board down the middle
            t = 0.03
            for p in (y0, y0 + d / 3, y0 + 2 * d / 3, y1 - t):
                box(name, x0, x1, p, p + t, a, b, OAK)
            box(name, mx - 0.01, mx + 0.01, y0 + t, y1 - t, a, b, OAK)
            levels = 5
            for k in range(levels + 1):
                s = a + (b - a - t) * k / levels
                box(name, x0, x1, y0 + t, y1 - t, s, s + t, OAK)
                if k < levels:
                    gap = (b - a - t) / levels - t
                    books(x0 + 0.04, mx - 0.02, y0 + 0.05, y1 - 0.05, s + t, gap, True)
                    books(mx + 0.02, x1 - 0.04, y0 + 0.05, y1 - 0.05, s + t, gap, True)
            pot(mx - 0.12, y0 + 0.4, b, 0.09, 0.2, CERAMIC)
        elif kind == "shelves":
            along_y = d > w
            t = 0.03
            ends = ((x0, x0 + t, y0, y1), (x1 - t, x1, y0, y1))
            for p0, p1, q0, q1 in ends:
                box(name, p0, p1, q0, q1, a, b, OAK)
            levels = max(2, round((b - a) / 0.34))
            for k in range(levels + 1):
                s = a + (b - a - t) * k / levels
                box(name, x0 + t, x1 - t, y0, y1, s, s + t, OAK)
                if k < levels:
                    if i == 4 and w > 1.5:
                        books(x0 + 0.1, x1 - 0.5, y0 + 0.05, y0 + 0.3, s + t, (b - a) / levels - t, False)
                    else:
                        for px in (x0 + 0.22, x1 - 0.26):
                            pot(px, my, s + t, rnd.uniform(0.05, 0.075), rnd.uniform(0.1, 0.2), rnd.choice((CERAMIC, GLAZE, IRON)))
        elif kind == "desk":
            box(name, x0, x1, y0, y1, b - 0.04, b, TIMBER_LEVEL)
            legs(name, x0, x1, y0, y1, a, b - 0.04, TIMBER)
            lx, ly = (mx, y0 + 0.18) if along_y else (x0 + 0.18, my)
            cyl("desk_lamp_base", lx, ly, 0.07, b, b + 0.02, IRON)
            cyl("desk_lamp_stem", lx, ly, 0.008, b + 0.02, b + 0.24, IRON, verts=8)
            o = cyl("desk_lamp_shade", lx, ly, 0.11, b + 0.22, b + 0.36, LANTERN, r2=0.06)
            o.visible_shadow = False
            lamp("lamp_f%d" % (i + 1), lx, ly, b + 0.27, 6.0, 0.08)
            soft("book_open", mx - 0.12, mx + 0.12, my - 0.09, my + 0.09, b, b + 0.025, CERAMIC, 0.008)
        elif kind == "window_seat":
            box(name, x0, x1, y0, y1, a, b - 0.1, OAK)
            m = 5
            for k in range(m):
                soft(name + "_cushion", x0 + 0.01, x1 - 0.01, y0 + d * k / m + 0.01, y0 + d * (k + 1) / m - 0.01, b - 0.1, b, LINEN, 0.035)
            for k, mat in ((0, SAGE), (1, RUST), (2, LINEN)):
                p = (y0 + 0.2, y0 + 0.75, y1 - 0.7)[k]
                soft(name + "_pillow", x1 - 0.2, x1 - 0.06, p, p + 0.46, b, b + 0.36, mat, 0.065)
        elif kind == "sofa":
            back_north = my < 0  # the 2 sofas face each other
            for p in (x0 + 0.04, x1 - 0.1):
                legs(name, p, p + 0.06, y0 + 0.02, y1 - 0.02, a, a + 0.12, TIMBER, 0.03)
            box(name, x0, x1, y0, y1, a + 0.12, a + 0.2, TIMBER_LEVEL)
            for k in range(3):
                soft(name + "_seat", x0 + 0.1 + k * (w - 0.2) / 3 + 0.005, x0 + 0.1 + (k + 1) * (w - 0.2) / 3 - 0.005,
                     y0 + 0.02, y1 - 0.02, a + 0.2, b, LINEN, 0.06)
            by = (y0, y0 + 0.18) if back_north else (y1 - 0.18, y1)
            soft(name + "_back", x0 + 0.1, x1 - 0.1, by[0], by[1], a + 0.3, a + 0.8, LINEN, 0.07)
            for p in (x0, x1 - 0.1):
                soft(name + "_arm", p, p + 0.1, y0, y1, a + 0.2, a + 0.6, LINEN, 0.04)
            for px, mat in ((x0 + 0.16, SAGE), (x1 - 0.54, RUST)):
                py = (y0 + 0.18, y0 + 0.32) if back_north else (y1 - 0.32, y1 - 0.18)
                soft(name + "_pillow", px, px + 0.38, py[0], py[1], b, b + 0.32, mat, 0.065)
        elif kind == "low_table":
            box(name, x0, x1, y0, y1, b - 0.06, b, TIMBER_LEVEL)
            legs(name, x0, x1, y0, y1, a, b - 0.06, TIMBER, 0.07)
            pot(mx - 0.3, my, b, 0.08, 0.2, CERAMIC)
            branch(mx - 0.3, my, b + 0.19, 0.35)
            cyl("cup", mx + 0.15, my - 0.1, 0.035, b, b + 0.07, CERAMIC)
            soft("book", mx + 0.1, mx + 0.36, my + 0.05, my + 0.24, b, b + 0.04, INDIGO, 0.006)
        elif kind == "bed_base":
            box(name, x0, x1, y0, y1, a + 0.1, b - 0.03 if b - a > 0.3 else b, OAK)
            legs(name, x0, x1, y0, y1, a, a + 0.1, DARKWOOD, 0.06)
            if b - a > 0.3:  # a child's bed carries its own mattress and quilt
                soft(name + "_mattress", x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, b - 0.05, b + 0.08, LINEN, 0.05)
                soft(name + "_quilt", x0 + 0.65, x1 - 0.02, y0 + 0.01, y1 - 0.01, b + 0.06, b + 0.13, SAGE if y0 < 0 else RUST, 0.035)
            # the alcove: posts, a light frame overhead, a boarded head and a curtain at the foot
            zt = LEVEL[i] + 1.9
            for px in (x0, x1 - 0.06):
                for py in (y0, y1 - 0.06):
                    box("alcove_post", px, px + 0.06, py, py + 0.06, LEVEL[i], zt, TIMBER)
            for py in (y0, y1 - 0.06):
                box("alcove_beam", x0, x1, py, py + 0.06, zt - 0.07, zt, TIMBER_LEVEL)
            for px in (x0, x1 - 0.06):
                box("alcove_beam", px, px + 0.06, y0 + 0.06, y1 - 0.06, zt - 0.07, zt, TIMBER_LEVEL)
            if x1 - x0 > y1 - y0 and b - a > 0.3:  # child: bed runs east to west
                box("alcove_head", x0, x0 + 0.03, y0 + 0.06, y1 - 0.06, b, zt - 0.07, TIMBER)
                for k in range(4):
                    soft("curtain", x1 - 0.05 + (k % 2) * 0.012, x1 - 0.025 + (k % 2) * 0.012, y0 + 0.06 + k * 0.07,
                         y0 + 0.13 + k * 0.07, LEVEL[i] + 0.08, zt - 0.08, LINEN, 0.012)
                lamp("lamp_f4", x0 + 0.25, my, zt - 0.4, 5.0, 0.06)
            else:  # parents
                box("alcove_head", x0 + 0.06, x1 - 0.06, y1 - 0.03, y1, b + 0.2, b + 0.65, TIMBER_LEVEL)
                for k in range(4):
                    soft("curtain", x0 + 0.06 + k * 0.07, x0 + 0.13 + k * 0.07, y0 + 0.025 + (k % 2) * 0.012,
                         y0 + 0.05 + (k % 2) * 0.012, LEVEL[i] + 0.08, zt - 0.08, LINEN, 0.012)
                lamp("lamp_f4", mx, y1 - 0.25, zt - 0.4, 6.0, 0.06)
        elif kind == "mattress":
            soft(name, x0, x1, y0, y1, a, b, LINEN, 0.07)
            soft(name + "_quilt", x0 - 0.04, x1 + 0.04, y0 - 0.02, y0 + 1.35, b - 0.03, b + 0.07, INDIGO, 0.045)
        elif kind == "pillow":
            soft(name, x0, x1, y0, y1, a, b + 0.04, WHITE, 0.05)
        elif kind == "washer":
            soft(name, x0, x1, y0, y1, a, b, WHITE, 0.03)
            K.tube(name + "_door", (C + mx, C - y0, a + 0.45), (C + mx, C - y0 + 0.02, a + 0.45), 0.2, IRON)
            K.tube(name + "_glass", (C + mx, C - y0 + 0.02, a + 0.45), (C + mx, C - y0 + 0.03, a + 0.45), 0.14, WATER)
            soft("towel", x0 + 0.08, x1 - 0.08, my - 0.2, my + 0.2, b, b + 0.09, SAGE, 0.03)
        elif kind == "tatami":
            box(name, x0 + 0.003, x1 - 0.003, y0 + 0.003, y1 - 0.003, a + 0.012, b, TATAMI)
            for p in (x0 + 0.003, x1 - 0.033):
                box(name + "_heri", p, p + 0.03, y0 + 0.003, y1 - 0.003, b, b + 0.002, HERI)
        elif kind == "tokonoma":
            box(name, x0, x1, y0, y1, a, b - 0.02, OAK)
            box(name, x0, x1, y0, y1, b - 0.02, b, DARKWOOD)
            box(name + "_post", x0 - 0.1, x0, y1 - 0.1, y1, a, LEVEL[i] + CEIL[i], TIMBER)
            box("scroll", mx - 0.28, mx + 0.28, y0 - 0.045, y0 - 0.035, a + 0.65, a + 2.0, LINEN)
            box("scroll_paper", mx - 0.2, mx + 0.2, y0 - 0.034, y0 - 0.03, a + 0.8, a + 1.85, SHOJI)
            for z in (a + 0.63, a + 2.0):
                K.tube("scroll_rod", (C + mx - 0.32, C - y0 + 0.04, z), (C + mx + 0.32, C - y0 + 0.04, z), 0.018, DARKWOOD)
            pot(mx + 0.45, my, b, 0.12, 0.28)
            branch(mx + 0.45, my, b + 0.27, 0.6)
            lamp("lamp_f5", mx, y1 - 0.15, a + 2.15, 9.0, 0.08)
        elif kind == "tea_hearth":  # ro: a lacquered frame, ash and the iron kettle
            t = 0.045
            for p0, p1, q0, q1 in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
                box(name, p0, p1, q0, q1, LEVEL[i], b + 0.004, DARKWOOD)
            box(name, x0 + t, x1 - t, y0 + t, y1 - t, LEVEL[i], b - 0.02, ASH)
            ball("kettle", mx, my, b + 0.07, 0.15, IRON, 0.62)
            cyl("kettle_lid", mx, my, 0.07, b + 0.14, b + 0.17, IRON)
            ball("kettle_knob", mx, my, b + 0.19, 0.02, IRON)
        elif kind == "hob":
            pass
        else:
            raise ValueError(("no builder for", kind))

    def circle_item(i, kind, v, z0, z1, n):
        x, y, r = v
        a, b = LEVEL[i] + z0, LEVEL[i] + z1
        name = "furn_" + kind
        if kind == "stool":
            cyl(name, x, y, r * 0.95, b - 0.07, b, OAK)
            cyl(name, x, y, r * 0.65, a, b - 0.07, OAK, r2=r * 0.8)
            if i == 0 and n % 2:
                cyl("bucket", x - 0.45, y + 0.25, 0.13, a, a + 0.18, OAK, r2=0.15)
        elif kind == "seat":
            soft(name + "_cushion", x - r * 0.82, x + r * 0.82, y - r * 0.82, y + r * 0.82, b - 0.055, b, RUST if i == 1 else SAGE, 0.025)
            box(name, x - r * 0.88, x + r * 0.88, y - r * 0.88, y + r * 0.88, b - 0.09, b - 0.055, TIMBER_LEVEL)
            legs(name, x - r * 0.85, x + r * 0.85, y - r * 0.85, y + r * 0.85, a, b - 0.09, TIMBER, 0.035)
            if i == 1:  # dining chairs: a back on the side away from the table
                back = x - r * 0.88 if x < 4.25 else x + r * 0.88 - 0.03
                for py in (y - r * 0.8, y + r * 0.8 - 0.035):
                    box(name, back, back + 0.03, py, py + 0.035, b - 0.09, b + 0.42, TIMBER)
                box(name, back, back + 0.025, y - r * 0.8, y + r * 0.8, b + 0.28, b + 0.40, TIMBER_LEVEL)
        elif kind == "toilet":
            cyl(name, x, y, r * 0.65, a, b - 0.05, WHITE, r2=r * 0.9)
            cyl(name, x, y, r, b - 0.05, b, WHITE)
        elif kind == "basin":
            cyl(name, x, y, r * 0.35, a, b - 0.12, OAK)
            cyl(name, x, y, r * 0.5, b - 0.12, b, CERAMIC, r2=r * 1.1)
            K.tube(name + "_tap", (C + x - r, C - y, b - 0.05), (C + x - r, C - y, b + 0.2), 0.012, IRON, verts=8)
        elif kind == "moss":
            K.sphere(name, C + x, C - y, a, r, MOSS, squash=(z1 - z0) / r, seg=28)
            for k in range(7):
                ang, rr = rnd.uniform(0, 6.28), rnd.uniform(0.6, 1.25) * r
                ball(name, x + rr * math.cos(ang), y + rr * math.sin(ang), a, rnd.uniform(0.08, 0.2), MOSS, 0.4)
        elif kind == "stepstone":
            o = cyl(name, x, y, r, a, b, STONE, r2=r * 0.86, verts=11)
            o.rotation_euler = (0, 0, rnd.uniform(0, 3))
        elif kind == "garden_plant":
            if r > 0.7:  # the maple
                K.sphere("moss_bed", C + x, C - y, a, r * 0.9, MOSS, squash=0.14, seg=28)
                if "tree_small_02" in K.ASSETS and not ns["OPTS"].get("noplants"):
                    K.place("tree_small_02", C + x - 0.15, C - y - 0.15, a, yaw=40, height=2.45,
                            hook=lambda objs: K.recolor_leaves(objs, hue=0.40, sat=1.5, value=0.85, match=("leaf", "leaves", "twig")))
            else:
                ball(name, x, y, a, r * 0.8, MOSS, 0.4)
                if "fern_02" in K.ASSETS and not ns["OPTS"].get("noplants"):
                    K.place_variant("fern_02", C + x, C - y, a + 0.05, yaw=rnd.uniform(0, 360), height=z1 - z0)
        elif kind == "hob":
            cyl(name, x, y, r, b - 0.02, b, IRON)
        else:
            raise ValueError(("no builder for", kind))

    count = {}
    for i, shape, v, (z0, z1), kind in P["FURNITURE"]:
        stage(i)
        count[kind] = count.get(kind, 0) + 1
        (rect_item if shape == "rect" else circle_item)(i, kind, v, z0, z1, count[kind])

    # ------------------------------------------------------------ the garden's planting, rocks and ground cover
    stage(0)
    if not ns["OPTS"].get("noplants"):
        for x, y, hh in ((-6.2, 3.7, 0.5), (-4.4, 6.2, 0.4), (-2.0, 5.9, 0.7), (-0.9, 3.8, 0.35), (2.3, 3.9, 0.45), (4.4, 6.2, 0.6),
                         (6.3, 6.3, 0.9), (1.9, 6.3, 0.5)):
            if "fern_02" in K.ASSETS:
                K.place_variant("fern_02", C + x, C - y, 0.0, yaw=rnd.uniform(0, 360), height=hh * 0.8)
        for x, y, hh in ((-6.3, 6.3, 1.5), (6.4, 4.4, 0.9)):
            if "shrub_02" in K.ASSETS:
                K.place_variant("shrub_02", C + x, C - y, 0.0, yaw=rnd.uniform(0, 360), height=hh)
        for x, y, s in ((-4.9, 5.7, 0.5), (1.9, 4.6, 0.35), (4.7, 4.6, 0.4), (-0.3, 4.4, 0.25)):
            if "rock_07" in K.ASSETS:
                K.place("rock_07", C + x, C - y, -0.03, yaw=rnd.uniform(0, 360), height=s * 0.8)
    for k in range(22):
        x, y = rnd.uniform(-6.3, 6.3), rnd.uniform(3.4, 6.5)
        if -0.1 < x < 1.7 and 4.0 < y < 6.6:
            continue
        ball("moss_small", x, y, 0.0, rnd.uniform(0.12, 0.38), MOSS, 0.22)

    # ------------------------------------------------------------ rugs, lamps and a few soft things
    stage(2)
    z = LEVEL[2] + 0.012
    soft("rug", 2.1, 5.0, -2.4, 2.4, z, z + 0.008, RUG, 0.003)
    soft("rug", -4.5, -2.4, -3.2, 3.2, z, z + 0.008, RUG, 0.003)
    stage(3)
    z = LEVEL[3] + 0.012
    for x0, y0, x1, y1, mat in ((2.4, -4.2, 4.4, -2.9, RUG), (2.4, 3.0, 4.4, 4.1, RUG), (2.7, -2.1, 5.1, -0.5, LINEN),
                                (-2.4, 3.2, 0.0, 4.4, RUG)):
        soft("rug", x0, x1, y0, y1, z, z + 0.014, mat, 0.006)
    stage(1)
    soft("rug", 3.0, 5.5, -3.0, 3.0, LEVEL[1] + 0.012, LEVEL[1] + 0.018, RUG, 0.002)

    # general warm light on each floor, and the brief's mood lamps
    for i, spots, watts in (
            (0, [(-4.6, -4.4), (-4.6, 0.2), (4.6, -0.4), (2.0, -4.8), (5.8, -5.9)], 28.0),
            (1, [(-4.2, -1.8), (-4.2, 1.8)], 30.0),
            (2, [(-4.3, -2.5), (-4.3, 2.5), (3.6, -3.4), (3.6, 3.4)], 24.0),
            (3, [(3.0, -3.8), (3.0, 3.8), (3.8, -0.6), (-3.8, -3.4), (-1.0, 3.8), (-4.0, 3.8), (-4.0, -0.3)], 11.0),
            (4, [(-3.2, 0.0), (0.0, -3.2), (0.0, 3.2)], 14.0)):
        for x, y in spots:
            lantern(i, x, y, CEIL[i] - 0.42, 0.17, watts)
    for y in (-1.4, 1.4):
        lantern(1, 4.25, y, 1.65, 0.24, 30.0)  # low over the long table
    # soft fill under each ceiling: the sun is low in the west, so the east rooms have no direct light
    for i, areas in ((0, [(-4.6, -3.0, 18), (4.5, -0.4, 14), (2.0, -4.8, 16), (0.0, 4.9, 22)]),
                     (1, [(-4.2, 0.0, 28), (3.9, 0.0, 34)]), (2, [(-4.0, 0.0, 40), (3.6, -2.6, 32), (3.6, 2.6, 32)]),
                     (3, [(3.2, -3.8, 8), (3.8, 0.0, 8), (3.2, 3.8, 8), (-3.6, 0.0, 10), (-1.0, 3.8, 8)]),
                     (4, [(3.2, -2.4, 18), (3.2, 2.4, 18), (-3.2, 0.0, 16), (0.0, 3.2, 8)])):
        stage(i)
        for x, y, watts in areas:
            o = K.light("fill_f%d" % (i + 1), "AREA", (C + x, C - y, LEVEL[i] + CEIL[i] - 0.14), watts * 1.3, (1.0, 0.80, 0.58), size=1.6)
            o.visible_camera = False
            o.visible_glossy = False
    floor_lamp(2, 5.0, -4.9)
    floor_lamp(4, 2.1, -3.9, 8.0)
    floor_lamp(0, -2.0, 2.6, 10.0)
    floor_lamp(0, 5.2, 2.0, 8.0)
