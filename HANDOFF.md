# HANDOFF: pagoda house with the Blueprint method

**Read this file first. Then read `README.md` and `pagoda-brief.md`.** There is no project `CLAUDE.md`.
This file is tracked in the public repo (the user asked for that on 2026-11-30). The `.gitignore` allowlist still
keeps `.env`, `.ignore/`, `transcript.txt` and the rendered frames out.

## Standing rules from the user

- Work autonomously, take your own recommendation and state it in the report (order of 2026-11-29).
- Paid image, video or music calls need an approved price first. Approvals so far: ElevenLabs Music for the walk film
  (about 2,500 credits per track, at most 2 tries; 1 used on 2026-11-30). Nothing else.
- Keys are in `./.env` (`FAL_API_KEY`, `elevenlabs_API_KEY`). Never print or copy them.
- Never kill a process by name. Kill only a PID you captured.
- Write replies in ASD-STE100, precise phrasing.

## Current state (verified 2026-11-30, about 21:30)

- Repo: https://github.com/az9713/floorplan-to-3d-tour (public), branch `main`. Renamed from `blueprint-demo` on
  2026-11-30 (`f1ea0a4`). GitHub redirects the old repo URL. The old Pages URL `az9713.github.io/blueprint-demo/`
  answers 404. The HEAD is the commit that adds this file; check with `git log -1` and `git ls-remote origin main`.
- Pages from `docs/` only: journey https://az9713.github.io/floorplan-to-3d-tour/ and films
  https://az9713.github.io/floorplan-to-3d-tour/films.html. After the rename, the Pages build of `f1ea0a4` is
  `built`; the journey page, the films page and `films/pagoda_walk.mp4` answer HTTP 200 (text/html, video/mp4).
  Not opened in a browser.
- Films in `pagoda_blender/out/` (tracked):
  - `pagoda_film.mp4`: build film, 37.0 s, 888 frames, parts counter, `score.py` sound (no music).
  - `pagoda_walk_v1.mp4`: 113.25 s, 2718 frames, turns 50 deg/s, starts inside, no sound.
  - `pagoda_walk.mp4`: walk version 2, 200.75 s, 4818 frames, turns 25 deg/s, starts outside on the flagstone path.
    crf 18 video copied + ElevenLabs music (`out/sound/walk_music.mp3`, plan `docs/films/walk_plan.json`,
    `atempo=0.96`, loudnorm -16, AAC 64k). 104,654,572 bytes: 203 KB under the GitHub 100 MiB file limit, so any
    change that adds bytes needs a lower bitrate or a new encode.
  - Local only: `pagoda_walk_silent.mp4`, `pagoda_walk_small.mp4` (23.6 MiB, silent), `pagoda_walk_v1_small.mp4`,
    frames `out/film/`, `out/walk_v1/`, `out/walk/` (v2), `out/walk3/` (a few frames of a stopped re-render; delete).
- `docs/films/`: web copies (crf 26, maxrate 1500k, AAC 128k): walk 26.6 MiB, film 6.2 MiB, v1 14.3 MiB + posters.
- README names the **blueprint** skill (Nyxera0x/blueprint) in its first paragraph, shows the blueprint sheet, the poster links to the films page, the films table and the references (YouTube
  https://www.youtube.com/watch?v=N-vO8lhdxS4, Blueprint https://github.com/Nyxera0x/blueprint `2d3463e`, MIT).
- `docs/index.html`: the development journey (dev-journey skill), updated for v2 and the music.

## Next task

- **Wait for the user's review of the walk film with music and the films page.** Do their changes.
- The user said on 2026-11-30: do NOT fix the plain-wall views (floor 4 at 136-139 s and 150-154 s, floor 5 at
  172-182 s of v2) and do not change the walk video. Do not reopen this unless the user asks. (A tested idea, if they
  do: floor 4 half turn to the right, floor 5 only a turn to the tea room door; re-render from 130.3 s, about 820
  frames.)
- Other open items, only on request: the 6 black frames in the build film (camera inside a slab during the 4 rises);
  music for the build film (needs a price approval); diagonal shadow in `floor1_cut`..`floor3_cut`; hearth flue,
  deck-over-roof joint, rafter ends; plain utility room / WC / storage; no independent review of the films.

## Run

```
python draw_pagoda.py
python pagoda_blender/fetch_assets.py
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P pagoda_blender/build.py -- --res 960x540 --samples 32
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P pagoda_blender/film.py -- --res 1280x720 --samples 24
python pagoda_blender/hud.py --frames pagoda_blender/out/film --out pagoda_blender/out/film_silent.mp4
python pagoda_blender/tools/music.py --film pagoda_blender/out/film_silent.mp4 --score pagoda_blender/score.py --out pagoda_blender/out/pagoda_film.mp4
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P pagoda_blender/walk.py -- --res 1280x720 --samples 24
ffmpeg -framerate 24 -i pagoda_blender/out/walk/w_%04d.png -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -movflags +faststart pagoda_blender/out/pagoda_walk.mp4
```

- `walk.py` options after `--`: `--from S --to S` (seconds), `--out DIR`, `--stills 0.5,6`, `--step N`,
  `--pathcheck --no-render`. It prints `MOVE` times and `WALK <s>, <frames>`. Set-up takes 460-570 s. Frames are
  resumable (placeholders; delete 0-byte files first).
- `tools/music.py`: `api_key()` returns None on purpose (no paid call). The walk music was made with a direct
  POST to `https://api.elevenlabs.io/v1/music` with `{"composition_plan": ...}`; the credit counter
  (`/v1/user/subscription`) did not change, so it may be billed per minute (about $0.15/min found online).
- Render times at 720p, 24 samples: walk v2 about 7.2 s per frame (9 h 35 min). GPU 4 GB.
- Claude Code may stop a background bash wrapper for low memory; the Blender child keeps running. Check the PID first
  (memory file `killed-notice-child-alive.md`).
- `blender` is not on PATH. "HIPEW initialization failed" is an AMD warning, no effect. Axes: `X = x + 7`, `Y = 7 - y`.

## Where to read

- `README.md`, `docs/index.html` (full story, decisions, failures, numbers).
- `pagoda-brief.md`: design record up to 2026-11-29 18:49; later choices are in `docs/index.html`.
- `pagoda_blender/SKILL.md`: the Blueprint method. `refs/*.png`: materials, light, furniture only.

## Workflow provenance

- Skills used: `asd-ste100` (always on), `grilling`, `dev-journey` (journey page), `handoff-after-clear`. Followed as
  a document: `pagoda_blender/SKILL.md`. The `impeccable` design hook ran on `docs/*.html` edits (one ignore:
  `cramped-padding` on `docs/index.html`, in `.impeccable/config.json`, not in the repo).
- Agents: blind read of the blueprint sheet, fal price lookup, the journey-page writer subagent. `advisor` tool used.
- No independent review of the films.

## Temporary scripts (scratchpad, gone after the session; rebuild from these patterns)

Folder: `C:\Users\simon\AppData\Local\Temp\claude\d948d7e69d1d9332\b41cbc6d-c4bc-46e0-8332-097c9ff7874b\scratchpad`.
- `run.sh` / `film.sh` / `walk.sh <name> <args>`: run `build.py` / `film.py` / `walk.py` headless, log to
  `log_<name>.txt`, record GPU memory with `nvidia-smi -lms 500` to `mem_<name>.txt`, then kill only that PID.
- `sheet.py <dir> <out.png> [step]`: PIL contact sheet. Dark-frame scan: PIL grayscale mean < 12 per frame.
- `doorcheck.py` (run as `blender -b pagoda.blend -P doorcheck.py`): bounding-box overlap of `door*` meshes with
  `tread`, `furn`, `rail`, `post`, `alcove` meshes; more than 1e-4 m on all 3 axes is a hit. Expected 0.
