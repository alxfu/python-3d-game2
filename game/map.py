"""The approved level: grid, doors, start position and placement tables.

Pure Python, no window or audio dependency (AGENTS.md). The grid is copied
verbatim from specs/002-first-person-combat-level/spec.md, "Level layout".
"""

# The approved 24x24 grid, one world unit per cell. Legend:
#   '#' wall, 'P' pillar wall, 'D' door, '.' floor, 'S' player start.
GRID = (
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

WIDTH = len(GRID[0])
HEIGHT = len(GRID)


def _cell(x, y):
    """Return the character at (x, y); out of bounds reads as wall '#'."""
    if 0 <= y < HEIGHT and 0 <= x < WIDTH:
        return GRID[y][x]
    return "#"


def is_wall(x, y):
    """True for wall ('#') and pillar ('P') cells; out of bounds is a wall."""
    return _cell(x, y) in "#P"


def is_door(x, y):
    """True for door ('D') cells; out of bounds is not a door."""
    return _cell(x, y) == "D"


def start_position():
    """The approved player start cell (3, 3), facing east."""
    return (3, 3)


def door_cells():
    """The four approved door cells as (x, y), row-major."""
    return tuple(
        (x, y) for y, row in enumerate(GRID) for x, ch in enumerate(row) if ch == "D"
    )


def enemy_placements():
    """The approved enemy table: (x, y, area, type), from spec.md."""
    return (
        (12, 2, "central hall", "Shimmer"),
        (16, 4, "central hall", "Rumbler"),
        (14, 8, "central hall", "Shimmer"),
        (8, 16, "south hall", "Rumbler"),
        (14, 20, "south hall", "Shimmer"),
        (20, 18, "south hall", "Rumbler"),
        (21, 6, "east gallery", "Shimmer"),
        (2, 19, "west alcove", "Rumbler"),
    )


def pickup_placements():
    """The approved pickup table: (x, y, area, kind, effect), from spec.md."""
    return (
        (5, 1, "start room", "health cell", "+25 health"),
        (17, 2, "central hall", "health cell", "+25 health"),
        (7, 21, "south hall", "health cell", "+25 health"),
        (21, 11, "east gallery", "health cell", "+25 health"),
        (1, 5, "start room", "ammo cell", "+20 ammo"),
        (11, 8, "central hall", "ammo cell", "+20 ammo"),
        (15, 15, "south hall", "ammo cell", "+20 ammo"),
        (20, 3, "east gallery", "ammo cell", "+20 ammo"),
    )