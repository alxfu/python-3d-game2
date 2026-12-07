"""AC5: the map module's parsed grid and placement tables equal the approved
tables in specs/002-first-person-combat-level/spec.md ("Level layout") exactly.

The approved tables below are transcribed verbatim from the spec; the tests
compare the module's output against them, not against the module itself.
"""

import game.map as m

# The approved 24x24 grid, copied verbatim from spec.md "Level layout".
APPROVED_GRID = (
    "########################",
    "#......###.........#...#",
    "#......###.........#...#",
    "#..S....D...PP.....#...#",
    "#......###..PP.....#...#",
    "#......###.........D...#",
    "###.######......PP.#...#",
    "###.######......PP.#...#",
    "###.######.........#...#",
    "###.######.........#...#",
    "###.##########..####...#",
    "###.##########DD####...#",
    "###.##########..####...#",
    "###.##########..####...#",
    "#....#.................#",
    "#....#.................#",
    "#....#.................#",
    "#........PP.......PP...#",
    "#....#...PP.......PP...#",
    "#....#.................#",
    "#....#.................#",
    "#....#.................#",
    "######.................#",
    "########################",
)

# The approved enemy table: (x, y, area, type), from spec.md "Enemy placements".
APPROVED_ENEMIES = (
    (12, 2, "central hall", "Shimmer"),
    (16, 4, "central hall", "Rumbler"),
    (14, 8, "central hall", "Shimmer"),
    (8, 16, "south hall", "Rumbler"),
    (14, 20, "south hall", "Shimmer"),
    (20, 18, "south hall", "Rumbler"),
    (21, 6, "east gallery", "Shimmer"),
    (2, 19, "west alcove", "Rumbler"),
)

# The approved pickup table: (x, y, area, kind, effect), from spec.md
# "Pickup placements".
APPROVED_PICKUPS = (
    (5, 1, "start room", "health cell", "+25 health"),
    (17, 2, "central hall", "health cell", "+25 health"),
    (7, 21, "south hall", "health cell", "+25 health"),
    (21, 11, "east gallery", "health cell", "+25 health"),
    (1, 5, "start room", "ammo cell", "+20 ammo"),
    (11, 8, "central hall", "ammo cell", "+20 ammo"),
    (15, 15, "south hall", "ammo cell", "+20 ammo"),
    (20, 3, "east gallery", "ammo cell", "+20 ammo"),
)

# The approved door cells, from the grid and spec.md "Areas and connections".
APPROVED_DOORS = ((8, 3), (19, 5), (14, 11), (15, 11))


def test_ac5_grid_is_24x24_and_equals_approved_layout():
    # AC5: dimensions and every cell equal the approved grid exactly.
    assert len(m.GRID) == 24
    assert all(len(row) == 24 for row in m.GRID)
    assert tuple(m.GRID) == APPROVED_GRID


def test_ac5_enemy_placements_equal_approved_table():
    # AC5: the enemy placement table matches the approved table exactly.
    assert m.enemy_placements() == APPROVED_ENEMIES


def test_ac5_pickup_placements_equal_approved_table():
    # AC5: the pickup placement table matches the approved table exactly.
    assert m.pickup_placements() == APPROVED_PICKUPS


def test_ac5_is_wall_true_for_wall_and_pillar_false_for_floor_and_start():
    # AC5: '#' and 'P' cells are walls; '.' and 'S' cells are walkable floor.
    assert m.is_wall(0, 0) is True  # '#'
    assert m.is_wall(12, 3) is True  # 'P' (central hall pillar)
    assert m.is_wall(1, 1) is False  # '.'
    assert m.is_wall(3, 3) is False  # 'S' (start cell, walkable)


def test_ac5_is_door_true_for_door_cell_false_for_floor():
    # AC5: 'D' cells are doors; floor cells are not.
    assert m.is_door(8, 3) is True
    assert m.is_door(19, 5) is True
    assert m.is_door(1, 1) is False


def test_ac5_start_position_is_approved_cell():
    # AC5: the start cell is (3, 3) per the approved layout.
    assert m.start_position() == (3, 3)


def test_ac5_door_cells_equal_approved_cells():
    # AC5: the four approved door cells, row-major.
    assert m.door_cells() == APPROVED_DOORS


def test_ac5_floor_and_door_counts_match_spec():
    # Spec: "There are 336 floor cells (including S) and 4 door cells."
    floor = sum(1 for row in m.GRID for ch in row if ch in ".S")
    doors = sum(1 for row in m.GRID for ch in row if ch == "D")
    assert floor == 336
    assert doors == 4


def test_ac5_out_of_bounds_is_wall_and_not_door():
    # Edge case: coordinates outside the grid are treated as solid wall,
    # never as floor or door (safe default for the raycaster).
    assert m.is_wall(-1, 0) is True
    assert m.is_wall(24, 0) is True
    assert m.is_wall(0, -1) is True
    assert m.is_wall(0, 24) is True
    assert m.is_door(-1, 0) is False
    assert m.is_door(24, 24) is False