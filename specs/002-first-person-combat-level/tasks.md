# 002 First-person combat level — tasks

Linear chain: each task is `after:` the previous, so the cards execute one at a
time (first factory run, builders run sequentially). No `[P]` marks. Every task
ends with the gate command exiting 0. The conductor adds the integration card
that merges these branches into `feature/002-first-person-combat-level` and
opens the pull request.

- T001 Set up the game package and the map module | files: game/__init__.py, game/map.py, tests/test_map.py | covers: AC5 | gate: ./scripts/gate.sh
- T002 Implement collision detection and player movement with mouse look | files: game/collision.py, game/movement.py, tests/test_collision.py, tests/test_movement.py | covers: AC2, AC3 | gate: ./scripts/gate.sh | after: T001
- T003 Generate wall, pillar, door, floor and ceiling textures in code | files: game/textures.py, tests/test_textures.py | covers: AC4 | gate: ./scripts/gate.sh | after: T002
- T004 Generate enemy, pickup and projectile sprites in code | files: game/sprites.py, tests/test_sprites.py | covers: AC4 | gate: ./scripts/gate.sh | after: T003
- T005 Implement the DDA raycast computation with door occlusion and a z-buffer | files: game/renderer.py, tests/test_renderer.py | covers: AC1 | gate: ./scripts/gate.sh | after: T004
- T006 Render floor and ceiling textures into the frame buffer | files: game/renderer.py, tests/test_renderer.py | covers: AC1 | gate: ./scripts/gate.sh | after: T005
- T007 Render billboarded sprites with z-buffer occlusion | files: game/renderer.py, tests/test_renderer.py | covers: AC1 | gate: ./scripts/gate.sh | after: T006
- T008 Implement game entities: player state, pickups and doors | files: game/entities.py, tests/test_entities.py | covers: AC7, AC8 | gate: ./scripts/gate.sh | after: T007
- T009 Implement combat and enemy AI: firing, damage, enemy attacks, death | files: game/entities.py, tests/test_combat.py | covers: AC6 | gate: ./scripts/gate.sh | after: T008
- T010 Generate sound effects and the music loop in code | files: game/audio.py, tests/test_audio.py | covers: AC9 | gate: ./scripts/gate.sh | after: T009
- T011 Implement the ESC menu state machine (pause, restart, quit) | files: game/menu.py, tests/test_menu.py | covers: AC10 | gate: ./scripts/gate.sh | after: T010
- T012 Wire the pygame window, keyboard and mouse input, the game loop, the smoke run, and extend the gate | files: game/main.py, game/__main__.py, pyproject.toml, scripts/gate.sh, tests/test_smoke.py | covers: AC1, AC2 | gate: ./scripts/gate.sh | after: T011

Notes for the builders (these are guidance, not tasks):

- Note (T001): copy the 24x24 grid from spec.md ("Level layout") into
  `game/map.py` verbatim, including the four `D` door cells; add
  `enemy_placements()` and `pickup_placements()` returning the tables from
  spec.md; `tests/test_map.py` compares the parsed grid and both placement
  tables to the spec tables and checks `is_wall` for a `#`, a `P` and a `.`
  cell and `is_door` for a `D` cell.
- Note (T002): clamp the per-step displacement below one cell and test movement
  into every wall cell of the level (no pass-through, sliding allowed); treat a
  closed door cell as solid for collision; test that a mouse delta changes the
  facing angle proportionally.
- Note (T003): also add the repo scan that asserts no image asset files
  (`*.png *.jpg *.jpeg *.bmp *.gif *.svg`) exist anywhere in the repo.
- Note (T004): sprites use a transparency sentinel colour; keep every design
  original and geometric (no copied game assets).
- Note (T005, T006, T007): all three edit `game/renderer.py` and
  `tests/test_renderer.py`; they run strictly in sequence (T006 after T005,
  T007 after T006), so they never conflict. T005 casts walls and closed doors
  and fills the z-buffer; T006 adds per-pixel floor/ceiling casting; T007 adds
  billboarded sprite drawing with z-buffer occlusion.
- Note (T008): `entities.py` holds the state and `step()`; pickups are collected
  on overlap (health capped at 100, ammo capped at 100) and removed; a closed
  door blocks movement and line of sight and opens permanently on use within
  range.
- Note (T009): `fire()` is an instant hitscan along the facing direction that
  damages the first enemy not occluded by a wall or closed door within 12
  cells; the Shimmer fires spark projectiles and the Rumbler damages on
  contact; player health reaching 0 sets the dead state.
- Note (T010): audio buffers are 16-bit signed integers at 22050 Hz built with
  the `array` module; also add the repo scan that asserts no audio asset files
  (`*.wav *.mp3 *.ogg *.mod *.it *.xm *.flac`) exist anywhere in the repo.
- Note (T011): the menu is a pure-Python state machine (no pygame import); ESC
  toggles pause; Restart resets all game state; Quit ends the game; when dead,
  only Restart and Quit are offered.
- Note (T012): add `pygame-ce` to `pyproject.toml`, append the smoke line to
  `scripts/gate.sh`, and never remove or weaken an existing gate line; the
  smoke run renders 10 frames and generates every audio buffer, degrading
  gracefully (no sound) if the mixer cannot initialise headless.