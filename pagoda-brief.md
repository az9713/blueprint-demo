# Pagoda house: brief for `/blueprint`

Input drawing: `pagoda-blueprint.png` (3840 x 2160). Source of the drawing: `draw_pagoda.py`.

The sheet has 5 floor plans and 1 south elevation, all at 52 px per metre. North is up on every plan.
Trust the dimension labels and the numbers in this brief more than the pixels.

## 1. Decided by the user

**Purpose:** a test of Blueprint.

**Building:** a 5-floor residential pagoda for one family, 2 adults and 2 children.

| Floor | Outer width (square) | Ceiling | Mood | Content |
|---|---|---|---|---|
| 1 | 14 m | 2.8 m | Calm arrival: you leave the outside world behind | Entry and utility (west), family bath with lake view (east), toilet room (north-east), indoor garden along the whole south side, stone floor |
| 2 | 13 m | 3.0 m | Inviting: guests want to sit and stay | Kitchen (west), long family table (east), open hearth, toilet |
| 3 | 12 m | 3.2 m | Bright and welcoming | Library (west), double-sided bookshelves, seating and window seats (east) |
| 4 | 11 m | 2.4 m | Cozy, relaxing, comforting | 3 bedrooms (east), small bathroom and storage (west), laundry, family study |
| 5 | 10 m | 2.7 m | Quiet reflection | Tea room (east), study (west), *mizuya* tea preparation room (north of the stair), viewing deck on all 4 sides |

**How each mood is made** (light, space and materials, not colour alone):

| Floor | Light and windows | Space and layout | Touch and materials |
|---|---|---|---|
| 1 | Soft daylight from the indoor garden | A step up from the stone entry to the timber floor | Stone, water, moss |
| 2 | Warm, low lamps over the table | The long table and hearth are the centre, with room to add guests | Wood with visible grain, iron, ceramics |
| 3 | The largest windows, daylight from all 4 sides | Open, seats face each other, window seats | Pale timber, light fabrics |
| 4 | Small windows, paper screens, warm dim light | Enclosed alcoves around the beds | Linen, wool, soft rugs |
| 5 | Wide views, strongest at sunset | Few objects, much empty floor | Tatami, paper, plain wood |

**Interior style:** modern Japanese (pale timber, paper screens, simple furniture at normal height) with a hint of
traditional Japanese.

**Stair:** turns around a central timber column that rises from floor 1 to the spire. Floors 1-2, 2-3 and 3-4 have
20 risers of 155, 165 and 175 mm (1 full turn). Floor 4-5 has 15 risers of 180 mm (3/4 turn).

**Also confirmed:** the floor 4 storage is 2.4 x 2.9 m. All floor 5 openings are sliding doors to the deck. The
parents' bedroom has a window clear of the alcove and a small second window, about 0.8 m wide, inside the alcove.

**Exterior:** modern with a traditional hint. Slightly upturned roof corners, large windows, timber screens, slim spire.
It must not look cold or very metallic.

**Roofs:** cedar wood shingles, warm brown and matte. Build the shingles as rows, not one object per shingle.
Keep the floor 3 overhang short, so that the living room stays bright.

**Setting:** lake shore with greenery around. A distant snow-capped mountain to the **east**, with the lake between
the pagoda and the mountain. Every floor sees the mountain. All 3 bedrooms face it.

**Film:** the house builds itself, then the camera rises through all 5 floors. It ends in the floor 5 tea room,
facing the mountain, which glows pink at sunset.

## 2. Chosen by the assistant (change any of these)

| Item | Value |
|---|---|
| "Hint of traditional" | Tatami tea room, a few paper screens, a display alcove (*tokonoma*) |
| Outer walls / floor structure / partitions | 0.2 m / 0.3 m / 0.1 m |
| Floor levels | 0, 3.1, 6.4, 9.9, 12.6 m. Top ceiling structure at 15.6 m |
| Roof apex / spire tip | about 17.9 m / 21.2 m |
| Roof overhangs, roofs 1 to 5 | 1.4, 1.2, 0.6, 0.9, 1.5 m |
| Windows (sill / height), floors 1 to 5 | 0.9/1.2, 0.8/1.5, 0.45/2.3, 0.9/0.9, 0.0/2.2 m |
| Floor 5 deck | 1.0 m wide on all sides, projects 0.5 m past the floor 4 walls. Reached through the floor 5 sliding doors |
| Stair | 3.0 x 3.0 m, flights 0.9 m, going 0.3 m, column 0.44 m. Starts at the south-east corner and goes up counter-clockwise (seen from above) |
| Children's beds | Alcoves, not loft beds (the ceiling is 2.4 m) |
| "OPEN HALL" on floor 1 (north) | No use assigned |
| Shoe cupboard | 0.5 m deep, between the entry hall and the garden, opens from the entry hall |
| Room positions and furniture | As drawn |

## 3. Room sizes (east-west x north-south, metres, inside)

| Floor | Rooms and areas |
|---|---|
| 1 | Utility 4.4x4.7; entry hall 4.4x4.4; family bath 4.4x5.4; indoor garden 13.6x3.8; shoe cupboard 4.4x0.5; WC 2.0x1.8; open hall 7.0x3.7 |
| 2 | WC 2.0x1.8; kitchen 3.9x7.0; dining 4.7x8.0 |
| 3 | Library 3.4x11.6; living room 4.2x11.6 |
| 4 | Child 1 4.5x2.9; parents 2.8x4.6; child 2 4.5x2.9; corridor 0.9x4.8; bathroom 3.0x3.5; storage 2.4x2.9; laundry 2.4x2.9; family study 3.5x2.9; landing 2.9x2.9 |
| 5 | Study 3.2x9.6; tea room 3.2x9.6; *mizuya* 3.0x3.2; arrival 3.0x3.2 |

## 4. Notes for the build

**The film starts on the sheet.** The house builds on top of the **floor 1 plan**. In a copy of
`houses/courtyard/film.py` (lines 112-126), use:

```
IMW, IMH = 3840, 2160
PX0, PX1, PY0, PY1 = 92, 820, 196, 924  # floor 1 outer wall faces, 14.0 m both ways
```

**Axis rule.** The room rectangles are in `draw_pagoda.py` (`ROOMS`). There, the origin is the central column, x is
positive to the east and y is positive to the **south**. In `film.py` (`px2w`, lines 119-120), the origin is the
south-west outer corner of floor 1 and y is positive to the **north**. For all floors: `X = x + 7`, `Y = 7 - y`.
If you skip this rule, the house can be mirrored north to south.

**Graphics memory.** The computer has an RTX 3050 Laptop GPU with 4096 MiB. `SKILL.md` states that 8 GB is enough
with its memory steps, so test small first.

- Render low-resolution stills before any film.
- Keep trees few. Build the far mountain as a simple backdrop.
- Use the `--noblur` option of the courtyard `film.py` if the card runs out of memory.

**New code is necessary.** The repo's 3 examples have no 5-floor building. Copy the closest example
(`houses/courtyard`) and write the floors, stair, roofs, lake and mountain.

**Not solved on the drawing. Solve these in the build:**

- The floor 2 open hearth has no flue or chimney.
- The floor 5 deck sits over the floor 4 roof. No support or roof joint is drawn.
- Openings in each floor slab for the stair, and guard rails, are not drawn.
- The utility room is reached only through the entry hall.
- The west half of the indoor garden has no window.
- A 0.5 m gap with no use stays between the family bath and the garden.
- The lake and mountain on the elevation are symbols, not terrain levels.

**Look references.** `SKILL.md` step 2 asks for 3 to 4 reference images before the build. They do not exist yet.

**Real construction only:** sprinklers throughout and a protected stair. This is not necessary for the render.
The source is secondary summaries of the English fire rules, not the current official text.
