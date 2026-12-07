# 002 First-person combat level

## Summary

Alex starts the game and fights through one original level in first person. A
window opens, a raycast renderer draws textured walls, ceiling and floor, the
player moves and turns with keyboard and mouse, shoots a pulse weapon at
original enemies that attack back, collects health and ammo pickups, opens
doors, and hears sound effects and music that are all generated in code. The
player has health and can die; ESC opens a menu that pauses the game and offers
restart and quit. Every texture, sprite, sound and music note is generated in
code — no image files, no audio files.

## User stories

- US1 (highest): As a player, I can start the game and see the level from a
  first-person view, so that I can begin playing.
- US2: As a player, I can move forward/backward and turn with the keyboard,
  and turn with the mouse, so that I can navigate the level. Turning is smooth
  and continuous (holding a turn key or moving the mouse rotates freely), not
  90-degree snaps.
- US3: As a player, I cannot walk through walls, so that the level feels solid
  and I stay inside it.
- US4: As a player, I see walls, pillars, doors, ceiling and floor covered in
  abstract geometric patterns drawn by code, so that the world looks
  intentional and clearly original.
- US5: As a player, I can shoot my pulse weapon at enemies and they attack
  back, and I have health and can die, so that there is real Doom-like combat.
- US6: As a player, I can collect health and ammo pickups, so that I can
  sustain myself through the fights.
- US7: As a player, I can open doors, so that I can reach new areas of the
  level.
- US8: As a player, I hear sound effects and music generated in code, so that
  the game has audio without any audio files.
- US9: As a player, I can press ESC to open a menu that pauses the game, and
  from it restart or quit, so that I am never stuck.
- US10: As Alex, I can approve the exact level layout (the grid and the enemy
  and pickup placements below) at gate 1, so that the level is mine before any
  code is written.

## Acceptance criteria

- AC1 (US1): Given the repo checked out with dependencies installed, when
  `./scripts/gate.sh` runs, then it exits 0, including a headless smoke run
  (`SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`) that renders a fixed number
  of frames of the level and generates every sound-effect and music buffer,
  then exits 0.
- AC2 (US2): Given the movement module is loaded, when a move/turn step is
  applied with a forward key held, then the player position changes along the
  facing direction; when a turn key is held, then the facing angle changes by
  a small continuous increment per step (not a 90-degree snap); when a mouse
  delta is applied, then the facing angle changes proportionally to the delta.
  Verified by unit tests.
- AC3 (US3): Given the player stands next to a wall cell, when a movement step
  would move the player into the wall cell, then the player position is
  unchanged (or slides along the wall, never through it). Verified by unit
  tests over every wall cell of the level.
- AC4 (US4): Given the texture and sprite modules are loaded, when textures and
  sprites are generated, then each is a code-computed grid of RGB colors with
  no image file read; and the repo contains no image asset files (`*.png`,
  `*.jpg`, `*.jpeg`, `*.bmp`, `*.gif`, `*.svg`). Verified by unit tests and a
  repo scan.
- AC5 (US10): Given the map module is loaded, when the level grid is parsed,
  then it equals the grid in the "Level layout" section below exactly
  (dimensions, wall/pillar/door/start cells), and the enemy and pickup
  placement tables match. Verified by a unit test that compares the parsed
  grid and placements to the approved tables.
- AC6 (US5): Given the combat module is loaded, when the player fires with
  ammo greater than 0, then ammo decreases by 1 and the first enemy in the
  player's line of sight within weapon range takes damage; when an enemy's
  health reaches 0, then it is removed from play; when an enemy has the player
  in line of sight within attack range, then the player's health decreases;
  when the player's health reaches 0, then the game enters a dead state.
  Verified by unit tests.
- AC7 (US6): Given the entity module is loaded, when the player moves onto a
  health-pickup cell, then health increases (capped at the maximum) and the
  pickup is removed; the same holds for an ammo pickup. Verified by unit tests.
- AC8 (US7): Given the entity module is loaded, when a door cell is closed,
  then movement and line of sight treat it as a wall; when the player uses a
  door within range, then it opens permanently and becomes passable. Verified
  by unit tests.
- AC9 (US8): Given the audio module is loaded, when sound effects and music are
  generated, then each is a code-computed sequence of audio samples with no
  audio file read; and the repo contains no audio asset files (`*.wav`,
  `*.mp3`, `*.ogg`, `*.mod`, `*.it`, `*.xm`, `*.flac`). Verified by unit tests
  and a repo scan.
- AC10 (US9): Given the menu module is loaded, when ESC is pressed during play,
  then the game pauses and the menu opens; selecting Restart resets all game
  state to its initial values; selecting Quit ends the game. Verified by unit
  tests of the menu state machine.

## Controls

Bindings are fixed; there is no rebinding (settings are out of scope).

| Action            | Keyboard        | Mouse              |
|-------------------|-----------------|--------------------|
| Move forward      | Up arrow / W    | —                  |
| Move backward     | Down arrow / S  | —                  |
| Turn left         | Left arrow / A  | move mouse left    |
| Turn right        | Right arrow / D | move mouse right   |
| Fire              | Ctrl            | left button        |
| Use / open door   | E               | right button       |
| Menu (pause)      | Esc             | —                  |

## Level layout

One level, a 24x24 grid. Each cell is one world unit. Legend:

- `#` wall (blocks movement and sight, striped texture)
- `P` pillar wall (blocks movement and sight, checkerboard texture)
- `D` door (blocks movement and sight until opened; banded texture; opens on
  use and stays open)
- `.` floor (walkable)
- `S` player start (walkable, facing east)

The layout is five connected areas — start room, central hall, east gallery,
south hall, west alcove — joined by corridors and gaps into one loop. It is
original: designed for this spec, not copied from any existing game. Scale is
medium (Doom E1M1-sized), per Alex's intake. The geometry is the layout Alex
approved for the walkable-level spec; four door cells (`D`) are added at
chokepoints so the door mechanic has a place to live.

```
########################
#......###.........#...#
#......###.........#...#
#..S....D...PP.....#...#
#......###..PP.....#...#
#......###.........D...#
###.######......PP.#...#
###.######......PP.#...#
###.######.........#...#
###.######.........#...#
###.##########..####...#
###.##########DD####...#
###.##########..####...#
###.##########..####...#
#....#.................#
#....#.................#
#....#.................#
#........PP.......PP...#
#....#...PP.......PP...#
#....#.................#
#....#.................#
#....#.................#
######.................#
########################
```

Areas and connections (column, row are 0-indexed, x right, y down):

- Start room: x1-6, y1-5. Start cell S at (3,3), facing east.
- Central hall: x10-18, y1-9, with two 2x2 pillars at (12,3) and (16,6).
- East gallery: x20-22, y1-12 (tall narrow room).
- South hall: x6-22, y14-22, with two 2x2 pillars at (9,17) and (18,17).
- West alcove: x1-4, y14-21.
- Start room -> central hall: corridor at y3, x7-9, with a door at (8,3).
- Start room -> west alcove: corridor at x3, y6-13 (open, no door).
- Central hall -> east gallery: gap at (19,5), with a door at (19,5).
- Central hall -> south hall: corridor at x14-15, y10-13, with a double door
  at (14,11) and (15,11).
- East gallery -> south hall: gap at y13, x20-22 (open, no door).
- West alcove -> south hall: gap at (5,17) (open, no door).

There are 336 floor cells (including S) and 4 door cells. With doors open, all
340 passable cells are reachable from S (verified by a flood fill during spec
writing). With every door closed, the central hall is the only unreachable
area; every other area is reachable through the open loop (start room -> west
corridor -> west alcove -> south hall -> east gallery), so the player is never
soft-locked.

### Enemy placements

Eight enemies, all original designs, PG-13 (no blood or gore; a defeated enemy
dissolves into a puff of sparks). Two types:

- **Shimmer** — a floating angular prism of light (violet and amber shards).
  Ranged: it fires slow spark projectiles at the player. Health 30.
- **Rumbler** — a bulky stone-like construct (grey-green blocks). Melee: it
  lumbers toward the player and damages on contact. Health 45.

| Cell  | Area         | Type    |
|-------|--------------|---------|
| (12,2)| central hall | Shimmer |
| (16,4)| central hall | Rumbler |
| (14,8)| central hall | Shimmer |
| (8,16)| south hall   | Rumbler |
| (14,20)| south hall  | Shimmer |
| (20,18)| south hall  | Rumbler |
| (21,6)| east gallery | Shimmer |
| (2,19)| west alcove  | Rumbler |

### Pickup placements

| Cell  | Area         | Type        | Effect        |
|-------|--------------|-------------|---------------|
| (5,1) | start room   | health cell | +25 health    |
| (17,2)| central hall | health cell | +25 health    |
| (7,21)| south hall   | health cell | +25 health    |
| (21,11)| east gallery| health cell | +25 health    |
| (1,5) | start room   | ammo cell   | +20 ammo      |
| (11,8)| central hall | ammo cell   | +20 ammo      |
| (15,15)| south hall  | ammo cell   | +20 ammo      |
| (20,3)| east gallery | ammo cell   | +20 ammo      |

### Player and weapon numbers

- Player health: starts at 100, maximum 100. Death at 0.
- Player ammo: starts at 40, maximum 100. The pulse weapon costs 1 ammo per
  shot and deals 15 damage within a range of 12 cells.
- Shimmer spark projectile: 10 damage. Rumbler contact: 15 damage.
- Clearing all eight enemies needs 20 shots (4 Shimmer x 2 + 4 Rumbler x 3);
  the level carries 40 starting ammo plus 4 x 20 from pickups, so ammo is never
  a dead end.

## Out of scope

- Settings menu or any settings (no rebinding, no volume, no difficulty).
- Multiple levels or level selection.
- Gamepad, joystick, touch input.
- Saving, loading.
- Networking or multiplayer.
- Vertical mouse look (pitch); turning is horizontal only, like Doom.
- Multiple weapons or weapon switching; the player has one weapon (the pulse
  caster).
- Enemy variety beyond the Shimmer and the Rumbler.
- Lighting, shadows, fog.
- Blood, gore or any violent imagery; defeats use dissolve and spark effects
  (PG-13).

## Constraints

- From Alex: first-person raycast renderer; textured walls AND ceiling/floor
  textures (nothing fancy); ALL textures generated in code (no image files, no
  external assets); ALL sound and music generated in code (no audio files, no
  external assets); full Doom-like combat (player weapon and shooting, enemy AI
  that attacks, player health, player death); pickups, doors, mouse look and
  mouse buttons, Doom-style keyboard binds, ESC menu (restart / pause / quit;
  NO settings); keyboard movement and smooth continuous turning AND mouse look
  (not keyboard-only); wall collision (cannot walk through walls); exactly one
  original level whose layout is approved at gate 1; PG-13; everything
  original, nothing copied from existing games — enemies, weapons, music and
  textures are original designs, not copies of Doom's or any other game's
  assets.
- From AGENTS.md: Python 3.12+ managed with `uv` (never system pip);
  `pygame-ce` for window, input and sound; game rules (map, collision,
  movement, combat, entities) are pure Python with no window or audio
  dependency so they are unit-testable; rendering and input sit in separate
  modules on top; `./scripts/gate.sh` must exit 0 and is never weakened;
  headless runs use `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy`;
  original work only; PG-13; no external art pipeline.

## Open questions

none