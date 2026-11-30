"""Watch the build in the Blender window.

blender --factory-startup -P pagoda_blender/watch.py
Runs build.py again each time build.py or pagoda.json changes, and shows the new parts a few at a time.
The 5 floors lie side by side as on the sheet, without the parts above 1.5 m. Roofs are hidden. Nothing is saved.
"""
import os
import sys
import traceback

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build.py")
FILES = [BUILD, os.path.join(HERE, "pagoda.json")]
PLACE = [(0, 0), (17.6, 0), (35.2, 0), (0, -20.8), (17.6, -20.8)]  # metres, the plan positions on the sheet
COLOURS = {"part": (0.85, 0.45, 0.15, 1), "door": (0.1, 0.6, 0.55, 1), "tread": (0.9, 0.75, 0.2, 1),
           "rail": (0.35, 0.2, 0.1, 1), "post": (0.35, 0.2, 0.1, 1), "furn": (0.35, 0.6, 0.3, 1),
           "column": (0.35, 0.2, 0.1, 1), "ita": (0.8, 0.7, 0.55, 1), "ceil": (0.8, 0.7, 0.55, 1)}
seen, queue, stamp = set(), [], [None]


def build():
    sys.modules.pop("bkit", None)  # a fresh part list for each build
    ns = {"__file__": BUILD, "__name__": "pagoda_build"}
    exec(compile(open(BUILD, encoding="utf-8").read(), BUILD, "exec"), ns)
    K, LEVEL, CEIL, C = ns["K"], ns["LEVEL"], ns["CEIL"], ns["C"]
    for i in range(5):  # the real column is one 18 m part; show a short piece on each floor
        K.STAGE[0] = "floor%d" % (i + 1)
        K.cyl("column", C, C, 0.22, LEVEL[i], LEVEL[i] + CEIL[i], ns["CLAY"])
    bpy.context.view_layer.update()
    now = set()
    for o, stage in K.PARTS:
        if o.type != "MESH":  # lamps and plant instances: nothing to colour
            o.hide_viewport = True
            continue
        kind = o.name.split(".")[0]
        i = 4 if stage == "deck" else int(stage[-1]) - 1 if stage.startswith("floor") else None
        low = min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
        if i is None or low >= LEVEL[i] + 1.5:
            o.hide_viewport = True
            continue
        key = (stage, kind, tuple(round(v, 3) for v in o.location), tuple(round(v, 3) for v in o.data.vertices[0].co))
        now.add(key)
        o.location += Vector((PLACE[i][0], PLACE[i][1], -LEVEL[i]))
        o.color = next((c for k, c in COLOURS.items() if kind.startswith(k)), (0.72, 0.72, 0.72, 1))
        if key not in seen:
            o.hide_viewport = True
            queue.append(o)
    first = not seen
    seen.clear()
    seen.update(now)
    for area in bpy.context.window_manager.windows[0].screen.areas:
        if area.type != "VIEW_3D":
            continue
        space = area.spaces.active
        space.shading.type, space.shading.color_type, space.shading.show_cavity = "SOLID", "OBJECT", True
        if first:  # later builds keep the view that the user chose
            view = space.region_3d
            view.view_perspective = "ORTHO"
            view.view_location = (C + 17.6, C - 10.4, 0)
            view.view_distance = 62
            view.view_rotation = Euler((0.5, 0, 0)).to_quaternion()
    print("WATCH built %d visible parts, %d new" % (len(now), len(queue)), flush=True)


def tick():
    if queue:
        for o in queue[:2]:
            o.hide_viewport = False
        del queue[:2]
        return 0.08
    new = [os.path.getmtime(f) for f in FILES]
    if new != stamp[0]:
        stamp[0] = new
        try:
            build()
        except Exception:
            traceback.print_exc()
            print("WATCH build failed", flush=True)
    return 0.5


bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(tick, first_interval=1.5, persistent=True)
