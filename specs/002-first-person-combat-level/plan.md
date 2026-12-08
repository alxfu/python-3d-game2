# 002 First-person combat level — plan

## Approach

The level is the 24x24 grid from spec.md. `game/map.py` holds it as a list of
row strings plus helpers (`is_wall(x, y)`, `is_door(x, y)`, `start_position()`,
`door_cells()`, `enemy_placements()`, `pickup_placements()`). Cells `#` and
`P` are walls, `D` is a door, `.` and `S` are floor. This is pure Python with
no window or audio import, so it is unit-testable per AGENTS.md.

The player is a position `(x, y)` in world-cell floats plus a facing angle in
degrees, plus health and ammo. `game/movement.py` turns held keys and mouse
deltas into a new position/angle: forward and back move along the facing
direction, left and right rotate the angle by a small continuous increment per
step, and a mouse delta rotates the angle proportionally (smooth turning and
mouse look, per Alex). `game/collision.py` answers "is a body of radius r at
(x, y) overlapping a wall cell or a closed door cell?" Movement applies the
candidate displacement axis-by-axis so the player slides along walls and never
enters a wall cell. Both modules are pure Python.

`game/textures.py` generates every texture in code as a list-of-lists of RGB
tuples — no image file is read or written. Six 64x64 textures: `wall`
(vertical stripes, two steel-blue shades), `pillar` (checkerboard, two amber
shades), `door` (horizontal bands, two teal shades), `floor` (subtle grid, two
dark-slate shades), `ceiling` (subtle grid, two dark-blue shades), and a
`muzzle` flash tint. Abstract geometric, clean, original.

`game/sprites.py` generates enemy, pickup and projectile sprites in code as RGB
grids with a transparency sentinel, again with no image file. Shimmer: a
floating violet prism with amber shard edges. Rumbler: a bulky grey-green
stone construct. Health cell: a green glowing diamond. Ammo cell: an amber
glowing diamond. Spark projectile: a small violet dot. All original geometric
designs, PG-13.

`game/renderer.py` is a classic DDA raycaster (algorithm reference: Lode's
Computer Graphics Tutorial, https://lodev.org/cgtutor/raycasting.html — a
general technique, not a copied asset). For each screen column it casts one ray
from the player position through a camera plane (~60 degree field of view),
steps cell-to-cell with the DDA method until it hits a wall or a closed door,
computes the perpendicular distance, picks the texture (`#` -> wall, `P` ->
pillar, `D` -> door) and the texture column, fills the wall strip, and records
a per-column z-buffer (the perpendicular distance). Floor and ceiling are cast
per pixel below and above the wall strip using the row-distance method,
sampling the floor and ceiling textures. Sprites (enemies, pickups,
projectiles) are billboarded: each is transformed into camera space, projected
to screen columns, and drawn with z-buffer occlusion so walls hide sprites
behind them. `cast_rays(...)` and `render_frame(...)` are pure Python (no
pygame import) and return a width x height buffer of RGB tuples, so the whole
renderer is unit-testable headless.

`game/entities.py` holds the game state and rules: the player (position, angle,
health, ammo, alive), enemies (position, type, health, state, cooldown),
pickups (position, type, taken), doors (cell, open) and projectiles (position,
velocity, owner). A pure `step(state, inputs, dt)` function advances one frame:
it applies movement, updates enemy AI (a Shimmer alerts when the player is in
line of sight and within range and fires spark projectiles; a Rumbler lumbers
toward the player and damages on contact), moves projectiles (removed on a wall
or player hit), collects pickups on overlap, and opens doors on use. Combat
lives here too: `fire(state)` performs an instant hitscan along the facing
direction and damages the first enemy not occluded by a wall or closed door
within range. All pure Python, unit-testable.

`game/audio.py` generates every sound effect and the music loop in code as
sample buffers (16-bit signed integers via the `array` module) at 22050 Hz — no
audio file is read or written, and no numpy. Sound effects: fire (a descending
square-wave zap), enemy hit (a short click), enemy defeat (a decaying noise
shimmer), player hurt (a low buzz), pickup (a rising blip), door (a low
mechanical whir), death (a descending tone). Music: an original ~16-second
loop, a simple minor-key chiptune (a square-wave lead over a triangle-wave
bass) built from a fixed original note sequence, generated once at startup.
Pure Python, unit-testable (buffer length, sample range, no file I/O).

`game/menu.py` is a pure-Python state machine: states PLAYING, PAUSED, DEAD,
QUIT; ESC toggles PAUSED; the menu options Resume / Restart / Quit are
navigated with up/down plus Enter (or a mouse click); Restart resets the game
state to its initial values; Quit ends the game. When the player is dead only
Restart and Quit are offered. No pygame import.

`game/main.py` is the only module that imports pygame. It opens a window
(640x480), reads keyboard and mouse, calls movement, `entities.step` and the
renderer each frame, converts the RGB buffer to a pygame surface, scales it to
the window and flips. It creates `pygame.mixer.Sound` objects from the audio
buffers and plays them on events. A `--smoke` flag renders a fixed number of
frames (10), generates every audio buffer, and exits, for the headless gate.
`game/__main__.py` makes `python -m game` work.

## Structure

```
game/__init__.py       new  package marker
game/__main__.py       new  entry point: python -m game
game/map.py            new  level grid, doors, placements, is_wall, start_position
game/collision.py      new  body-vs-wall/closed-door overlap test
game/movement.py       new  keys/mouse -> new position/angle, with sliding
game/textures.py       new  code-generated RGB texture grids
game/sprites.py        new  code-generated enemy/pickup/projectile sprites
game/renderer.py       new  DDA raycast + floor/ceiling + sprites -> RGB buffer
game/entities.py       new  player, enemies, pickups, doors, projectiles; step(); fire()
game/audio.py          new  code-generated SFX + music sample buffers
game/menu.py           new  ESC menu state machine (pause, restart, quit)
game/main.py           new  pygame window, input, loop, --smoke
pyproject.toml         change  add pygame-ce to dependencies
scripts/gate.sh        change  add the headless smoke run
tests/test_map.py      new
tests/test_collision.py new
tests/test_movement.py  new
tests/test_textures.py  new
tests/test_sprites.py   new
tests/test_renderer.py  new
tests/test_entities.py  new
tests/test_combat.py    new
tests/test_audio.py     new
tests/test_menu.py      new
tests/test_smoke.py     new
```

## Dependencies

- `pygame-ce` (runtime, added to `pyproject.toml`): window, keyboard and mouse
  input, surface display, and the mixer for sound playback. AGENTS.md names it
  as the expected choice; confirmed working headless with
  `SDL_VIDEODRIVER=dummy` (spike: pygame-ce 2.5.8, SDL 2.32.10, Python
  3.12.15, window + blit + flip exit 0). Audio playback with
  `SDL_AUDIODRIVER=dummy` is exercised by the smoke run.
- No other new runtime dependency. Texture, sprite and audio generation are
  pure Python (`math`, `array`) — no numpy. One-line reason: the smallest
  design that meets the spec; the buffers are small enough for pure Python and
  AGENTS.md forbids an external asset pipeline. Dev tools `pytest` and `ruff`
  are already declared.

## Gate commands

All must exit 0:

```
./scripts/gate.sh
```

which runs, in order:

```
uv run ruff check .
uv run pytest -q
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy uv run python -m game --smoke
```

The smoke line is added to `scripts/gate.sh` by task T012 (the script already
exports the dummy SDL drivers, so the line can rely on them). The gate is
extended, never weakened.

## Risks

- **Pure-Python raycast plus floor/ceiling speed.** A 320x240 internal buffer
  per frame with per-pixel floor/ceiling casting can be slow. Limits: modest
  internal resolution scaled up with `pygame.transform.scale` (C code);
  per-row precomputation for floor/ceiling; the smoke run renders only 10
  frames. If gameplay is too slow, lower the internal resolution — the spec sets
  no frame rate.
- **Pure-Python audio generation time at startup.** Limits: 22050 Hz (not
  44100), a ~16-second loop (~350k samples) generated once and cached; if too
  slow, shorten the loop or lower the sample rate.
- **Headless rendering and audio.** pygame needs the dummy SDL drivers on the
  build host and in CI. Limits: `scripts/gate.sh` already exports
  `SDL_VIDEODRIVER=dummy`/`SDL_AUDIODRIVER=dummy`; the smoke run verifies both.
  If the mixer cannot initialise headless, `main.py` degrades gracefully (no
  sound) so the smoke run still exits 0; audio buffer generation is pure Python
  and is tested without the mixer.
- **Collision tunneling** through 1-cell walls at high speed. Limits: clamp the
  per-step displacement well below one cell and test movement into every wall
  cell of the level.
- **Enemy AI getting stuck on pillars.** Limits: enemies use the same sliding
  movement as the player; direct chase is acceptable for a pilot level with
  wide corridors; a stuck enemy idles rather than crashing.
- **Map/texture/sprite mismatch** (`#` vs `P` vs `D`). Limits: a unit test
  asserts each cell type maps to the intended texture and that the parsed grid
  equals the grid in spec.md.