"""Action sounds for the pagoda film (film.py). Every time comes from timeline.json, written off the film's own clock.

Paper under the sheet; a stone knock per wall and slab; a hollow wooden tock per stair, partition and beam; a soft tick
per screen slat; a thin tink per shingle row. Then the wave: a swell, a chime, the lamps; wind and small water by the
lake; a breath each time the camera rises a floor; a bell in the tea room.

Adapted from houses/courtyard/score.py of Nyxera0x/blueprint (MIT, see LICENSE).

python pagoda_blender/run_sfx.py pagoda_blender/score.py --out <wav>
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from sfx.score_kit import airy, env_fade, hz  # noqa: E402
from sfx.synth import SR, blip, chime, click, riser, whoosh  # noqa: E402

TIMELINE = "timeline.json"
TARGET_LUFS = -14.0
SEED = 2411


def knock(f, dur=0.07, tau=0.018, grit=0.35):
    """a hard part seating: a short pitched knock with a noisy front"""
    out = []
    for k in range(int(dur * SR)):
        t = k / SR
        s = math.sin(2 * math.pi * f * t) * math.exp(-t / tau)
        s += 0.5 * math.sin(2 * math.pi * f * 2.3 * t) * math.exp(-t / (tau * 0.5))
        out.append(s + random.uniform(-1, 1) * math.exp(-t / 0.002) * grit)
    return out


def tock(f, dur=0.12):
    """hollow wood: a knock with a second resonance a fifth up, longer ring"""
    return [(math.sin(2 * math.pi * f * k / SR) + 0.45 * math.sin(2 * math.pi * f * 1.5 * k / SR)) * math.exp(-k / SR / 0.03)
            + random.uniform(-1, 1) * math.exp(-k / SR / 0.0015) * 0.3 for k in range(int(dur * SR))]


def score(mix, tl):
    random.seed(SEED)
    T = tl["T"]
    dur = tl["duration"]
    mix.put(0.0, env_fade(airy(T["wave"], 200, 900, 0.6), 0.6, 1.2), 0.008)
    mix.put(T["hold"] - 0.1, riser(T["descent"] - T["hold"], 180, 1600), 0.008)
    mix.put(T["hold"], whoosh(T["descent"] - T["hold"] + 0.4, 200, 1400, 0.5), 0.012)

    cnt = {}
    for e in tl["parts"]:  # about 5700 landings: only each n-th one of a kind sounds
        t, name = e["t"], e["name"]
        kind = name.split("_")[0]
        cnt[kind] = cnt.get(kind, 0) + 1
        c, p = cnt[kind], random.uniform(-0.6, 0.6)
        if kind.startswith(("wall", "slab")):
            if c % 3 == 0:
                mix.put(t, knock(random.uniform(130, 230), 0.1, 0.03, 0.5), 0.012, pan=p)
        elif kind in ("tread", "part", "door", "beam", "column", "post", "rail", "deck"):
            if c % 5 == 0:
                mix.put(t, tock(random.uniform(260, 380)), 0.009, pan=p)
        elif kind.startswith(("ita", "ceil", "tile")):
            if c % 12 == 0:
                mix.put(t, tock(random.uniform(440, 580), 0.06), 0.007, pan=p)
        elif kind in ("screen", "frame", "pane", "slider", "tea", "mado"):
            if c % 14 == 0:
                mix.put(t, click(random.uniform(2200, 3200), 0.018), 0.005, pan=p)
        elif kind in ("shingle", "eave", "hip"):
            if c % 3 == 0:
                mix.put(t, blip(random.uniform(1500, 2100), 0.12, 0.03), 0.005, pan=p)
        elif c % 6 == 0:
            mix.put(t, tock(random.uniform(320, 460), 0.08), 0.006, pan=p)

    w = T["wave"]
    mix.put(w - 0.6, riser(0.7, 200, 2600), 0.012)
    mix.put(w, env_fade(airy(2.6, 90, 500, 0.9), 0.3, 1.6), 0.04)
    mix.put(w + 0.1, chime([hz("A3"), hz("E4"), hz("B4"), hz("C#5"), hz("E5")], 3.2, 0.5), 0.012)
    mix.put(w + 0.8, env_fade(airy(dur - w - 0.8, 300, 1100, 0.7), 2.0, 1.5), 0.01, pan=0.2)  # wind over the lake
    for t in tl.get("lights", [])[:10]:
        mix.put(t, click(random.uniform(900, 1300), 0.02), 0.004, pan=random.uniform(-0.5, 0.5))
    mix.put(T["lights"] + 0.3, chime([hz("E4"), hz("B4"), hz("F#5")], 2.0, 0.6), 0.008)

    mix.put(T["dive"], whoosh(T["floors"][0] - T["dive"], 300, 1800, 0.5), 0.02, pan=-0.1)
    notes = ["A4", "B4", "C#5", "E5", "F#5"]
    for k, t in enumerate(T["floors"]):  # a note for each floor, one step higher each time
        mix.put(t - 0.9, whoosh(1.1, 250, 1500, 0.4), 0.011)
        mix.put(t, chime([hz(notes[k])], 1.8, 0.5), 0.01)
    mix.put(dur - 2.2, chime([hz("A3"), hz("E4"), hz("A4")], 2.2, 0.8), 0.016)  # the tea room: a low bell
