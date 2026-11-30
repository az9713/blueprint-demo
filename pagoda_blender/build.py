"""Pagoda house: the whole scene, and the check stills.

blender -b --factory-startup -P pagoda_blender/build.py -- --res 960x540 --samples 32 [shot names]
  shots: south hero vista eave tea tea_east living floors cuts (default: all)
  --flat              plain colours in place of the Poly Haven textures (fetch_assets.py downloads them)
  --screens windows   timber screens inside the windows only (default: also on the plain wall, user decision 2026-11-29)
  --noplants          leave out the Poly Haven plants and rocks
Writes out/<shot>.png and out/pagoda.blend. Numbers: pagoda.json (draw_pagoda.py). Interiors: interior.py.
Lake, mountain, sky and sun: setting.py. The film: film.py (it runs this file with --film).
Axes: X = east, Y = north, Z = up. The central column is at (7, 7). Plan numbers (y south) map as X = x + 7, Y = 7 - y.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for stale in ("interior", "setting"):
    sys.modules.pop(stale, None)  # the watch window reads them again after each change
import bkit as K  # noqa: E402  (Nyxera0x/blueprint kit, MIT, see LICENSE)
import interior  # noqa: E402
import setting  # noqa: E402

OPTS, SHOTS = K.args(default_shots=("south", "hero", "vista", "eave", "tea", "tea_east", "living", "floors", "cuts"))
scene = K.setup(OPTS, samples=32, res="960x540")
P = json.load(open(os.path.join(HERE, "pagoda.json")))
WIDTH, CEIL, LEVEL, EAVE, SILL = P["WIDTH"], P["CEIL"], P["LEVEL"], P["EAVE"], P["SILL"]
SLAB, WALL, DECK, CORE = P["SLAB"], P["WALL"], P["DECK"], P["CORE"]
C = 7.0  # column position on both axes
CLAY = K.principled("clay", (0.62, 0.60, 0.56), 0.85)


def material(name, tex, color, flat_rough, size=1.0, keep=1.0, flat_grain=False, **kw):
    """A Poly Haven texture when it is on disk, else the plain colour. `keep` is the share of the texture against
    `color` (the 2 textures are darker and more orange than the references). `flat_grain` lays the boards level."""
    if tex not in K.ASSETS or OPTS.get("flat"):
        return K.principled(name, color, flat_rough)
    m = K.textured(name, tex, size, **kw)
    N, L = m.node_tree.nodes, m.node_tree.links
    base = N["Principled BSDF"].inputs["Base Color"]
    L.new(K.mix_rgb(N, L, 1.0 - keep, base.links[0].from_socket, color), base)
    if flat_grain:
        mp = next(n for n in N if n.type == "MAPPING")
        xyz, out = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeCombineXYZ")
        L.new(mp.inputs["Vector"].links[0].from_socket, xyz.inputs[0])
        L.new(xyz.outputs[2], out.inputs[0])
        L.new(xyz.outputs[2], out.inputs[1])
        L.new(K.math_node(N, L, "ADD", xyz.outputs[0], xyz.outputs[1]), out.inputs[2])
        L.new(out.outputs[0], mp.inputs["Vector"])
    return m


def per_island(m, low):
    """Give each shingle (each loose piece of a mesh) its own shade, from `low` to 1."""
    N, L = m.node_tree.nodes, m.node_tree.links
    base = N["Principled BSDF"].inputs["Base Color"]
    col = base.links[0].from_socket if base.links else tuple(base.default_value)[:3]
    rnd = N.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
    shade = K.ramp(N, L, rnd, [(0.0, (low, low, low)), (1.0, (1.0, 1.0, 1.0))])
    L.new(K.mix_rgb(N, L, 1.0, col, shade, "MULTIPLY"), base)
    return m


PLASTER = material("plaster", "white_plaster_02", (0.80, 0.73, 0.60), 0.85, keep=0.25, rough=(0.4, 0.55))
WOOD = ("japanese_cedar_planks", (0.66, 0.41, 0.19), 0.6, 1.13)
TIMBER = material("timber", *WOOD, keep=0.5, value=1.2, sat=0.8, rough=(0.5, 0.35))
TIMBER_LEVEL = material("timber_level", *WOOD, keep=0.5, value=1.2, sat=0.8, rough=(0.5, 0.35), flat_grain=True)
# 2 shingle materials, so that the grain runs up the slope on all 4 sides: [north and south, east and west]
SHINGLE = [per_island(material("shingle%d" % k, "japanese_cedar_planks", (0.21, 0.09, 0.048), 0.8, 1.13, keep=0.5, rot=k * math.pi / 2,
                               value=0.5, sat=0.8, tint=(1.0, 0.8, 0.72), rough=(0.4, 0.6)), 0.45) for k in range(2)]
BRONZE = K.principled("bronze", (0.09, 0.055, 0.035), 0.5, 0.5)  # the brief: not very metallic
GLASS = K.glass("glass")
SPACING = 0.8  # screen spacing inside a window, as on the sheet elevation
STONE_BASE = K.principled("footing", (0.09, 0.085, 0.08), 0.8)
SHOJI = K.paper("door_paper", (0.93, 0.89, 0.80), (1.0, 0.66, 0.36), 0.08, 0.6)


def box(name, x0, x1, y0, y1, z0, z1, mat=CLAY):
    """Box in PLAN numbers (x east, y south, origin at the column)."""
    return K.box(name, C + x0, C + x1, C - y1, C - y0, z0, z1, mat)


def ring(name, outer, inner, z0, z1, mat=CLAY):
    """Square frame: 4 boxes between half-widths inner and outer."""
    return [box(name + "N", -outer, outer, -outer, -inner, z0, z1, mat),
            box(name + "S", -outer, outer, inner, outer, z0, z1, mat),
            box(name + "W", -outer, -inner, -inner, inner, z0, z1, mat),
            box(name + "E", inner, outer, -inner, inner, z0, z1, mat)]


def wbox(name, side, o, a, b, d0, d1, z0, z1, mat):
    """Box on an outer wall: a to b along the wall, d0 to d1 inward from its outer face."""
    f0, f1 = (-o + d0, -o + d1) if side in "NW" else (o - d1, o - d0)
    return box(name, a, b, f0, f1, z0, z1, mat) if side in "NS" else box(name, f0, f1, a, b, z0, z1, mat)


def sash(name, side, o, a, b, d0, d1, z0, z1):
    """A timber frame with a glass pane."""
    t, mid = 0.06, (d0 + d1) / 2
    wbox(name, side, o, a, b, d0, d1, z0, z0 + t, TIMBER)
    wbox(name, side, o, a, b, d0, d1, z1 - t, z1, TIMBER)
    wbox(name, side, o, a, a + t, d0, d1, z0 + t, z1 - t, TIMBER)
    wbox(name, side, o, b - t, b, d0, d1, z0 + t, z1 - t, TIMBER)
    wbox("pane", side, o, a + t, b - t, mid - 0.004, mid + 0.004, z0 + t, z1 - t, GLASS)


def window(i, side, a, b, z0, z1):
    o, n = WIDTH[i] / 2, max(2, round((b - a) / SPACING))
    if i == 4:  # sliding doors to the deck: 2 tracks, each pair stacked, so that about half of the opening is clear
        w = (b - a) / n
        for k in range(n):  # 4 leaves or more: stacked at the 2 ends, so that the middle is open to the view
            slot = k - k % 2 if n < 4 else (k // 2 if k < n // 2 else n - 1 - (n - 1 - k) // 2)
            x = a + slot * w
            sash("slider", side, o, x, x + w, 0.05 + 0.06 * (k % 2), 0.09 + 0.06 * (k % 2), z0, z1)
        return
    sash("frame", side, o, a, b, 0.06, 0.14, z0, z1)
    for k in range(1, n):
        x = a + (b - a) * k / n
        wbox("screen", side, o, x - 0.025, x + 0.025, 0.0, 0.06, z0, z1, TIMBER)


def wall_screen(i, side, a, b, z0, z1):
    n = int((b - a) / 0.14)
    for k in range(n):
        x = a + (b - a) * (k + 0.5) / n
        wbox("screen", side, WIDTH[i] / 2, x - 0.025, x + 0.025, -0.035, 0.0, z0, z1, TIMBER)


def floor(i):
    K.STAGE[0] = "floor%d" % (i + 1)
    o, z, top = WIDTH[i] / 2, LEVEL[i], LEVEL[i] + CEIL[i]
    # floor slab: as wide as the floor below (covers the setback), with the stair opening above floor 1
    under = WIDTH[max(i - 1, 0)] / 2
    if i == 0:
        box("slab1", -under, under, -under, under, z - SLAB, z, STONE_BASE)
    else:
        ring("slab%d" % (i + 1), under, CORE[2], z - SLAB, z, TIMBER_LEVEL)

    walls = []
    openings = [(s, c, w, SILL[i][0], SILL[i][1]) for s, c, w in P["WINDOWS"][i]]
    if i == 0:
        s, c, w = P["FRONT_DOOR"]
        openings.append((s, c, w, 0.0, 2.1))
    for side in "NSEW":
        # N and S walls run the full width; E and W walls fit between them
        end = o if side in "NS" else o - WALL
        f0, f1 = (-o, -o + WALL) if side in "NW" else (o - WALL, o)

        def seg(a, b, z0, z1):
            if b - a < 1e-6 or z1 - z0 < 1e-6:
                return
            name = "wall%d%s" % (i + 1, side)
            walls.append(box(name, a, b, f0, f1, z0, z1, PLASTER) if side in "NS" else box(name, f0, f1, a, b, z0, z1, PLASTER))

        at = -end
        for _, c, w, sill, h in sorted((q for q in openings if q[0] == side), key=lambda q: q[1]):
            a, b = c - w / 2, c + w / 2
            assert a >= at - 1e-6 and b <= end + 1e-6, ("openings overlap or leave the wall", i + 1, side, c)
            seg(at, a, z, top)
            if OPTS.get("screens") != "windows" and a - at > 0.2:
                wall_screen(i, side, at, a, z, top)
            if not (i == 0 and [side, c, w] == P["FRONT_DOOR"]):
                window(i, side, a, b, z + sill, z + sill + h)
            seg(a, b, z, z + sill)
            seg(a, b, z + sill + h, top)
            at = b
        seg(at, end, z, top)
        if OPTS.get("screens") != "windows" and end - at > 0.2:
            wall_screen(i, side, at, end, z, top)
    return walls


def roof_surface(name, rings, upturn, n=24):
    """Square roof through rings [(half_width, z), ...] from eave to top; the eave corners lift by `upturn`."""
    bm = bmesh.new()
    lifts = [upturn * (1 - k / (len(rings) - 1)) ** 2 for k in range(len(rings))]
    # 8 rows between 2 rings: with 1 row, the twisted corner faces stand up to 26 mm proud and cut through the shingles
    rows = [tuple(a + (b - a) * j / 8 for a, b in zip((*rings[k], lifts[k]), (*rings[k + 1], lifts[k + 1])))
            for k in range(len(rings) - 1) for j in range(8)] + [(*rings[-1], lifts[-1])]
    for ux, uy in ((1, 0), (0, 1), (-1, 0), (0, -1)):  # four sides
        grid = []
        for h, z, lift in rows:
            row = []
            for j in range(n + 1):
                t = -1 + 2 * j / n
                a, b = h, t * h
                row.append(bm.verts.new((C + a * ux - b * uy, C + a * uy + b * ux, z + lift * abs(t) ** 4)))
            grid.append(row)
        for k in range(len(rows) - 1):
            for j in range(n):
                q = (grid[k][j], grid[k][j + 1], grid[k + 1][j + 1], grid[k + 1][j])
                if len({tuple(round(x, 6) for x in v.co) for v in q}) == 4:
                    bm.faces.new(q)
                else:  # the apex: the last ring has zero width
                    bm.faces.new((grid[k][j], grid[k][j + 1], grid[k + 1][j]))
    o = K._obj(name, bm, [TIMBER])
    mod = o.modifiers.new("thick", "SOLIDIFY")
    mod.thickness, mod.offset = 0.1, 0
    shingles(name, rings, upturn)
    return o


def pieces(name, tops, thick, mat):
    """One mesh of loose slabs. Each slab: 4 top corners (eave left, eave right, upper right, upper left), `thick` deep."""
    bm = bmesh.new()
    for top in tops:
        pts = list(dict.fromkeys(top))
        if len(pts) < 3:
            continue
        n = len(pts)
        v = [bm.verts.new(p) for p in pts] + [bm.verts.new((x, y, z - thick)) for x, y, z in pts]
        bm.faces.new(v[:n])
        bm.faces.new(v[n:][::-1])
        for k in range(n):
            bm.faces.new((v[k], v[k + n], v[(k + 1) % n + n], v[(k + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return K._obj(name, bm, [mat])


def shingles(name, rings, upturn, exposure=0.16, length=0.26):
    """Cedar shingle rows: one mesh per row and side. Also the eave board and the hip caps."""
    along = [0.0]  # distance up the slope at each ring
    for (h0, z0), (h1, z1) in zip(rings, rings[1:]):
        along.append(along[-1] + math.hypot(h1 - h0, z1 - z0))
    lifts = [upturn * (1 - k / (len(rings) - 1)) ** 2 for k in range(len(rings))]

    def at(s):  # half width, height and corner lift at distance s
        k = max(j for j in range(len(rings) - 1) if along[j] <= s + 1e-9)
        t = min(1.0, (s - along[k]) / (along[k + 1] - along[k]))

        def mix(a, b):
            return a + (b - a) * t

        # the underlay is 0.05 thick across its face: more than that measured upright, where the roof is steep
        steep = 0.05 * ((along[k + 1] - along[k]) / abs(rings[k][0] - rings[k + 1][0]) - 1)
        return mix(rings[k][0], rings[k + 1][0]), mix(rings[k][1], rings[k + 1][1]) + steep, mix(lifts[k], lifts[k + 1])

    for side, (ux, uy) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        def pt(s, b, off):  # b = metres across the side from its middle, cut at the hips
            h, z, lift = at(s)
            b = max(-h, min(h, b))
            return (C + h * ux - b * uy, C + h * uy + b * ux, z + off + lift * abs(b / h if h > 1e-6 else 0.0) ** 4)

        def quad(s0, s1, b0, b1, off0, off1):
            return (pt(s0, b0, off0), pt(s0, b1, off0), pt(s1, b1, off1), pt(s1, b0, off1))

        rnd = random.Random("%s %d" % (name, side))
        for r in range(int(math.ceil(along[-1] / exposure))):
            s0, s1 = r * exposure, min(r * exposure + length, along[-1])
            half, row = at(s0)[0], []
            b = -half - rnd.uniform(0.0, 0.15)
            while b < half - 0.004:
                w = rnd.uniform(0.12, 0.24)
                lo = s0 + rnd.uniform(0.0, 0.012)
                a0, a1 = max(b, -half), min(b + w - 0.006, half)
                if a1 - a0 > 0.02 and (lo < s1):
                    row.append(quad(lo, s1, a0, a1, 0.072, 0.056))
                b += w
            if row:
                pieces("shingle", row, 0.012, SHINGLE[1 - side % 2])
        h = rings[0][0]  # eave board: follows the lifted eave
        steps = [-h + 2 * h * j / 24 for j in range(25)]
        pieces("eave_board", [(pt(0.0, b0, 0.05), pt(0.0, b1, 0.05), pt(0.07, b1, 0.05), pt(0.07, b0, 0.05))
                              for b0, b1 in zip(steps, steps[1:])], 0.13, TIMBER_LEVEL)
        caps = []  # half of a hip cap on each end of the side
        for j in range(16):
            s0, s1 = along[-1] * j / 16, along[-1] * (j + 1) / 16
            h0, h1 = at(s0)[0], at(s1)[0]
            for sign in (1, -1):
                caps.append((pt(s0, sign * h0, 0.095), pt(s0, sign * max(h0 - 0.07, 0.0), 0.095),
                             pt(s1, sign * max(h1 - 0.07, 0.0), 0.095), pt(s1, sign * h1, 0.095)))
        pieces("hip", caps, 0.045, SHINGLE[1 - side % 2])


def roofs():
    for i in range(4):
        K.STAGE[0] = "roof%d" % (i + 1)
        eave_z = LEVEL[i] + CEIL[i] - 0.1
        inner = (WIDTH[i] / 2, LEVEL[i + 1] - 0.05) if i == 3 else (WIDTH[i + 1] / 2, LEVEL[i + 1] + 0.35)
        roof_surface("roof%d" % (i + 1), [(WIDTH[i] / 2 + EAVE[i], eave_z), inner], 0.35)
    K.STAGE[0] = "roof5"
    top = LEVEL[4] + CEIL[4]
    box("ceiling5", -WIDTH[4] / 2, WIDTH[4] / 2, -WIDTH[4] / 2, WIDTH[4] / 2, top, top + SLAB, TIMBER_LEVEL)
    roof_surface("roof5", [(WIDTH[4] / 2 + EAVE[4], top - 0.05), (3.6, top + 0.6), (1.4, top + 1.5), (0.0, top + 2.6)], 0.4)
    return top + 2.6


def deck():
    K.STAGE[0] = "deck"
    o, e, z = WIDTH[4] / 2, WIDTH[4] / 2 + DECK, LEVEL[4]
    ring("deck", e, o, z - 0.05, z + 0.12, TIMBER)
    ring("rail", e, e - 0.07, z + 0.93, z + 1.0, TIMBER_LEVEL)
    n = int(round(2 * e / 0.5))
    for k in range(n + 1):
        t = -e + 0.04 + (2 * e - 0.08) * k / n
        for x, y in ((t, -e + 0.04), (t, e - 0.04), (-e + 0.04, t), (e - 0.04, t)):
            box("post", x - 0.025, x + 0.025, y - 0.025, y + 0.025, z + 0.12, z + 0.93, TIMBER)


def partitions(i):
    """The 4 edges of each walled room, with door openings, 2.1 m door heights and the door leaves."""
    K.STAGE[0] = "floor%d" % (i + 1)
    z, top, half, t = LEVEL[i], LEVEL[i] + CEIL[i], WIDTH[i] / 2 - WALL, P["PART"] / 2
    doors = [(kind, c, a, w, swing[0] if swing else 1) for f, kind, c, a, w, *swing in P["DOORS"] if f == i]
    # an opening with no leaf: the shoe cupboard opens from the entry hall
    openings = doors + ([("h", 2.4, -5.9, 3.3, 0)] if i == 0 else [])
    used = set()

    def part(name, kind, c, a, b, z0, z1):
        if b - a > 1e-6:
            if kind == "h":
                box(name, a, b, c - t, c + t, z0, z1, PLASTER)
            else:
                box(name, c - t, c + t, a, b, z0, z1, PLASTER)

    for _, r, walled in P["ROOMS"][i]:
        if not walled:
            continue
        for kind, c, lo, hi in (("h", r[1], r[0], r[2]), ("h", r[3], r[0], r[2]),
                                ("v", r[0], r[1], r[3]), ("v", r[2], r[1], r[3])):
            if abs(abs(c) - half) < 1e-6:  # the outer wall is there; a partition would cover its windows
                continue
            at, end = max(lo - t, -half), min(hi + t, half)
            # a door cuts each partition within 0.12 m of it, so that a double wall gets a double opening
            for n, (dk, dc, da, dw, _) in sorted(enumerate(openings), key=lambda q: q[1][2]):
                if dk == kind and abs(dc - c) <= 0.12 + 1e-6 and da < end and da + dw > at:
                    used.add(n)
                    part("part", kind, c, at, da, z, top)
                    part("part_head", kind, c, max(da, at), min(da + dw, end), z + 2.1, top)
                    at = da + dw
            part("part", kind, c, at, end, z, top)
    assert len(used) == len(openings), ("a door is not on a wall", i + 1, [q for n, q in enumerate(openings) if n not in used])

    for kind, c, a, w, swing in doors:  # leaves stand open at 90 degrees, on the side that the sheet shows
        foot = z + (0.034 if i == 4 and c == 1.6 else 0)  # the 2 tea room leaves start above the tatami and its edging
        # a leaf: paper in a timber lattice. u runs across the leaf's thickness, v from the hinge to the free edge
        def leaf(name, u0, u1, v0, v1, z0, z1, mat):
            if kind == "h":
                box(name, a + u0, a + u1, c + swing * v0, c + swing * v1, z0, z1, mat)
            else:
                box(name, c + v0, c + v1, a + u0, a + u1, z0, z1, mat)

        top_z = z + 2.08
        leaf("door", 0.014, 0.026, 0.0, w, foot, top_z, SHOJI)
        for u0, u1 in ((0.0, 0.014), (0.026, 0.04)):
            for v0 in (0.0, w - 0.06, w / 2 - 0.006):
                leaf("door_lattice", u0, u1, v0, v0 + (0.012 if v0 == w / 2 - 0.006 else 0.06), foot, top_z, TIMBER)
            for zz in (foot, foot + 0.55, foot + 1.05, foot + 1.55, top_z - 0.07):
                leaf("door_lattice", u0, u1, 0.06, w - 0.06, zz, zz + (0.07 if zz in (foot, top_z - 0.07) else 0.012), TIMBER_LEVEL)
    if i == 0:
        box("door_front", -half, -half + 1.2, -0.6, -0.56, z, z + 2.08, TIMBER)
        box("door_step", -2.6, -2.45, -1.9, 2.2, z, z + 0.15, TIMBER_LEVEL)  # edge of the step from the stone entry to timber


def stair(i):
    """The flight from floor i+1 to floor i+2: from the south-east corner, counter-clockwise seen from above.

    Each side has 4 treads of 0.3 m and one 0.9 m corner landing, so 5 risers. 4 sides = 20 risers, 3 sides = 15."""
    K.STAGE[0] = "floor%d" % (i + 1)
    sides = 4 if i < 3 else 3
    riser = (LEVEL[i + 1] - LEVEL[i]) / (5 * sides)
    assert round(riser * 1000) == (155, 165, 175, 180)[i], ("riser", i + 1, riser)
    # the east side, going north (plan y is positive to the south): 4 treads, then the north-east corner
    east = [(0.6, 0.3 - 0.3 * j, 1.5, 0.6 - 0.3 * j) for j in range(4)] + [(0.6, -1.5, 1.5, -0.6)]
    top = LEVEL[i]
    # inner rail of the east flight, beside the well: its foot, its head, and the post in the corner at its foot
    inner = [(0.625, 0.6), (0.625, -0.6), (0.625, 0.625)]

    def post(x, y, z0, z1):
        box("post", x - 0.025, x + 0.025, y - 0.025, y + 0.025, z0, z1, TIMBER)

    for _ in range(sides):
        (ax, ay), (bx, by), (nx, ny) = inner
        # the rail follows the nosing line: 4 risers over 1.2 m. Its centre is 0.965 above, as on the flat rails
        low, high = top + riser + 0.965, top + 5 * riser + 0.965
        K.beam("rail_flight", (C + ax, C - ay, low), (C + bx, C - by, high), 0.05, 0.07, TIMBER_LEVEL)
        post(nx, ny, top, low)  # it also closes the 1 riser step from the rail of the flight before
        for j in range(4):
            t, tread = (j + 0.5) / 4, top + (j + 1) * riser
            post(ax + (bx - ax) * t, ay + (by - ay) * t, tread, tread + riser / 2 + 0.93)
        for x0, y0, x1, y1 in east:
            top += riser
            box("tread", x0 + 0.008, x1 - 0.008, y0 + 0.008, y1 - 0.008, max(top - 0.18, 0.0), top, TIMBER_LEVEL)
        east = [(y0, -x1, y1, -x0) for x0, y0, x1, y1 in east]  # a quarter turn: east goes to north
        inner = [(y, -x) for x, y in inner]
    assert abs(top - LEVEL[i + 1]) < 1e-6, ("the flight does not reach the next floor", i + 1, top)
    assert abs(high - (LEVEL[i + 1] + 0.965)) < 1e-6, ("the flight rail does not meet the floor rail", i + 1, high)


def rails(i):
    """Guard rail on the edges of the slab opening of floor i+1 (floors 2 to 5). The corner where you arrive is open."""
    K.STAGE[0] = "floor%d" % (i + 1)
    z = LEVEL[i]
    if i < 4:  # arrive and leave at the south-east corner
        edges = [(-1.5, -1.55, 1.5, -1.5), (-1.55, -1.5, -1.5, 1.5), (1.5, -1.5, 1.55, 0.6), (-1.5, 1.5, 0.6, 1.55)]
    else:  # floor 5: arrive at the south-west corner; partitions stand on the west and east edges
        # the third edge is the east side of the arrival landing, on the landing so that its posts stand on it
        edges = [(-1.5, -1.55, 1.5, -1.5), (-0.6, 1.5, 1.5, 1.55), (-0.65, 0.6, -0.6, 1.5)]
    for x0, y0, x1, y1 in edges:
        box("rail", x0, x1, y0, y1, z + 0.93, z + 1.0, TIMBER_LEVEL)
        along_x = x1 - x0 > y1 - y0
        length = x1 - x0 if along_x else y1 - y0
        n = int(round(length / 0.5))
        for k in range(n + 1):
            d = (length - 0.05) * k / n
            px, py = (x0 + d, y0) if along_x else (x0, y0 + d)
            box("post", px, px + 0.05, py, py + 0.05, z, z + 0.93, TIMBER)


walls = [floor(i) for i in range(5)]
for i in range(5):
    partitions(i)
    if i < 4:
        stair(i)
    if i > 0:
        rails(i)
apex = roofs()
deck()
K.STAGE[0] = "column"
K.cyl("column", C, C, 0.22, 0.0, apex, TIMBER)
K.STAGE[0] = "spire"
K.cyl("spire", C, C, 0.07, apex, apex + 3.0, BRONZE)
K.cyl("spire_base", C, C, 0.3, apex - 0.12, apex + 0.2, BRONZE, r2=0.12)
for k in range(6):
    z = apex + 0.5 + 0.35 * k
    K.cyl("spire_ring", C, C, 0.45 - 0.04 * k, z, z + 0.07, BRONZE)
K.sphere("finial", C, C, apex + 3.15, 0.15, BRONZE)
interior.build(globals())
SETTING = setting.build(globals())

for o, _ in K.PARTS:
    # a film turns and sorts each part by its origin: meshes written in world numbers get the origin at their middle
    if o.type == "MESH" and o.location.length < 1e-6 and len(o.data.vertices):
        pts = [v.co for v in o.data.vertices]
        mid = Vector([(min(p[a] for p in pts) + max(p[a] for p in pts)) / 2 for a in range(3)])
        o.data.transform(Matrix.Translation(-mid))
        o.location = mid
    o["rest"] = tuple(o.location)  # the textures run on from part to part, so that 2 slats do not look the same

# ---------------------------------------------------------------- check: every floor has its width and level
bpy.context.view_layer.update()
for i, objs in enumerate(walls):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = [min(p[a] for p in pts) for a in range(3)]
    hi = [max(p[a] for p in pts) for a in range(3)]
    got = (hi[0] - lo[0], hi[1] - lo[1], (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2], hi[2])
    want = (WIDTH[i], WIDTH[i], C, C, LEVEL[i], LEVEL[i] + CEIL[i])
    assert all(abs(g - w) < 0.01 for g, w in zip(got, want)), ("floor", i + 1, got, want)
    print("CHECK floor %d: %.2f x %.2f m, z %.2f to %.2f" % (i + 1, got[0], got[1], got[4], got[5]))
print("CHECK parts:", len(K.PARTS))

# ---------------------------------------------------------------- shots and stills
# name: camera position, target, lens, exposure, shift x, shift y
def P_(x, y, z):
    """PLAN position to Blender."""
    return (C + x, C - y, z)


SHOT = {
    "hero": dict(loc=(-8, -40, 9), target=(C, C, 9), lens=43, ev=0.0, shift_x=0.18, shift_y=0.02),  # refs/1_exterior_sunset_v2
    "vista": dict(loc=(C - 52, C - 16, 13.0), target=(C + 8, C - 10, 12.0), lens=32, ev=0.0),  # looks east: house and mountain
    "eave": dict(loc=(-5.2, -7.6, 3.9), target=(0.9, -0.6, 2.9), lens=45, ev=0.0),  # refs/4_roof_detail
    "tea": dict(loc=P_(3.5, 4.55, LEVEL[4] + 1.3), target=P_(3.55, -4.4, LEVEL[4] + 1.05), lens=18, ev=0.6),  # refs/2_tea_room
    "tea_east": dict(loc=P_(1.95, 0.35, LEVEL[4] + 1.2), target=P_(12.0, -0.1, LEVEL[4] + 1.25), lens=22, ev=0.35),
    "living": dict(loc=P_(-0.6, 5.55, LEVEL[2] + 1.7), target=P_(2.2, -2.5, LEVEL[2] + 1.15), lens=17, ev=0.5),  # refs/3
    "floor1": dict(loc=P_(-3.4, 5.6, 1.65), target=P_(3.0, 5.0, 0.5), lens=17, ev=0.9),
    "floor2": dict(loc=P_(2.0, 5.4, LEVEL[1] + 1.65), target=P_(4.3, -1.5, LEVEL[1] + 0.8), lens=19, ev=0.45),
    "floor3": dict(loc=P_(1.9, 4.9, LEVEL[2] + 1.55), target=P_(4.9, -2.4, LEVEL[2] + 0.9), lens=18, ev=0.45),
    "floor4": dict(loc=P_(3.9, 2.8, LEVEL[3] + 1.5), target=P_(2.1, 4.9, LEVEL[3] + 0.7), lens=15, ev=0.45),
    "floor5": dict(loc=P_(3.15, 4.55, LEVEL[4] + 1.3), target=P_(3.75, -4.4, LEVEL[4] + 1.05), lens=18, ev=0.6),
}


def render_all():
    OUT = os.environ.get("BLUEPRINT_OUT", os.path.join(HERE, "out"))
    os.makedirs(OUT, exist_ok=True)
    base_ev = float(OPTS.get("exposure", 0.0))

    def shoot(name, cam, ev=0.0):
        scene.camera = cam
        scene.view_settings.exposure = base_ev + ev
        scene.render.filepath = os.path.join(OUT, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("STILL", scene.render.filepath, flush=True)

    def ortho(name, loc, target, scale, clip_start=0.05, clip_end=1000.0):
        cam = K.camera(name, loc, target, 50)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = scale
        cam.data.clip_start = clip_start
        cam.data.clip_end = clip_end
        shoot(name, cam)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pagoda.blend"))
    wanted = [n for n in SHOTS if n in SHOT]
    if "floors" in SHOTS:
        wanted += ["floor%d" % k for k in range(1, 5)]
    for name in wanted:
        v = SHOT[name]
        shoot(name, K.camera(name, v["loc"], v["target"], v["lens"], shift_x=v.get("shift_x", 0.0), shift_y=v.get("shift_y", 0.0)), v["ev"])
    if "south" in SHOTS:  # camera south of the house looking north, so east is on the right
        # clip to 50..75 m: drops the forest in front of the house and the far mountain behind it, like the sheet's elevation
        ortho("south", (C, C - 60, 10.4), (C, C, 10.4), 41.0, clip_start=50.0, clip_end=75.0)
    if "cuts" in SHOTS:  # one cut per floor, 1.5 m above its level, seen from above with north up
        SETTING["sun"].rotation_euler = (0.4, 0.0, -0.6)  # a high sun: short shadows, which do not look like plan parts
        SETTING["sun"].data.color = (1.0, 0.97, 0.93)
        parts = [o for o, _ in K.PARTS if o.type != "LIGHT"]
        bpy.context.view_layer.update()
        lows = [min((o.matrix_world @ Vector(c)).z for c in o.bound_box) if o.type == "MESH" else o.location.z for o in parts]
        for i in range(5):
            cut = LEVEL[i] + 1.5
            for o, low in zip(parts, lows):  # hide each part above the cut, so that it casts no shadow into the cut
                o.hide_render = low >= cut - 1e-6
            across = WIDTH[i] + (2 * DECK if i == 4 else 0) + 1.0
            # ortho_scale is the width of the 16:9 picture, so scale it to make the floor fill the height
            ortho("floor%d_cut" % (i + 1), (C, C, cut + 40.0), (C, C, 0.0), across * 16 / 9, clip_start=40.0)


if bpy.app.background and not K.FILM:
    render_all()
