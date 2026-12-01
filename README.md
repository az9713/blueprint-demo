# Floorplan to 3D tour: a 5-floor pagoda house, from one drawing to a walk-through film

This repo is a test of the **blueprint** skill ([Nyxera0x/blueprint](https://github.com/Nyxera0x/blueprint)), a
Claude Code skill for building a 3D scene in Blender from code. Claude Code followed the skill (copied here as
`pagoda_blender/SKILL.md`) to turn one blueprint sheet into a 3D house, then into three films: a build film and two
walk-through tours. No part of the house was modelled by hand. Python scripts make every part: posts, boards, tatami,
shoji, roof panels and furniture. Blender renders each film frame by frame, and ffmpeg joins the frames into an MP4.

[![The pagoda house at sunset](pagoda_blender/out/hero.png)](pagoda_blender/out/pagoda_film.mp4)

## The blueprint sheet

Everything starts from this one sheet. `draw_pagoda.py` draws it, and the numbers on it are the house.

[![The pagoda blueprint sheet](pagoda-blueprint.png)](pagoda-blueprint.png)

## The films

**Play them in the browser: https://az9713.github.io/floorplan-to-3d-tour/films.html** (compressed copies, 1.1 to 1.4 Mbit/s).

| [![Walk film version 2](docs/films/walk_poster.jpg)](https://az9713.github.io/floorplan-to-3d-tour/films.html#walk) | [![Build film](docs/films/film_poster.jpg)](https://az9713.github.io/floorplan-to-3d-tour/films.html#build) | [![Walk film version 1](docs/films/walk_v1_poster.jpg)](https://az9713.github.io/floorplan-to-3d-tour/films.html#walk-v1) |
|---|---|---|
| [Walk film v2 (with music)](https://az9713.github.io/floorplan-to-3d-tour/films.html#walk) | [Build film](https://az9713.github.io/floorplan-to-3d-tour/films.html#build) | [Walk film v1](https://az9713.github.io/floorplan-to-3d-tour/films.html#walk-v1) |

The full-quality files:

| Film | Length | What it shows |
|---|---|---|
| [`pagoda_film.mp4`](pagoda_blender/out/pagoda_film.mp4) | 37.0 s, 888 frames | The house builds itself on top of the blueprint sheet. A counter in the top left shows each part as it goes into place (5730 parts). Then the camera goes in through the garden window and rises through the 5 floors. Sound comes from `score.py`. |
| [`pagoda_walk_v1.mp4`](pagoda_blender/out/pagoda_walk_v1.mp4) | 113.3 s, 2718 frames | A visitor's walk. The camera looks around floor 1, climbs the central spiral stair, and looks around each floor at 50°/s. It ends at the tea room window, which looks at the mountain. No sound. |
| [`pagoda_walk.mp4`](pagoda_blender/out/pagoda_walk.mp4) | 200.75 s, 4818 frames | Walk film version 2. The user found the 50°/s turns of version 1 too fast and dizzying. So version 2 turns at 25°/s and starts outside, on the stone path to the front door. Then it follows the same route as version 1. Music: ElevenLabs Music (calm Japanese instrumental, AAC 64 kbit/s in this file). |

All films are 1280x720 at 24 fps, rendered with Cycles at 24 samples. GitHub may not play an MP4 in the page.
If it does not, use "View raw" to download the file.

`pagoda_walk.mp4` is 99.8 MiB, just under the GitHub limit of 100 MiB for one file. The video stream is the crf 18
render, copied as it is. The music track is `walk_music.mp3` from ElevenLabs Music (202.3 s), slowed by 4%
(`atempo=0.96`) so that its last chord lasts to the end of the film, then set to -16 LUFS. The composition plan is in
`docs/films/walk_plan.json`. `pagoda_blender/walk.py` is the
version 2 code. To render version 1 again, set `TURN = 50.0` and remove the entry part.

## Development journey

The full story of the build is at **https://az9713.github.io/floorplan-to-3d-tour/**. It covers the decisions, the tools, what
went wrong and how it was fixed. It also explains how Claude Code, the Blueprint skill, Blender and ffmpeg worked
together.

## How the pieces work together

```
draw_pagoda.py ──> pagoda-blueprint.png (the sheet) + pagoda_blender/pagoda.json (the numbers)
                                      │
pagoda_blender/build.py  (blueprint skill: bkit.py, interior.py, setting.py)
        ──> Blender scene, about 6000 objects, Cycles stills in pagoda_blender/out/*.png
                                      │
film.py / walk.py  ──> camera keys, render ──> PNG frames (f_0001.png ... / w_0001.png ...)
                                      │
hud.py (parts counter) + tools/music.py + score.py (sound)  ──> ffmpeg ──> MP4
```

- **Claude Code** wrote and edited every script and ran Blender headless. It read the renders and contact sheets as
  images, found the faults and fixed them.
- **The blueprint skill** (`pagoda_blender/SKILL.md`, from Nyxera0x/blueprint) is the method: one scene in code, stills checked against reference
  pictures (`refs/`), and a film of the house building itself.
- **Blender 5.3** renders headless with Cycles on the GPU (OptiX).
- **ffmpeg** puts the counter over the frames, adds the sound and encodes the MP4.

## Run it

You need Python 3 with Pillow, Blender 5.3 and ffmpeg. `fetch_assets.py` downloads the Poly Haven assets (CC0, about
220 MB) to `~/.blueprint/polyhaven`.

```
python draw_pagoda.py
python pagoda_blender/fetch_assets.py
blender -b --factory-startup --python-exit-code 1 -P pagoda_blender/build.py -- --res 960x540 --samples 32
blender -b --factory-startup --python-exit-code 1 -P pagoda_blender/film.py -- --res 1280x720 --samples 24
python pagoda_blender/hud.py --frames pagoda_blender/out/film --out pagoda_blender/out/film_silent.mp4
python pagoda_blender/tools/music.py --film pagoda_blender/out/film_silent.mp4 --score pagoda_blender/score.py --out pagoda_blender/out/pagoda_film.mp4
blender -b --factory-startup --python-exit-code 1 -P pagoda_blender/walk.py -- --res 1280x720 --samples 24
ffmpeg -framerate 24 -i pagoda_blender/out/walk/w_%04d.png -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -movflags +faststart pagoda_blender/out/pagoda_walk.mp4
```

Times on this computer, which has a GPU with 4 GB of memory: the first film took 8108.5 s (about 2.25 h) to render.
Walk film version 1 took about 6 h, at about 7 s per frame. Walk film version 2 took about 9 h 35 min for 4818
frames (10:44 to 20:19), at about 7.2 s per frame.

## References

- Video that started this test: https://www.youtube.com/watch?v=N-vO8lhdxS4
- Blueprint by Nyxera0x: https://github.com/Nyxera0x/blueprint (commit `2d3463e`, MIT). `film.py`, `hud.py`, `score.py`,
  `sfx/`, `tools/`, `fetch_assets.py` and `bkit.py` are copies or adaptations from it. Its license is in
  `pagoda_blender/LICENSE`.
- Assets: [Poly Haven](https://polyhaven.com) (CC0). The 12 sound samples come from freesound.org (CC0 1.0), and
  `pagoda_blender/sfx/samples/SOURCES.md` lists each one.
