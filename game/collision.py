"""Body-vs-wall/closed-door overlap test.

Pure Python, no window or audio dependency (AGENTS.md). A body is a circle
of the given radius at (x, y); cells are unit squares. Out-of-bounds
coordinates read as wall (see game.map), so a body outside the level always
overlaps. Touching a face exactly (distance == radius) is NOT an overlap,
which lets a body slide along a wall.
"""

import math

from game import map as level


def overlaps_solid(x, y, radius, open_doors=()):
    """True if a body of the given radius at (x, y) overlaps a wall cell
    ('#' or 'P') or a closed door cell ('D' not listed in open_doors).

    open_doors is a collection of (x, y) door cells that are open; every
    other door cell is solid. radius must be positive.
    """
    open_set = frozenset(open_doors)
    r2 = radius * radius
    for cy in range(math.floor(y - radius), math.floor(y + radius) + 1):
        for cx in range(math.floor(x - radius), math.floor(x + radius) + 1):
            if level.is_wall(cx, cy):
                solid = True
            elif level.is_door(cx, cy):
                solid = (cx, cy) not in open_set
            else:
                solid = False
            if not solid:
                continue
            # Closest point of the cell square to the body center.
            px = max(cx, min(x, cx + 1))
            py = max(cy, min(y, cy + 1))
            dx = x - px
            dy = y - py
            if dx * dx + dy * dy < r2:
                return True
    return False
