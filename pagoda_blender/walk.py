"""The walk film: a visitor stands on the flagstone path west of the house, walks in by the front door and the entry
hall, and looks once around floor 1. Then they walk up the central stair. On each floor
they step off the stair, look once around (and turn back to the stair), and climb on. On floor 5 they end facing east.

blender -b --factory-startup -P pagoda_blender/walk.py -- --res 1280x720 --samples 24
    [--step 3] [--from 0 --to 90] [--stills 5,30] [--out DIR] [--noblur] [--pathcheck --no-render]
Writes frames w_0001.png ... in out/walk (resumable: frames on disk are skipped).
"""
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build.py")
if "--" not in sys.argv:
    sys.argv.append("--")
if "--film" not in sys.argv:
    sys.argv.append("--film")  # build the house, shoot no stills
G = {"__file__": BUILD, "__name__": "pagoda_build"}
exec(compile(open(BUILD, encoding="utf-8").read(), BUILD, "exec"), G)
K = G["K"]
scene, OPTS, C, LEVEL, SHOT = G["scene"], G["OPTS"], G["C"], G["LEVEL"], G["SHOT"]
t_start = time.time()

FPS = 24
EYE = 1.6  # eye height above the floor or the tread
SPEED = 1.3  # m/s along the walk line, on the floor and on the stair
TURN = 25.0  # degrees/s when the visitor looks around (50 was too fast: the user found it dizzying)
UP = 15.0  # degrees the visitor looks up at the house from the path
LENS = 16
OUTDIR = str(OPTS.get("out", os.path.join(HERE, "out", "walk")))
os.makedirs(OUTDIR, exist_ok=True)
bpy.context.view_layer.update()
DG = bpy.context.evaluated_depsgraph_get()


def W(x, y, z):
    """PLAN position (x east, y south, from the column) to Blender."""
    return Vector((C + x, C - y, z))


def ease(u, a=0.2):
    """0..1 with a linear middle: speed ramps up over the first a, down over the last a"""
    u = max(0.0, min(1.0, u))
    v = 1.0 / (1.0 - a)  # cruise speed, so that the area is 1
    if u < a:
        return v * u * u / (2 * a)
    if u > 1 - a:
        return 1.0 - v * (1 - u) ** 2 / (2 * a)
    return v * (u - a / 2)


def ray(a, d, dist):
    hit, _, _, _, obj, _ = scene.ray_cast(DG, a, d, distance=dist)
    return obj.name.split(".")[0] if hit else None


def dirs(n):
    return [Vector((math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), 0.0)) for k in range(n)]


def free(a, b, z0):
    """nothing between a and b (plan, on a floor at z0) at foot, hip and eye height"""
    d = b - a
    return all(ray(Vector((a.x, a.y, z0 + h)), d.normalized(), d.length + 0.3) is None for h in (0.3, 1.0, EYE))


def look_point(floor, landing):
    """the place near the arrival landing with the widest view, 0.45 m clear of everything, in a straight line"""
    z0 = LEVEL[floor - 1]
    L = W(*landing, 0.0)
    best = None
    for gx in range(-8, 9):
        for gy in range(-8, 9):
            x, y = landing[0] + 0.25 * gx, landing[1] + 0.25 * gy
            if abs(x) < 1.55 and abs(y) < 1.55:
                continue  # the stair well
            p = W(x, y, 0.0)
            if not 0.6 <= (p - L).length <= 2.0 or not free(L, p, z0):
                continue
            if any(ray(Vector((p.x, p.y, z0 + h)), d, 0.45) for h in (0.3, 1.0, EYE) for d in dirs(24)):
                continue
            e = Vector((p.x, p.y, z0 + EYE))
            score = 0.0
            for d in dirs(72):
                hit, q, _, _, _, _ = scene.ray_cast(DG, e, d, distance=10.0)
                score += min((q - e).length, 10.0) if hit else 10.0
            if best is None or score > best[0]:
                best = (score, (x, y))
    assert best, ("no clear place to look around on floor", floor)
    print(f"LOOK floor {floor}: plan {best[1]}, mean view {best[0] / 72:.2f} m", flush=True)
    return best[1]


def way(a, b, z0, step=0.25):
    """a short clear route on one floor (plan points): a grid search, then the corners that a straight line can skip"""
    def clear(p):
        q = W(*p, 0.0)
        return not any(ray(Vector((q.x, q.y, z0 + h)), d, 0.35) for h in (0.3, 1.0, EYE) for d in dirs(16))

    def ok(p, q):
        return free(W(*p, 0.0), W(*q, 0.0), z0)

    if ok(a, b):
        return [a, b]
    key = lambda p: (round(p[0] / step), round(p[1] / step))
    prev, todo, goal = {key(a): None}, [a], None
    while todo and goal is None:  # breadth first
        nxt = []
        for p in todo:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                q = (p[0] + dx * step, p[1] + dy * step)
                if key(q) in prev or abs(q[0]) > 6 or abs(q[1]) > 6 or not clear(q) or not ok(p, q):
                    continue
                prev[key(q)] = p
                nxt.append(q)
                if ok(q, b):
                    goal = q
                    break
            if goal:
                break
        todo = nxt
    assert goal, ("no route on the floor", a, b)
    pts, p = [b], goal
    while p is not None:
        pts.append(p)
        p = prev[key(p)]
    pts.reverse()
    out = [pts[0]]  # skip every corner that a straight line can skip
    i = 0
    while i < len(pts) - 1:
        j = len(pts) - 1
        while j > i + 1 and not ok(pts[i], pts[j]):
            j -= 1
        out.append(pts[j])
        i = j
    return out


# ---------------------------------------------------------------- the walk line
SE, NE, NW, SW = (1.05, 1.05), (1.05, -1.05), (-1.05, -1.05), (-1.05, 1.05)


def walk_path(pts):
    """pts: (plan x, plan y, foot z). Corners are rounded (up to 0.45 m). The foot rises over the straight middle of
    each leg and stays level round each corner, so a stair leg climbs over its 4 treads only.
    Returns dense (Blender point at eye height, arc length)."""
    P = [W(x, y, 0.0) for x, y, _ in pts]
    Z = [z for _, _, z in pts]
    n = len(P)
    tl = [0.0] * n  # tangent length at each corner
    for k in range(1, n - 1):
        tl[k] = min(0.45, (P[k] - P[k - 1]).length / 2, (P[k + 1] - P[k]).length / 2)
    out = []

    def add(p, z):
        out.append(Vector((p.x, p.y, z + EYE)))

    for k in range(n - 1):
        a, b = P[k], P[k + 1]
        d = (b - a).normalized()
        s0, s1 = a + d * tl[k], b - d * tl[k + 1]
        m = max(2, int((s1 - s0).length / 0.02))
        for j in range(m):
            u = j / m
            add(s0.lerp(s1, u), Z[k] + (Z[k + 1] - Z[k]) * u)
        if k + 1 < n - 1:  # the corner at P[k+1]: a quadratic Bezier from s1 to the start of the next leg
            c, e = P[k + 1], P[k + 1] + (P[k + 2] - P[k + 1]).normalized() * tl[k + 1]
            for j in range(12):
                u = j / 12
                add(s1 * (1 - u) ** 2 + c * 2 * u * (1 - u) + e * u * u, Z[k + 1])
    add(P[-1], Z[-1])
    # smooth the height over 0.4 m so the climb has no kinks
    zs = [p.z for p in out]
    for i in range(len(out)):
        lo, hi = max(0, i - 10), min(len(out), i + 11)
        out[i].z = sum(zs[lo:hi]) / (hi - lo)
    s = [0.0]
    for i in range(1, len(out)):
        s.append(s[-1] + (out[i] - out[i - 1]).length)
    return out, s


def climb(i):
    """the walk line of the flight from floor i+1, corner to corner, with the foot height at each corner"""
    sides = 4 if i < 3 else 3
    r = (LEVEL[i + 1] - LEVEL[i]) / sides
    ring = [SE, NE, NW, SW, SE][:sides + 1]
    return [(x, y, LEVEL[i] + r * k) for k, (x, y) in enumerate(ring)]


def at(path, s):
    pts, ss = path
    s = max(0.0, min(ss[-1], s))
    lo, hi = 0, len(ss) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ss[mid] <= s:
            lo = mid
        else:
            hi = mid
    u = (s - ss[lo]) / max(1e-9, ss[hi] - ss[lo])
    return pts[lo].lerp(pts[hi], u)


def heading(path, s):
    """yaw (degrees) and pitch along the walk: the line from 0.5 m behind to 0.5 m ahead"""
    a, b = at(path, s - 0.5), at(path, s + 0.5)
    d = b - a
    flat = math.hypot(d.x, d.y)
    yaw = math.degrees(math.atan2(d.y, d.x))
    pitch = 0.5 * math.degrees(math.atan2(d.z, max(flat, 1e-6))) - 5.0  # look half way up the stair slope
    return yaw, pitch


# ---------------------------------------------------------------- the moves
LOOK = {k: look_point(k, SE if k < 5 else SW) for k in range(1, 6)}

moves = []  # ("walk", path, duration) or ("look", eye point, yaw0, turn, duration, pitch) or ("hold", ...)
walks = []
for k in range(1, 5):  # from the look point of floor k, up to the look point of floor k+1
    lx, ly = LOOK[k]
    nx, ny = LOOK[k + 1]
    end = SE if k < 4 else SW
    pts = [(lx, ly, LEVEL[k - 1])] + climb(k - 1) + [(nx, ny, LEVEL[k])]
    walks.append(walk_path(pts))


def walk_move(path):
    return ("walk", path, path[1][-1] / SPEED / (1 - 0.2))  # cruise at SPEED, see ease()


def look_move(eye, yaw0, yaw1, extra=360.0):
    turn = extra + (yaw1 - yaw0) % 360.0  # always to the left, as the stair turns
    return ("look", eye, yaw0, turn, turn / TURN / (1 - 0.2), -5.0)




def ground(x, y):
    """foot height outside: the top of the flagstone or the ground"""
    hit, q, _, _, _, _ = scene.ray_cast(DG, W(x, y, 2.0), Vector((0, 0, -1)), distance=5.0)
    return q.z if hit else LEVEL[0]


# the way in: the flagstone path of setting.py (Blender offsets dx, dy = plan x, -y), the front door (west wall,
# plan y -0.6..0.6), the entry hall, its inner door (x -2.4, y -0.5..0.3), then a clear route to the floor 1 look point
# the tree of setting.py at Blender offset (-14, -1.5) stands on this path and hides the house: leave it out of the walk
gone = [o for o in scene.objects if "tree" in o.name and "base" in o and math.hypot(o["base"][0] - (C - 14), o["base"][1] - (C - 1.5)) < 0.3]
for o in gone:
    o.hide_render = True
print("HIDE", [o.name for o in gone], flush=True)
outside = [(-9.0 - 1.15 * k, 0.3 * k + 0.03 * k * k) for k in (7, 5, 3, 1)] + [(-7.8, 0.0)]
inside = [(-5.6, 0.0), (-3.3, -0.1)] + way((-1.9, -0.1), LOOK[1], LEVEL[0])
print("ROUTE in:", [(round(x, 2), round(y, 2)) for x, y in outside + inside], flush=True)
ENTRY = walk_path([(x, y, ground(x, y)) for x, y in outside] + [(x, y, LEVEL[0]) for x, y in inside])
S_DOOR = sum((W(*b, 0) - W(*a, 0)).length for a, b in zip(outside, outside[1:]))  # path length to the door
y_first = heading(walks[0], 0.0)[0]
y_door = heading(ENTRY, 0.0)[0]
moves.append(("look", ENTRY[0][0], y_door, 0.0, 2.5, -5.0 + UP))  # hold on the house
moves.append(walk_move(ENTRY))
moves.append(look_move(ENTRY[0][-1], heading(ENTRY, ENTRY[1][-1])[0], y_first))
for k, path in enumerate(walks):
    moves.append(walk_move(path))
    y_in = heading(path, path[1][-1])[0]
    eye = path[0][-1]
    if k < 3:
        y_out = heading(walks[k + 1], 0.0)[0]
        moves.append(look_move(eye, y_in, y_out))
    else:  # look around, then walk to the tea room window (the tea_east still) and hold on the mountain
        te = SHOT["tea_east"]
        tx, ty = te["loc"][0] - C, C - te["loc"][1]
        route = way(LOOK[5], (tx, ty), LEVEL[4])
        print("ROUTE floor 5:", [(round(x, 2), round(y, 2)) for x, y in route], flush=True)
        last = walk_path([(x, y, LEVEL[4]) for x, y in route])
        y_last = heading(last, 0.0)[0]
        moves.append(look_move(eye, y_in, y_last))
        moves.append(walk_move(last))
        y_end = heading(last, last[1][-1])[0]
        d = Vector(te["target"]) - Vector(te["loc"])
        y_view = math.degrees(math.atan2(d.y, d.x))
        turn = (y_view - y_end + 180.0) % 360.0 - 180.0  # the short way round
        moves.append(("look", last[0][-1], y_end, turn, max(1.2, abs(turn) / TURN / 0.8), -5.0))
        moves.append(("look", last[0][-1], y_view, 0.0, 3.0, -5.0))  # hold on the view east
T_END = sum(m[-2] if m[0] == "look" else m[2] for m in moves)
NF = int(round(T_END * FPS))


def state(t):
    """camera point, yaw, pitch at time t"""
    for m in moves:
        dur = m[-2] if m[0] == "look" else m[2]
        if t <= dur or m is moves[-1]:
            u = t / dur
            if m[0] == "walk":
                path = m[1]
                s = ease(u) * path[1][-1]
                yaw, pitch = heading(path, s)
                if path is ENTRY:  # lower the eyes from the house to the door
                    k = min(1.0, s / S_DOOR)
                    pitch += UP * (1 - k * k * (3 - 2 * k))
                return at(path, s), yaw, pitch
            _, eye, yaw0, turn, _, pitch = m
            return eye, yaw0 + turn * ease(u), pitch
        t -= dur


def quat(yaw, pitch):
    f = Vector((math.cos(math.radians(pitch)) * math.cos(math.radians(yaw)),
                math.cos(math.radians(pitch)) * math.sin(math.radians(yaw)), math.sin(math.radians(pitch))))
    r = f.cross(Vector((0, 0, 1))).normalized()
    u = r.cross(f).normalized()
    return Matrix((r, u, -f)).transposed().to_quaternion()


EV = [(LEVEL[k] + EYE, SHOT["floor%d" % (k + 1)]["ev"]) for k in range(5)]
EV_OUT = SHOT["hero"]["ev"]


def ev_at(z):
    if z <= EV[0][0]:
        return EV[0][1]
    for (z0, e0), (z1, e1) in zip(EV, EV[1:]):
        if z <= z1:
            return e0 + (e1 - e0) * (z - z0) / (z1 - z0)
    return EV[-1][1]


cd = bpy.data.cameras.new("walk_cam")
cd.sensor_width = 36
cd.lens = LENS
cd.clip_start = 0.04
cd.clip_end = 30000
cam = bpy.data.objects.new("walk_cam", cd)
scene.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
scene.camera = cam
prev = None
for f in range(1, NF + 1):
    p, yaw, pitch = state((f - 1) / FPS)
    q = quat(yaw, pitch)
    if prev is not None and prev.dot(q) < 0:
        q = -q
    prev = q
    cam.location, cam.rotation_quaternion = p, q
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    k = max(0.0, min(1.0, (C - p.x - 6.0) / 2.0))  # outside the west wall (plan x < -7): the exterior exposure
    scene.view_settings.exposure = ev_at(p.z) * (1 - k) + EV_OUT * k
    scene.view_settings.keyframe_insert("exposure", frame=f)
t0 = 0.0
for m in moves:
    dur = m[-2] if m[0] == "look" else m[2]
    print(f"MOVE {m[0]} {t0:.1f} to {t0 + dur:.1f} s", flush=True)
    t0 += dur
print(f"WALK {T_END:.1f} s, {NF} frames", flush=True)

if OPTS.get("pathcheck"):  # does the camera go through a part, or come within 0.15 m of one?
    hits = {}
    for f in range(1, NF):
        a, b = state((f - 1) / FPS)[0], state(f / FPS)[0]
        d = b - a
        if d.length > 1e-5:
            name = ray(a, d.normalized(), d.length)
            if name:
                hits.setdefault("through " + name, []).append(round((f - 1) / FPS, 2))
        if f % 4 == 0:
            for v in dirs(8) + [Vector((0, 0, 1)), Vector((0, 0, -1))]:
                name = ray(a, v, 0.15)
                if name:
                    hits.setdefault("near " + name, []).append(round((f - 1) / FPS, 2))
                    break
    for name, ts in sorted(hits.items(), key=lambda kv: kv[1][0]):
        print("PATH", name, len(ts), ts[:8], flush=True)
    print("PATH done,", len(hits), "kinds", flush=True)

# ---------------------------------------------------------------- render
scene.render.fps = FPS
scene.frame_start = int(round(float(OPTS["from"]) * FPS)) + 1 if "from" in OPTS else 1
scene.frame_end = min(NF, int(round(float(OPTS["to"]) * FPS)) + 1) if "to" in OPTS else NF
scene.frame_step = int(OPTS.get("step", 1))
scene.render.use_motion_blur = not OPTS.get("noblur")
scene.render.motion_blur_shutter = 0.25  # half the film's shutter keeps the looks sharp
scene.render.use_persistent_data = True
scene.cycles.adaptive_threshold = float(OPTS.get("adaptive", 0.03))
scene.render.use_overwrite = bool(OPTS.get("overwrite"))
scene.render.use_placeholder = not OPTS.get("overwrite")
scene.render.filepath = os.path.join(OUTDIR, "w_")
print(f"set up in {time.time() - t_start:.1f} s; frames {scene.frame_start}-{scene.frame_end} step {scene.frame_step}", flush=True)
if OPTS.get("stills"):
    for tt in str(OPTS["stills"]).split(","):
        t0 = time.time()
        scene.frame_set(min(NF, int(round(float(tt) * FPS)) + 1))
        scene.render.filepath = os.path.join(OUTDIR, f"still_{float(tt):05.1f}.png")
        bpy.ops.render.render(write_still=True)
        print(f"STILL {tt} in {time.time() - t0:.1f} s", flush=True)
elif not OPTS.get("no-render"):
    bpy.ops.render.render(animation=True)
    print(f"rendered in {time.time() - t_start:.1f} s", flush=True)
