"""The pagoda's setting: a sunset sky, a low sun in the west, the lake shore, greenery and a snow-capped mountain due east.

build.py calls build(its globals). World numbers: X = east, Y = north, the column at (7, 7). The mountain is due east
of the column, so every floor sees it. Trees stay low or absent on the east side.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise

SUN_DIR = Vector((-0.90, -0.43, 0.17)).normalized()  # towards the sun: west-south-west, about 10 degrees up
WATER_Z = -1.3
MOUNTAIN = (2600.0, 0.0, 640.0, 1900.0)  # distance east, offset north, height, base radius


def smooth01(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def build(ns):
    K, C, scene, OPTS, material = ns["K"], ns["C"], ns["scene"], ns["OPTS"], ns["material"]
    rnd = random.Random(5)
    K.STAGE[0] = "site"

    # ------------------------------------------------------------ sky
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    N, L = world.node_tree.nodes, world.node_tree.links
    tc = N.new("ShaderNodeTexCoord")
    vec = tc.outputs["Generated"]
    xyz = N.new("ShaderNodeSeparateXYZ")
    L.new(vec, xyz.inputs[0])
    up = K.math_node(N, L, "MAXIMUM", xyz.outputs[2], 0.0)
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L.new(vec, dot.inputs[0])
    dot.inputs[1].default_value = Vector((SUN_DIR.x, SUN_DIR.y, 0)).normalized()
    west = K.math_node(N, L, "MULTIPLY_ADD", dot.outputs["Value"], 0.5, 0.5)
    warm = K.ramp(N, L, up, [(0.0, (1.0, 0.42, 0.16)), (0.07, (1.0, 0.50, 0.26)), (0.2, (0.88, 0.52, 0.46)),
                             (0.45, (0.38, 0.40, 0.66)), (1.0, (0.10, 0.17, 0.42))])
    cool = K.ramp(N, L, up, [(0.0, (0.62, 0.40, 0.52)), (0.07, (0.86, 0.46, 0.48)), (0.2, (0.62, 0.48, 0.66)),
                             (0.45, (0.32, 0.38, 0.66)), (1.0, (0.10, 0.17, 0.42))])
    sky = K.mix_rgb(N, L, west, cool, warm)
    mp = N.new("ShaderNodeMapping")  # long low clouds: noise stretched flat
    mp.inputs["Scale"].default_value = (1.2, 1.2, 9.0)
    L.new(vec, mp.inputs["Vector"])
    cl = K.noise_tex(N, L, mp.outputs["Vector"], 2.2, 7.0, 0.62)
    cover = K.ramp(N, L, cl, [(0.0, (0, 0, 0)), (0.52, (0, 0, 0)), (0.70, (1, 1, 1)), (1.0, (1, 1, 1))])
    band = K.ramp(N, L, up, [(0.0, (0, 0, 0)), (0.05, (0.3, 0.3, 0.3)), (0.16, (1, 1, 1)), (0.4, (0.35, 0.35, 0.35)), (0.7, (0, 0, 0))])
    amount = K.math_node(N, L, "MULTIPLY", K.math_node(N, L, "MULTIPLY", cover, band), 0.75)
    sky = K.mix_rgb(N, L, amount, sky, (1.0, 0.44, 0.40))
    halo = K.math_node(N, L, "POWER", K.math_node(N, L, "MAXIMUM", dot.outputs["Value"], 0.0), 24.0)
    low = K.ramp(N, L, up, [(0.0, (1, 1, 1)), (0.35, (0, 0, 0)), (1.0, (0, 0, 0))])
    sky = K.mix_rgb(N, L, K.math_node(N, L, "MULTIPLY", halo, low), sky, (2.2, 1.15, 0.45))
    below = K.ramp(N, L, K.math_node(N, L, "MULTIPLY_ADD", xyz.outputs[2], -4.0, 0.0), [(0.0, (0, 0, 0)), (1.0, (1, 1, 1))])
    sky = K.mix_rgb(N, L, below, sky, (0.16, 0.12, 0.11))
    bg = N["Background"]
    L.new(sky, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = float(OPTS.get("sky", 0.95))
    scene.world = world

    sun = K.light("sunset_sun", "SUN", (C, C, 60), float(OPTS.get("sun", 4.2)), (1.0, 0.55, 0.28), size=0.0)
    sun.data.angle = math.radians(1.5)
    sun.rotation_euler = SUN_DIR.to_track_quat("Z", "Y").to_euler()
    K.PARTS.pop()  # not a part of the house

    # ------------------------------------------------------------ materials
    def haze(name, color, mist, k, rough=1.0):
        """A far surface: its own colour mixed with the colour of the air."""
        m = K.principled(name, color, rough)
        N, L = m.node_tree.nodes, m.node_tree.links
        out = N["Material Output"]
        air = N.new("ShaderNodeEmission")
        air.inputs["Color"].default_value = (*mist, 1)
        mix = N.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = k
        L.new(N["Principled BSDF"].outputs[0], mix.inputs[1])
        L.new(air.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
        return m

    GROUND = material("site_ground", "forest_leaves_02", (0.055, 0.085, 0.022), 0.95, 3.0, keep=0.45, value=0.8, sat=0.9,
                      tint=(0.75, 0.95, 0.5), rough=(0.3, 0.7))
    PATH = material("site_gravel", "leaf_scattered_gravel", (0.30, 0.26, 0.20), 0.9, 1.8, keep=0.4, rough=(0.3, 0.6))
    FLAG = material("flagstone", "japanese_stone_wall", (0.17, 0.16, 0.14), 0.7, 1.9, keep=0.5, value=0.8, sat=0.3, rough=(0.4, 0.4))
    water = K.principled("lake", (0.035, 0.045, 0.06), 0.06, 0.0)
    N, L = water.node_tree.nodes, water.node_tree.links
    geo = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 0.45, 1.0)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    K.bump_into(N, L, N["Principled BSDF"], K.noise_tex(N, L, mp.outputs["Vector"], 0.9, 3.0, 0.55), 0.12, 0.25)
    K.inp(N["Principled BSDF"], "IOR", 1.6)
    FOREST = [haze("forest_%d" % k, (0.018 + 0.008 * k, 0.045 + 0.012 * k, 0.018), (0.20, 0.17, 0.26), 0.03 + 0.1 * k) for k in range(3)]
    HILLS = [haze("hill_%d" % k, (0.030, 0.055, 0.045), (0.30, 0.22, 0.36), 0.22 + 0.2 * k) for k in range(2)]

    # ------------------------------------------------------------ the land: a flat shelf for the house, a shore to the east
    def land_z(x, y):
        dx, dy = x - C, y - C
        r = math.hypot(dx, dy)
        n = noise.noise(Vector((x * 0.035, y * 0.035, 0.3)))
        z = -0.09 + (n * 1.1 + noise.noise(Vector((x * 0.11, y * 0.11, 2.0))) * 0.35) * smooth01((r - 12) / 14)
        z += 9.0 * smooth01((-dx - 45) / 160) * (0.7 + 0.6 * max(0.0, noise.noise(Vector((x * 0.012, y * 0.012, 5.0))) + 0.4))
        shore = 15.0 + 7.0 * noise.noise(Vector((y * 0.045, 0.7, 0.0))) + 0.0015 * dy * dy * (abs(dy) < 90) + 12.0 * (abs(dy) >= 90)
        k = smooth01((dx - shore + 3.0) / 6.0)
        return z * (1 - k) + (WATER_Z - 1.2) * k

    def axis(lo, hi):
        """Grid lines: 1 m apart near the house, wider with distance."""
        out, v = [], C
        while v < hi:
            out.append(v)
            v += max(1.0, abs(v - C) * 0.07)
        v = C
        while v > lo:
            v -= max(1.0, abs(v - C) * 0.07)
            out.insert(0, v)
        return out + [hi]

    def grid(name, xs, ys, zf, mat, smooth=True):
        bm = bmesh.new()
        v = [[bm.verts.new((x, y, zf(x, y))) for y in ys] for x in xs]
        for a in range(len(xs) - 1):
            for b in range(len(ys) - 1):
                bm.faces.new((v[a][b], v[a + 1][b], v[a + 1][b + 1], v[a][b + 1]))
        for f in bm.faces:
            f.smooth = smooth
        return K._obj(name, bm, [mat])

    grid("land", axis(C - 700, C + 70), axis(C - 700, C + 700), land_z, GROUND)
    grid("lake", [C + 6, C + 4200], [C - 3000, C + 3000], lambda x, y: WATER_Z, water, smooth=False)
    grid("lake_bed", [C - 800, C + 4200], [C - 3000, C + 3000], lambda x, y: WATER_Z - 1.6, GROUND)

    # a gravel apron round the house and flagstones to the front door (west) and round to the shore
    def apron(name, x0, x1, y0, y1):
        return K.box(name, x0, x1, y0, y1, -0.14, -0.055, PATH)

    apron("apron", C - 8.2, C + 8.2, C - 8.2, C - 7.0)
    apron("apron", C - 8.2, C + 8.2, C + 7.0, C + 8.2)
    apron("apron", C - 8.2, C - 7.0, C - 7.0, C + 7.0)
    apron("apron", C + 7.0, C + 8.2, C - 7.0, C + 7.0)
    path = [(-9.0 - 1.15 * k, -0.3 * k - 0.1 * k * k * 0.3) for k in range(14)]
    path += [(-8.6 + 1.2 * k, -9.4 - 0.25 * math.sin(k * 0.8)) for k in range(18)]
    for k, (dx, dy) in enumerate(path):
        o = K.cyl("tobiishi", C + dx + rnd.uniform(-0.15, 0.15), C + dy, rnd.uniform(0.36, 0.52),
                  land_z(C + dx, C + dy) - 0.08, land_z(C + dx, C + dy) + 0.045, FLAG, verts=9)
        o.rotation_euler = (0, 0, rnd.uniform(0, 3))

    # ------------------------------------------------------------ rocks, shrubs and trees
    plants = not OPTS.get("noplants")

    def put(mid, x, y, height, variant=True, sink=0.05, hook=None):
        if mid not in K.ASSETS or not plants:
            return
        f = K.place_variant if variant else K.place
        f(mid, x, y, max(land_z(x, y), WATER_Z) - sink, yaw=rnd.uniform(0, 360), height=height, hook=hook)

    for k in range(60):  # rocks along the near shore
        dy = -55 + k * 1.9 + rnd.uniform(-0.6, 0.6)
        x = C + 9.0
        while x < C + 45 and land_z(x, C + dy) > WATER_Z + 0.15:
            x += 0.5
        put(rnd.choice(("rock_07", "rock_09")), x + rnd.uniform(-0.6, 0.5), C + dy, rnd.uniform(0.25, 0.9), variant=False, sink=0.12)
    for k in range(150):  # ferns and shrubs
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(9.8, 30)
        x, y = C + r * math.cos(a), C + r * math.sin(a)
        if land_z(x, y) < WATER_Z + 0.25 or any(math.hypot(x - C - px, y - C - py) < 1.1 for px, py in path):
            continue
        if rnd.random() < 0.65:
            put("fern_02", x, y, rnd.uniform(0.25, 0.6))
        else:
            east = x > C + 4
            put(rnd.choice(("shrub_01", "shrub_02")), x, y, rnd.uniform(0.4, 0.7 if east else 1.5))
    # a few trees frame the house from the west, north and south-west; none on the east side
    for dx, dy, h in ((-17, -4, 8.5), (-15, 9, 7.0), (-22, 18, 10.0), (-12, 19, 6.5), (-3, 23, 8.0), (9, 21, 6.0), (-26, -14, 9.0),
                      (-19, -23, 7.5), (-33, 4, 11.0), (-13, -17, 4.5), (-13.5, -9, 8.0), (-14, -1.5, 6.5), (4, 31, 9.5), (-36, 28, 12.0)):
        put("tree_small_02", C + dx, C + dy, h, variant=False, sink=0.1)

    # stone lanterns by the path
    glow = K.emissive("toro_glow", (1.0, 0.55, 0.2), 6.0)
    for dx, dy in ((-10.2, -3.2), (-9.2, 4.0), (7.9, -9.9), (11.0, -6.0)):
        z = land_z(C + dx, C + dy)
        K.cyl("toro", C + dx, C + dy, 0.2, z - 0.1, z + 0.12, FLAG, verts=6)
        K.cyl("toro", C + dx, C + dy, 0.07, z + 0.12, z + 0.62, FLAG, verts=6)
        K.cyl("toro", C + dx, C + dy, 0.19, z + 0.62, z + 0.68, FLAG, verts=6)
        K.box("toro_light", C + dx - 0.1, C + dx + 0.1, C + dy - 0.1, C + dy + 0.1, z + 0.68, z + 0.9, glow)
        K.cyl("toro", C + dx, C + dy, 0.3, z + 0.9, z + 1.04, FLAG, verts=6, r2=0.06)
        K.light("toro_lamp", "POINT", (C + dx, C + dy - 0.17, z + 0.8), 6.0, (1.0, 0.55, 0.22), size=0.08)

    # ------------------------------------------------------------ the far forest: simple conifers, one mesh per shade
    def conifers(name, spots, mat):
        bm = bmesh.new()
        for x, y, z, h in spots:
            r = h * rnd.uniform(0.22, 0.34)
            ring = [bm.verts.new((x + r * math.cos(a * math.pi / 3), y + r * math.sin(a * math.pi / 3), z + h * 0.08)) for a in range(6)]
            tip = bm.verts.new((x + rnd.uniform(-0.2, 0.2), y + rnd.uniform(-0.2, 0.2), z + h))
            for a in range(6):
                bm.faces.new((ring[a], ring[(a + 1) % 6], tip))
        return K._obj(name, bm, [mat])

    for shade, (r0, r1, count) in enumerate(((42, 110, 700), (110, 260, 1400), (260, 650, 2200))):
        spots = []
        while len(spots) < count:
            a, r = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.uniform(r0 * r0, r1 * r1))
            x, y = C + r * math.cos(a), C + r * math.sin(a)
            z = land_z(x, y) if x < C + 70 else WATER_Z - 3
            if z < WATER_Z + 0.2:
                if rnd.random() < 0.001:
                    break
                continue
            spots.append((x, y, z - 0.3, rnd.uniform(3.0, 7.5)))
        conifers("forest", spots, FOREST[shade])

    # ------------------------------------------------------------ the far shore: wooded ridges under the mountain
    def ridge(name, dist, width, height, mat, seed, a0, a1, steps=160):
        bm = bmesh.new()
        prev = None
        for k in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * k / steps)
            n = noise.fractal(Vector((a * 10.0, seed, 0.0)), 1.1, 2.0, 5)
            edge = smooth01(min(k, steps - k) / (steps * 0.12))
            h = height * max(0.1, 0.65 + 0.55 * n) * edge
            cs, sn = math.cos(a), math.sin(a)
            row = [bm.verts.new((C + (dist + d) * cs, C + (dist + d) * sn, WATER_Z + z - 0.5))
                   for d, z in ((-width, 0.0), (-width * 0.45, h * 0.55), (0.0, h), (width, 0.0))]
            if prev:
                for j in range(3):
                    f = bm.faces.new((prev[j], row[j], row[j + 1], prev[j + 1]))
                    f.smooth = True
            prev = row
        return K._obj(name, bm, [mat])

    ridge("hills_far_shore", 900, 130, 44, HILLS[0], 1.0, -75, 75)
    ridge("hills_behind", 1500, 220, 88, HILLS[1], 4.0, -85, 85)
    ridge("hills_north", 800, 180, 90, HILLS[0], 7.0, 65, 180)
    ridge("hills_south", 800, 180, 80, HILLS[0], 9.0, 180, 292)

    # ------------------------------------------------------------ the mountain
    md, mn_, mh, mr = MOUNTAIN
    snow = K.principled("mountain", (0.8, 0.8, 0.84), 0.75)
    N, L = snow.node_tree.nodes, snow.node_tree.links
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])
    streaks = K.noise_tex(N, L, geo.outputs["Position"], 0.012, 6.0, 0.65)
    h = K.math_node(N, L, "MULTIPLY_ADD", streaks, mh * 0.55, sep.outputs[2])
    line = N.new("ShaderNodeMapRange")
    line.inputs["From Min"].default_value = mh * 0.83
    line.inputs["From Max"].default_value = mh * 0.90
    L.new(h, line.inputs["Value"])
    col = K.mix_rgb(N, L, line.outputs[0], (0.045, 0.048, 0.085), (0.85, 0.80, 0.82))
    b = N["Principled BSDF"]
    L.new(col, b.inputs["Base Color"])
    # alpenglow and the air in front of it
    L.new(K.mix_rgb(N, L, line.outputs[0], (0.20, 0.14, 0.30), (1.0, 0.33, 0.34)), b.inputs["Emission Color"])
    L.new(K.math_node(N, L, "MULTIPLY_ADD", line.outputs[0], 0.12, 0.30), b.inputs["Emission Strength"])

    def peak(name):
        bm = bmesh.new()
        around, rings = 144, 40
        prev = None
        for j in range(rings + 1):
            t = j / rings  # 0 at the foot, 1 at the crater rim
            r = mr * (1 - t) + mr * 0.06 * t
            z = mh * (0.30 * t + 0.70 * t ** 2.6)
            row = []
            for k in range(around):
                a = 2 * math.pi * k / around
                gully = noise.fractal(Vector((math.cos(a) * 9, math.sin(a) * 9, t * 3)), 1.0, 2.0, 4)
                rr = r * (1 + 0.055 * gully)
                zz = z + mh * 0.02 * noise.noise(Vector((math.cos(a) * 14, math.sin(a) * 14, t * 11))) * (0.4 + t)
                row.append(bm.verts.new((C + md + rr * math.cos(a), C + mn_ + rr * math.sin(a), WATER_Z + zz - 3)))
            if prev:
                for k in range(around):
                    f = bm.faces.new((prev[k], prev[(k + 1) % around], row[(k + 1) % around], row[k]))
                    f.smooth = True
            prev = row
        bm.faces.new(prev)
        return K._obj(name, bm, [snow])

    peak("mountain_peak")
    ns["DAY_SUN"] = sun
    return {"sun": sun, "world": world}
