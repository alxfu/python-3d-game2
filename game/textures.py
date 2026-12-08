"""Code-generated textures: 64x64 grids of RGB tuples, no image files (AC4).

Pure Python computation only — no file is read or written, and no image asset
is loaded. The six designs come from
specs/002-first-person-combat-level/plan.md: wall (vertical stripes, two
steel-blue shades), pillar (checkerboard, two amber shades), door (horizontal
bands, two teal shades), floor (subtle grid, two dark-slate shades), ceiling
(subtle grid, two dark-blue shades), and a muzzle flash tint. All original and
abstract-geometric.
"""

import math

SIZE = 64

# Two steel-blue shades for the wall's vertical stripes (b > g > r).
_WALL_DARK = (54, 74, 96)
_WALL_LIGHT = (82, 106, 132)

# Two amber shades for the pillar's checkerboard (r > g > b).
_PILLAR_DARK = (150, 100, 36)
_PILLAR_LIGHT = (196, 140, 60)

# Two teal shades for the door's horizontal bands (g, b > r).
_DOOR_DARK = (32, 96, 96)
_DOOR_LIGHT = (48, 128, 128)

# Two dark-slate shades for the floor's subtle grid (b >= g >= r, dark).
_FLOOR_BASE = (38, 42, 48)
_FLOOR_LINE = (54, 60, 68)

# Two dark-blue shades for the ceiling's subtle grid (b > g > r, dark).
_CEIL_BASE = (28, 34, 56)
_CEIL_LINE = (42, 50, 74)

# The six texture names, in a stable order.
NAMES = ("wall", "pillar", "door", "floor", "ceiling", "muzzle")


def _wall():
    """Vertical stripes, 8 px wide, alternating two steel-blue shades."""
    return [
        [_WALL_DARK if (x // 8) % 2 == 0 else _WALL_LIGHT for x in range(SIZE)]
        for _ in range(SIZE)
    ]


def _pillar():
    """Checkerboard, 8 px blocks, alternating two amber shades."""
    return [
        [
            _PILLAR_LIGHT if (x // 8 + y // 8) % 2 == 0 else _PILLAR_DARK
            for x in range(SIZE)
        ]
        for y in range(SIZE)
    ]


def _door():
    """Horizontal bands, 8 px tall, alternating two teal shades."""
    return [
        [_DOOR_DARK if (y // 8) % 2 == 0 else _DOOR_LIGHT for x in range(SIZE)]
        for y in range(SIZE)
    ]


def _grid(base, line):
    """A subtle grid: 16 px cells outlined in `line` over a `base` fill."""
    return [
        [line if (x % 16 == 0 or y % 16 == 0) else base for x in range(SIZE)]
        for y in range(SIZE)
    ]


def _floor():
    return _grid(_FLOOR_BASE, _FLOOR_LINE)


def _ceiling():
    return _grid(_CEIL_BASE, _CEIL_LINE)


def _muzzle():
    """Warm radial flash tint: bright amber centre fading to a dark warm edge."""
    centre = (SIZE - 1) / 2
    max_dist = math.hypot(centre, centre)
    grid = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            t = 1.0 - math.hypot(x - centre, y - centre) / max_dist
            row.append((int(40 + 215 * t), int(24 + 176 * t), int(12 + 108 * t)))
        grid.append(row)
    return grid


_GENERATORS = {
    "wall": _wall,
    "pillar": _pillar,
    "door": _door,
    "floor": _floor,
    "ceiling": _ceiling,
    "muzzle": _muzzle,
}


def get(name):
    """Return the named texture as a fresh 64x64 grid of RGB tuples.

    Raises KeyError for an unknown name. Pure computation: no file is read.
    """
    return _GENERATORS[name]()
