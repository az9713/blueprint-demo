"""The pagoda film: it opens on the blueprint sheet, seen straight down, and the camera spirals out while the house
assembles on the floor 1 plan, floor by floor and roof by roof, in white clay with a colour flash per system. Then a
wave runs out from the central column: paper becomes the lake shore, clay becomes cedar, plaster, paper and tatami,
the sky drops to sunset and the lamps light. Then the camera goes in through the garden window and rises through the
5 floors, and ends in the tea room, facing the mountain.

Adapted from houses/courtyard/film.py of Nyxera0x/blueprint (MIT, see LICENSE).

blender -b --factory-startup -P pagoda_blender/film.py -- --res 960x540 --samples 24
    [--step 3] [--from 0 --to 37] [--stills 0,6,13] [--out DIR] [--noblur] [--no-render]
Writes frames f_0001.png ... (resumable: frames on disk are skipped) and pagoda_blender/timeline.json.
"""
import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build.py")
if "--" not in sys.argv:
    sys.argv.append("--")
if "--film" not in sys.argv:
    sys.argv.append("--film")
G = {"__file__": BUILD, "__name__": "pagoda_build"}
exec(compile(open(BUILD, encoding="utf-8").read(), BUILD, "exec"), G)
K = G["K"]
scene, OPTS, C, LEVEL, SHOT = G["scene"], G["OPTS"], G["C"], G["LEVEL"], G["SHOT"]
t_start = time.time()

FPS = 24
T_END = 37.0
NF = int(round(T_END * FPS))
OUTDIR = str(OPTS.get("out", os.path.join(HERE, "out", "film")))
os.makedirs(OUTDIR, exist_ok=True)


def F(t):
    return 1 + int(round(t * FPS))


def T(f):
    return (f - 1) / FPS


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def look(loc, tgt, up=Vector((0, 0, 1))):
    f = (tgt - loc).normalized()
    r = f.cross(up)
    if r.length < 1e-6:
        r = f.cross(Vector((0, 1, 0)))
    r.normalize()
    u = r.cross(f).normalized()
    return Matrix((r, u, -f)).transposed().to_quaternion()


def pchip(keys, t):
    """monotone cubic through the keys: no overshoot, flat at both ends"""
    ts = [k[0] for k in keys]
    vs = [k[1] for k in keys]
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    n = len(ts)
    d = [(vs[j + 1] - vs[j]) / (ts[j + 1] - ts[j]) for j in range(n - 1)]
    m = [0.0] * n
    for j in range(1, n - 1):
        if d[j - 1] * d[j] > 0:
            w1 = 2 * (ts[j + 1] - ts[j]) + (ts[j] - ts[j - 1])
            w2 = (ts[j + 1] - ts[j]) + 2 * (ts[j] - ts[j - 1])
            m[j] = (w1 + w2) / (w1 / d[j - 1] + w2 / d[j])
    i = max(j for j in range(n - 1) if ts[j] <= t)
    h = ts[i + 1] - ts[i]
    s = (t - ts[i]) / h
    h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
    return h00 * vs[i] + h10 * h * m[i] + h01 * vs[i + 1] + h11 * h * m[i + 1]


# ---------------------------------------------------------------- the timeline
T_HOLD = 0.8  # the sheet, still
T_DESC = 3.6  # the spiral down ends
T_ORBIT = 14.6  # the build orbit ends on the hero view
T_WAVE = 14.8
T_LIGHTS = 15.6
T_DIVE = 18.0
FLOOR_T = (21.0, 23.6, 26.2, 29.0, 32.4)  # the camera is on each floor
WINDOWS = {  # stage: (first launch, last launch)
    "column": (1.8, 2.4), "floor1": (1.2, 4.4), "roof1": (3.6, 5.2), "floor2": (4.4, 6.6), "roof2": (5.8, 7.3),
    "floor3": (6.6, 8.8), "roof3": (8.0, 9.5), "floor4": (8.8, 10.8), "roof4": (10.0, 11.3), "floor5": (10.8, 12.3),
    "deck": (11.6, 12.5), "roof5": (12.0, 13.1), "spire": (13.0, 13.4),
}
COLORS = {  # the flash each system lands in (the counter overlay uses the same)
    "floor1": (0.45, 0.55, 0.7), "floor2": (1.0, 0.55, 0.12), "floor3": (1.0, 0.82, 0.18), "floor4": (1.0, 0.36, 0.55),
    "floor5": (0.62, 0.42, 1.0), "roof": (0.2, 0.5, 1.0), "frame": (0.25, 0.85, 0.5),
}
for k in range(1, 6):
    COLORS["roof%d" % k] = COLORS["roof"]
for k in ("column", "deck", "spire"):
    COLORS[k] = COLORS["frame"]
CLAY = (0.78, 0.77, 0.74)
CEN = Vector((C, C, 1.0))

PARTS = [(o, st) for o, st in K.PARTS if o.type != "LIGHT"]
unknown = {st for _, st in PARTS} - set(WINDOWS) - {"site"}
assert not unknown, ("stages without a launch window", unknown)

# ---------------------------------------------------------------- the sheet: the floor 1 plan mapped to the real 14 x 14 m
SHEET = os.path.join(HERE, "..", "pagoda-blueprint.png")
IMW, IMH = 3840, 2160
PX0, PX1, PY0, PY1 = 92.0, 820.0, 196.0, 924.0  # floor 1 outer wall faces (draw_pagoda.py prints them)
SX, SY = 14.0 / (PX1 - PX0), 14.0 / (PY1 - PY0)


def px2w(px, py):
    return (px - PX0) * SX, (PY1 - py) * SY


X0, Y1 = px2w(0, 0)
X1, Y0 = px2w(IMW, IMH)
PHOTO_C = Vector(((X0 + X1) / 2, (Y0 + Y1) / 2, 0.0))
Z_PAPER = 0.004


def sketch_mat():
    m, N, L, b = K.new_mat("sketch")
    tex = N.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(SHEET, check_existing=True)
    uv = N.new("ShaderNodeTexCoord")
    L.new(uv.outputs["UV"], tex.inputs["Vector"])
    L.new(tex.outputs["Color"], b.inputs["Base Color"])
    K.inp(b, "Roughness", 0.95)
    K.inp(b, ["Specular IOR Level", "Specular"], 0.0)
    return m


site_mats = {s.material.name for o, st in PARTS if st == "site" and o.type == "MESH" for s in o.material_slots if s.material}
house_mats = {s.material.name for o, st in PARTS if st != "site" and o.type == "MESH" for s in o.material_slots if s.material}

me = bpy.data.meshes.new("sketch")
me.from_pydata([(X0, Y0, Z_PAPER), (X1, Y0, Z_PAPER), (X1, Y1, Z_PAPER), (X0, Y1, Z_PAPER)], [], [(0, 1, 2, 3)])
uvl = me.uv_layers.new(name="UVMap")
for li, (u, v) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
    uvl.data[li].uv = (u, v)
me.materials.append(sketch_mat())
SK = bpy.data.objects.new("sketch", me)
scene.collection.objects.link(SK)
desk = K.principled("desk", (0.035, 0.06, 0.12), 0.9)
DESK = K.box("desk_ext", PHOTO_C.x - 1500, PHOTO_C.x + 1500, PHOTO_C.y - 1500, PHOTO_C.y + 1500, Z_PAPER - 0.006, Z_PAPER - 0.002, desk, bevel=0)
K.PARTS.pop()  # the desk is not a part
PAPER_OBJS = (SK, DESK)

# ---------------------------------------------------------------- the wave: one node group every material reads
WG = bpy.data.node_groups.new("wave", "ShaderNodeTree")
WG.interface.new_socket("alive", in_out="OUTPUT", socket_type="NodeSocketFloat")
WG.interface.new_socket("edge", in_out="OUTPUT", socket_type="NodeSocketFloat")
gn, gl = WG.nodes, WG.links
g_out = gn.new("NodeGroupOutput")
geo = gn.new("ShaderNodeNewGeometry")
dist = gn.new("ShaderNodeVectorMath")
dist.operation = "DISTANCE"
gl.new(geo.outputs["Position"], dist.inputs[0])
dist.inputs[1].default_value = CEN
R = gn.new("ShaderNodeValue")
R.outputs[0].default_value = -10.0
BAND = gn.new("ShaderNodeValue")
BAND.outputs[0].default_value = 1.6
d_r = K.math_node(gn, gl, "SUBTRACT", R.outputs[0], dist.outputs["Value"])  # > 0 inside
alive = K.math_node(gn, gl, "DIVIDE", d_r, BAND.outputs[0])
alive_c = gn.new("ShaderNodeMapRange")
alive_c.interpolation_type = "SMOOTHERSTEP"
gl.new(alive, alive_c.inputs["Value"])
gl.new(alive_c.outputs[0], g_out.inputs["alive"])
edge = gn.new("ShaderNodeMapRange")
edge.inputs["From Max"].default_value = 0.35
edge.inputs["To Min"].default_value = 1.0
edge.inputs["To Max"].default_value = 0.0
gl.new(K.math_node(gn, gl, "ABSOLUTE", K.math_node(gn, gl, "DIVIDE", d_r, BAND.outputs[0])), edge.inputs["Value"])
gl.new(edge.outputs[0], g_out.inputs["edge"])

WAVE_KEYS = [(T_WAVE, -2.0), (T_WAVE + 0.6, 8.0), (T_WAVE + 1.4, 30.0), (T_WAVE + 2.2, 150.0), (T_WAVE + 3.0, 6000.0)]


def R_at(t):
    ks = WAVE_KEYS
    if t <= ks[0][0]:
        return ks[0][1]
    if t >= ks[-1][0]:
        return ks[-1][1]
    i = max(j for j in range(len(ks) - 1) if ks[j][0] <= t)
    u = (t - ks[i][0]) / (ks[i + 1][0] - ks[i][0])
    a, b = ks[i][1], ks[i + 1][1]
    return a + (b - a) * smoother(u) if i == 0 else a * (b / a) ** u


def reach(dist_m):
    f = F(T_WAVE)
    while R_at(T(f)) < dist_m and f < NF:
        f += 1
    return T(f)


def wrap(m):
    """clay (or nothing) outside the wave, the real material inside; the sheet and the desk the other way round."""
    out = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not out or not out.inputs["Surface"].links:
        return
    src = out.inputs["Surface"].links[0].from_socket
    N, L = m.node_tree.nodes, m.node_tree.links
    g = N.new("ShaderNodeGroup")
    g.node_tree = WG
    mix = N.new("ShaderNodeMixShader")
    L.new(g.outputs["alive"], mix.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent")
    if m.name in ("sketch", "desk"):
        L.new(src, mix.inputs[1])
        L.new(tr.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
        return
    if m.name in site_mats and m.name not in house_mats:
        L.new(tr.outputs[0], mix.inputs[1])
        L.new(src, mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
        return
    clay = N.new("ShaderNodeBsdfPrincipled")
    K.inp(clay, "Roughness", 0.55)
    fl = N.new("ShaderNodeAttribute")
    fl.attribute_type = "OBJECT"
    fl.attribute_name = "flash"
    tn = N.new("ShaderNodeAttribute")
    tn.attribute_type = "OBJECT"
    tn.attribute_name = "tint"
    L.new(K.mix_rgb(N, L, fl.outputs["Fac"], CLAY, tn.outputs["Vector"]), clay.inputs["Base Color"])
    L.new(tn.outputs["Vector"], clay.inputs["Emission Color"])
    L.new(K.math_node(N, L, "MULTIPLY", fl.outputs["Fac"], 1.6), clay.inputs["Emission Strength"])
    L.new(clay.outputs[0], mix.inputs[1])
    L.new(src, mix.inputs[2])
    ed = N.new("ShaderNodeEmission")  # a warm line where the wave passes
    ed.inputs["Color"].default_value = (1.0, 0.62, 0.32, 1)
    L.new(K.math_node(N, L, "MULTIPLY", g.outputs["edge"], 1.5), ed.inputs["Strength"])
    add = N.new("ShaderNodeAddShader")
    L.new(mix.outputs[0], add.inputs[0])
    L.new(ed.outputs[0], add.inputs[1])
    L.new(add.outputs[0], out.inputs["Surface"])


def emission_sockets(m):
    return [n.inputs["Strength"] for n in m.node_tree.nodes
            if n.type == "EMISSION" and not n.inputs["Strength"].is_linked and n.inputs["Strength"].default_value > 0.0]


# lamps' own glow: off while the house is built, on just behind the wave (read before wrap adds its own emission)
GLOWS = [s for m in bpy.data.materials if m.use_nodes and m.name.split(".")[0] in ("shoji", "lantern", "door_paper", "ember", "toro_glow")
         for s in emission_sockets(m)]
for sk in GLOWS:
    e = sk.default_value
    for f, v in ((1, 0.0), (F(T_LIGHTS), 0.0), (F(T_LIGHTS + 0.8), e)):
        sk.default_value = v
        sk.keyframe_insert("default_value", frame=f)

house_and_site = set(house_mats | site_mats | {"sketch", "desk"})
for m in list(bpy.data.materials):
    if m.use_nodes and m.name in house_and_site:
        wrap(m)
for f in range(1, NF + 1):
    if f == 1 or F(T_WAVE - 0.2) <= f <= F(T_WAVE + 3.4) or f == NF:
        R.outputs[0].default_value = R_at(T(f))
        R.outputs[0].keyframe_insert("default_value", frame=f)
for t, v in ((T_WAVE + 1.4, 1.6), (T_WAVE + 2.6, 60.0)):
    BAND.outputs[0].default_value = v
    BAND.outputs[0].keyframe_insert("default_value", frame=F(t))
for o in PAPER_OBJS:  # gone once the wave has passed
    for f, hide in ((1, False), (F(T_WAVE + 3.2), True)):
        o.hide_render = hide
        o.keyframe_insert("hide_render", frame=f)
print("materials wrapped", flush=True)

# ---------------------------------------------------------------- sky and sun: a bright studio while it is built, sunset once alive
WN, WL = scene.world.node_tree.nodes, scene.world.node_tree.links
bg = WN["Background"]
sky_src = bg.inputs["Color"].links[0].from_socket
wmix = WN.new("ShaderNodeMix")
wmix.data_type = "RGBA"
WL.new(sky_src, K.sock(wmix, "B_Color"))
K.sock(wmix, "A_Color").default_value = (0.72, 0.75, 0.82, 1)
WL.new(K.sock(wmix, "Result_Color", out=True), bg.inputs["Color"])
sky_strength = bg.inputs["Strength"].default_value
STUDIO = K.light("studio_sun", "SUN", (0, 0, 60), 2.6, (1.0, 0.96, 0.9), size=0.0)
STUDIO.data.angle = math.radians(4)
STUDIO.rotation_euler = (math.radians(38), 0, math.radians(-35))
K.PARTS.pop()
DAY_SUN = G["DAY_SUN"]
DAY_E = DAY_SUN.data.energy
EV = [(0.0, -0.7), (T_WAVE, -0.7), (T_WAVE + 2.4, 0.05), (T_DIVE, 0.05), (FLOOR_T[0], SHOT["floor1"]["ev"]),
      (FLOOR_T[1], SHOT["floor2"]["ev"]), (FLOOR_T[2], SHOT["floor3"]["ev"]), (FLOOR_T[3], SHOT["floor4"]["ev"]),
      (FLOOR_T[4], SHOT["floor5"]["ev"]), (35.6, SHOT["tea_east"]["ev"])]
for f in range(1, NF + 1, 2):
    t = T(f)
    k = smoother((t - (T_WAVE + 0.2)) / 2.2)
    wmix.inputs[0].default_value = k
    wmix.inputs[0].keyframe_insert("default_value", frame=f)
    bg.inputs["Strength"].default_value = 0.85 + (sky_strength - 0.85) * k
    bg.inputs["Strength"].keyframe_insert("default_value", frame=f)
    STUDIO.data.energy = 2.6 * (1 - smoother((t - T_WAVE) / 1.6))
    STUDIO.data.keyframe_insert("energy", frame=f)
    DAY_SUN.data.energy = DAY_E * smoother((t - T_WAVE) / 1.8)
    DAY_SUN.data.keyframe_insert("energy", frame=f)
    scene.view_settings.exposure = pchip(EV, t)
    scene.view_settings.keyframe_insert("exposure", frame=f)

# ---------------------------------------------------------------- the camera
HERO = SHOT["hero"]
HERO_L, HERO_T = Vector(HERO["loc"]), Vector(HERO["target"])
LENS0 = 200.0
H0 = (X1 - X0) / 2 * LENS0 / 18.0  # the sheet's width fills the frame
h_off = HERO_L - HERO_T
HERO_AZ = math.degrees(math.atan2(h_off.y, h_off.x)) % 360
HERO_D = h_off.length
ORB = {
    "az": [(T_HOLD + 0.5, -90.0), (T_DESC, 20.0), (7.5, 105.0), (11.0, 185.0), (T_ORBIT, HERO_AZ)],
    "el": [(T_HOLD + 0.3, 90.0), (T_DESC, 42.0), (7.5, 30.0), (11.0, 22.0), (T_ORBIT, 0.0)],
    "logd": [(T_HOLD, math.log(H0)), (T_DESC, math.log(40.0)), (7.5, math.log(43.0)), (11.0, math.log(52.0)), (T_ORBIT, math.log(HERO_D))],
    "loglens": [(T_HOLD, math.log(LENS0)), (T_DESC, math.log(32.0)), (11.0, math.log(34.0)), (T_ORBIT, math.log(HERO["lens"]))],
    "tz": [(T_HOLD, 0.0), (T_DESC, 1.5), (7.5, 5.0), (11.0, 8.5), (T_ORBIT, HERO_T.z)],
}


def orbit(t):
    k = smoother((t - T_HOLD) / (T_DESC - T_HOLD))
    tgt = PHOTO_C.lerp(Vector((C, C, 0.0)), k)
    tgt.z = pchip(ORB["tz"], t)
    d, lens = math.exp(pchip(ORB["logd"], t)), math.exp(pchip(ORB["loglens"], t))
    el, az = pchip(ORB["el"], t), pchip(ORB["az"], t)
    if el > 89.95:
        return Vector((tgt.x, tgt.y, tgt.z + d)), Quaternion((1, 0, 0, 0)), lens
    a, e = math.radians(az), math.radians(el)
    loc = tgt + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * d
    up = Vector((0, 1, 0)).lerp(Vector((0, 0, 1)), smoother(clamp((90.0 - el) / 25.0)))  # north-up, then the zenith
    return loc, look(loc, tgt, up), lens


def P_(x, y, z, floor=1):
    return (C + x, C - y, LEVEL[floor - 1] + z)


def S_(name, key):
    return SHOT[name][key]


DRIFT = HERO_L + (HERO_T - HERO_L).normalized() * 4.0
# time, camera, target, lens. Indoors the points stay in clear space; between floors the camera goes straight up.
PATH = [
    (T_ORBIT, HERO_L, HERO_T, HERO["lens"]),
    (T_DIVE, DRIFT, HERO_T, HERO["lens"]),
    (19.2, (C - 2.75, C - 15.0, 2.6), (C - 2.75, C, 2.0), 30),
    (20.1, (C - 2.75, C - 8.2, 1.55), (C - 2.6, C - 2.0, 1.3), 22),
    (21.0, P_(-2.9, 5.6, 1.55), P_(2.0, 5.0, 0.8), 17),
    (22.4, P_(0.9, 5.5, 1.65), P_(5.6, 5.2, 0.8), 18),
    (23.4, P_(1.2, 5.3, 1.65, 2), P_(3.6, 0.4, 0.9, 2), 18),
    (25.0, P_(1.7, 5.0, 1.65, 2), P_(4.3, -1.5, 0.8, 2), 19),
    (26.0, P_(1.6, 5.0, 1.55, 3), P_(4.4, -2.0, 0.9, 3), 18),
    (27.8, P_(2.2, 3.3, 1.5, 3), P_(4.6, -2.4, 0.9, 3), 18),
    (28.8, P_(2.2, 3.3, 1.45, 4), P_(4.9, 4.0, 0.9, 4), 17),
    (30.4, P_(3.7, 2.85, 1.5, 4), P_(2.1, 4.9, 0.7, 4), 16),
    (31.4, P_(3.2, 3.2, 1.3, 5), P_(4.2, -4.4, 1.1, 5), 18),
    (32.6, P_(3.4, 3.4, 1.3, 5), P_(3.6, -4.4, 1.05, 5), 18),
    (33.8, P_(3.1, 1.7, 1.28, 5), P_(6.0, -3.4, 1.15, 5), 19),
    (35.6, S_("tea_east", "loc"), S_("tea_east", "target"), S_("tea_east", "lens")),
    (T_END, Vector(S_("tea_east", "loc")) + Vector((0.25, 0, 0)), S_("tea_east", "target"), S_("tea_east", "lens") + 2),
]


def cam_at(t):
    if t <= T_ORBIT:
        loc, q, lens = orbit(t)
        shift = smoother((t - 11.5) / (T_ORBIT - 11.5))
    else:
        loc = Vector([pchip([(k[0], k[1][a]) for k in PATH], t) for a in range(3)])
        tgt = Vector([pchip([(k[0], k[2][a]) for k in PATH], t) for a in range(3)])
        lens = pchip([(k[0], k[3]) for k in PATH], t)
        q = look(loc, tgt)
        shift = 1 - smoother((t - T_DIVE) / 1.4)
    return loc, q, lens, HERO["shift_x"] * shift, HERO["shift_y"] * shift


cd = bpy.data.cameras.new("film_cam")
cd.sensor_width = 36
cd.clip_start = 0.04
cd.clip_end = 30000
cam = bpy.data.objects.new("film_cam", cd)
scene.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
scene.camera = cam
prev = None
for f in range(1, NF + 1):
    loc, q, lens, sx, sy = cam_at(T(f))
    if prev is not None and prev.dot(q) < 0:
        q = -q
    prev = q
    cam.location, cam.rotation_quaternion, cd.lens, cd.shift_x, cd.shift_y = loc, q, lens, sx, sy
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    for key in ("lens", "shift_x", "shift_y"):
        cd.keyframe_insert(key, frame=f)
print(f"camera: sheet height {H0:.1f} m, hero az {HERO_AZ:.0f}", flush=True)

if OPTS.get("pathcheck"):  # which parts does the camera go through? (every part still stands in its place here)
    bpy.context.view_layer.update()
    dg, hits = bpy.context.evaluated_depsgraph_get(), {}
    for f in range(F(T_DIVE), NF):
        a, b = cam_at(T(f))[0], cam_at(T(f + 1))[0]
        d = b - a
        if d.length < 1e-5:
            continue
        hit, _, _, _, obj, _ = scene.ray_cast(dg, a, d.normalized(), distance=d.length + 0.03)
        if hit and obj.name.split(".")[0] not in ("pane",):
            hits.setdefault(obj.name.split(".")[0], []).append(round(T(f), 2))
    for name, ts in sorted(hits.items(), key=lambda kv: kv[1][0]):
        print("PATH", name, len(ts), ts[:8])

# ---------------------------------------------------------------- the build
rng = random.Random(24)
# bake the modifiers into the meshes: with a modifier on, Cycles treats a flying part as deforming and stores every
# vertex per motion-blur step, which runs the card out of memory
dg = bpy.context.evaluated_depsgraph_get()
n_baked = 0
for o, st in PARTS:
    if o.type == "MESH" and o.modifiers:
        me_new = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        old = o.data
        o.modifiers.clear()
        o.data = me_new
        if old.users == 0:
            bpy.data.meshes.remove(old)
        n_baked += 1
print(f"baked {n_baked} modifiers", flush=True)
groups = {}
for o, st in PARTS:
    o["tint"] = COLORS.get(st, (0.8, 0.8, 0.8))
    o["flash"] = 0.0
    groups.setdefault(st, []).append(o)

ORDER = ("slab", "wall", "gravel", "ita", "tile", "column", "tread", "post", "rail", "part", "door", "frame", "pane",
         "screen", "slider", "furn", "ceil", "beam", "shingle", "eave", "hip", "roof", "deck")


def order_key(o):
    rank = next((k for k, p in enumerate(ORDER) if o.name.startswith(p)), 15)
    return (rank, round(o.location.z * 2), math.atan2(o.location.y - C, o.location.x - C) + rng.uniform(-0.3, 0.3))


def back(u, s=0.9):
    return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


def pop(o, t0, dur, base):
    """scale up from nothing at its base (plants grow, stones appear)"""
    rest_l, rest_s = o.location.copy(), o.scale.copy()
    off = rest_l - base
    o.scale, o.location = (0, 0, 0), base
    for f in [max(1, F(t0) - 1)] + list(range(F(t0), F(t0 + dur) + 1)):
        k = 0.0 if f < F(t0) else back(clamp((T(f) - t0) / dur))
        o.scale = rest_s * k
        o.location = base + off * k
        o.keyframe_insert("scale", frame=f)
        o.keyframe_insert("location", frame=f)
    o.location, o.scale = rest_l, rest_s


def key_flash(o, t_land):
    for f, v in ((1, 0.0), (max(2, F(t_land - 0.25)), 1.0), (F(t_land + 0.05), 1.0), (F(t_land + 0.75), 0.0)):
        o["flash"] = v
        o.keyframe_insert('["flash"]', frame=f)


events = []
t_key = time.time()
for st, objs in groups.items():
    if st == "site":
        continue
    a, b = WINDOWS[st]
    flyers = sorted((o for o in objs if o.type == "MESH"), key=order_key)
    n = len(flyers)
    for i, o in enumerate(flyers):
        ts = a + (b - a) * i / max(1, n - 1) + rng.uniform(-0.05, 0.05)
        dur = (0.4 if max(o.dimensions) < 0.4 else 0.65) + rng.random() * 0.2
        side = Vector((o.location.x - C, o.location.y - C, 0))
        side = side.normalized() if side.length > 0.1 else Vector((1, 0, 0))
        if o.name.startswith(("wall", "screen", "frame", "pane", "slider")):
            off = side * rng.uniform(4, 9) + Vector((0, 0, rng.uniform(1.5, 4)))
        elif o.name == "column":
            off = Vector((0, 0, 22))
        else:
            off = Vector((rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(5, 9)))
        tumble = 0.0 if o.name == "column" else 0.08
        land = ts + dur
        axis = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        spin = axis * tumble * rng.uniform(1.0, 6.0)
        rest_l, rest_r, rest_s = o.location.copy(), o.rotation_euler.copy(), o.scale.copy()
        f0, f1 = F(ts), F(land)
        o.scale, o.location = (0, 0, 0), rest_l + off
        o.keyframe_insert("scale", frame=max(1, f0 - 1))
        o.keyframe_insert("location", frame=max(1, f0 - 1))
        for f in range(f0, f1 + 1):
            u = clamp((T(f) - ts) / dur)
            w = 1 - back(u)
            o.location = rest_l + off * w
            o.rotation_euler = (rest_r.x + spin.x * w, rest_r.y + spin.y * w, rest_r.z + spin.z * w)
            o.scale = rest_s * (0.4 + 0.6 * clamp(u * 3))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
            o.keyframe_insert("scale", frame=f)
        o.location, o.rotation_euler, o.scale = rest_l, rest_r, rest_s
        key_flash(o, land)
        events.append({"t": round(land, 3), "launch": round(ts, 3), "stage": st, "name": o.name.split(".")[0], "size": round(max(o.dimensions), 3)})
    for o in (o for o in objs if o.type != "MESH"):  # indoor plants and rocks grow once the floor is in
        pop(o, b + rng.uniform(0.0, 0.3), 0.6, Vector(o.get("base", tuple(o.location))))
print(f"keyed {len(events)} parts in {time.time() - t_key:.1f} s", flush=True)

n_site = 0
for o in groups.get("site", []):  # plants, rocks and stepping stones grow as the wave reaches them
    if o.type == "EMPTY":
        base = Vector(o.get("base", tuple(o.location)))
        pop(o, reach((base - CEN).length) + rng.uniform(0.0, 0.25), 0.7, base)
        n_site += 1
    elif o.name.startswith("tobiishi"):
        pop(o, reach((o.location - CEN).length), 0.4, o.location - Vector((0, 0, 0.2)))
        n_site += 1
print(f"site pieces timed to the wave: {n_site}", flush=True)

# ---------------------------------------------------------------- lamps: off while it is built, on just behind the wave
light_on = []
for o in [o for o, _ in K.PARTS if o.type == "LIGHT"]:
    t_on = max(T_LIGHTS, reach((o.location - CEN).length) + 0.15) + rng.uniform(0.0, 0.3)
    e = o.data.energy
    for f, v in ((1, 0.0), (F(t_on) - 1, 0.0), (F(t_on + 0.4), e)):
        o.data.energy = v
        o.data.keyframe_insert("energy", frame=f)
    light_on.append(round(t_on, 2))

# ---------------------------------------------------------------- timeline for the sound and the counter
ROWS = [("floor 1  arrival & bath", ["floor1"]), ("floor 2  kitchen & dining", ["floor2"]), ("floor 3  living & library", ["floor3"]),
        ("floor 4  bedrooms", ["floor4"]), ("floor 5  tea room", ["floor5"]), ("cedar roofs", ["roof1", "roof2", "roof3", "roof4", "roof5"]),
        ("column, deck, spire", ["column", "deck", "spire"])]
TL = {"duration": T_END, "fps": FPS,
      "T": {"hold": T_HOLD, "descent": T_DESC, "orbit_end": T_ORBIT, "wave": T_WAVE, "lights": T_LIGHTS, "dive": T_DIVE, "floors": list(FLOOR_T)},
      "rows": [{"label": lab, "stages": sts, "color": COLORS[sts[0]]} for lab, sts in ROWS],
      "parts": sorted(events, key=lambda e: e["t"]),
      "lights": sorted(set(light_on))}
json.dump(TL, open(os.path.join(HERE, "timeline.json"), "w"), indent=0)

# ---------------------------------------------------------------- render
scene.render.fps = FPS
scene.frame_start = F(float(OPTS["from"])) if "from" in OPTS else 1
scene.frame_end = min(NF, F(float(OPTS["to"]))) if "to" in OPTS else NF
scene.frame_step = int(OPTS.get("step", 1))
scene.render.use_motion_blur = not OPTS.get("noblur")
scene.render.motion_blur_shutter = 0.5
scene.render.use_persistent_data = True
scene.cycles.adaptive_threshold = float(OPTS.get("adaptive", 0.03))
scene.render.use_overwrite = bool(OPTS.get("overwrite"))
scene.render.use_placeholder = not OPTS.get("overwrite")
scene.render.filepath = os.path.join(OUTDIR, "f_")
print(f"set up in {time.time() - t_start:.1f} s; frames {scene.frame_start}-{scene.frame_end} step {scene.frame_step}", flush=True)
if OPTS.get("stills"):
    for tt in str(OPTS["stills"]).split(","):
        t0 = time.time()
        scene.frame_set(min(NF, F(float(tt))))
        scene.render.filepath = os.path.join(OUTDIR, f"still_{float(tt):05.2f}.png")
        bpy.ops.render.render(write_still=True)
        print(f"STILL {tt} in {time.time() - t0:.1f} s", flush=True)
elif not OPTS.get("no-render"):
    bpy.ops.render.render(animation=True)
    print(f"rendered in {time.time() - t_start:.1f} s", flush=True)
