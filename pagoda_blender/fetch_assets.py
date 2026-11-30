"""Download the CC0 Poly Haven textures and plants of the pagoda into ~/.blueprint/polyhaven (anything on disk is skipped).

Copy of houses/courtyard/fetch_assets.py from Nyxera0x/blueprint (MIT, see LICENSE) with a shorter list.
Run: python pagoda_blender/fetch_assets.py
"""
import json
import os
import urllib.request

ROOT = os.environ.get("BLUEPRINT_ASSETS", os.path.join(os.path.expanduser("~"), ".blueprint", "polyhaven"))
UA = {"User-Agent": "asset-fetch"}
MODELS = ["tree_small_02", "shrub_01", "shrub_02", "fern_02", "rock_07", "rock_09"]  # few and light: the card has 4 GB
TEXTURES = ["japanese_cedar_planks", "white_plaster_02", "oak_veneer_01", "tatami_mat", "rough_linen", "japanese_stone_wall",
            "mossy_rock", "forest_leaves_02", "leaf_scattered_gravel"]


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
    open(path, "wb").write(data)


def api(kind, i):
    return json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/{kind}/{i}", headers=UA), timeout=60).read())


path = os.path.join(ROOT, "assets.json")
meta = json.load(open(path)) if os.path.exists(path) else {}
for i in MODELS:
    if i in meta and os.path.exists(meta[i]):
        continue
    f = api("files", i).get("gltf", {}).get("2k", {}).get("gltf")
    if not f:
        print("model", i, "has no glTF, skipped")
        continue
    d = os.path.join(ROOT, i)
    get(f["url"], os.path.join(d, os.path.basename(f["url"])))
    for rel, inc in f.get("include", {}).items():
        get(inc["url"], os.path.join(d, rel))
    meta[i] = os.path.join(d, os.path.basename(f["url"]))
    print("model", i)
for i in TEXTURES:
    if i in meta and isinstance(meta[i], dict) and "diff" in meta[i]:
        continue
    f = api("files", i)
    d = os.path.join(ROOT, i)
    out = {}
    for key, name in [("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")]:
        if key in f and "2k" in f[key]:
            u = f[key]["2k"]["jpg"]["url"] if "jpg" in f[key]["2k"] else f[key]["2k"]["png"]["url"]
            p = os.path.join(d, f"{name}{os.path.splitext(u)[1]}")
            get(u, p)
            out[name] = p
    out["dims_mm"] = api("info", i).get("dimensions")
    meta[i] = out
    print("texture", i, out.get("dims_mm"))
json.dump(meta, open(path, "w"), indent=1)
print("done")
