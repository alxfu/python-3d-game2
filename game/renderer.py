"""DDA raycast renderer: walls, closed doors and the z-buffer.

Pure Python, no window or audio dependency (AGENTS.md). ``cast_rays`` and
``render_frame`` return plain Python data (RGB tuples / floats), so the whole
renderer is unit-testable headless.

T005 scope: cast walls and closed doors, fill the per-column z-buffer, and
draw the wall strips into a frame buffer with flat per-cell colours. Floor and
ceiling casting (T006) and billboarded sprites (T007) are out of scope; the
flat colours stand in for the T003 textures until those branches are merged.

Angle convention matches ``game.movement``: degrees, 0 = east (+x), increasing
clockwise because screen y grows downward.
"""

import math
from typing import NamedTuple

from game import map as level

DEFAULT_WIDTH = 320
DEFAULT_HEIGHT = 240
DEFAULT_FOV_DEG = 60.0

# Flat placeholder colours per cell type. The real textures (game.textures,
# T003) are not in this branch yet; T006 wires texture sampling in.
CELL_COLOURS = {
    "#": (96, 112, 128),   # wall - steel blue
    "P": (176, 128, 64),   # pillar - amber
    "D": (64, 128, 128),   # door - teal
}
BACKGROUND = (16, 16, 24)  # void above/below the wall strip (floor/ceiling = T006)

# Safety bound on DDA steps. The level is enclosed by walls, so a ray always
# hits well within this; the bound only guards against a degenerate ray.
_MAX_STEPS = 4 * (level.WIDTH + level.HEIGHT)


class RayHit(NamedTuple):
    """One screen column's ray hit."""

    perp: float    # perpendicular distance to the hit face (fisheye-corrected)
    cell: str      # '#' | 'P' | 'D'
    wall_x: float  # fractional texture coordinate along the face, in [0, 1)
    side: int      # 0 = x-side (vertical face), 1 = y-side (horizontal face)
    map_x: int
    map_y: int


def _solid(x, y, open_set):
    """True if cell (x, y) blocks a ray: a wall/pillar, or a closed door."""
    if level.is_wall(x, y):
        return True
    if level.is_door(x, y):
        return (x, y) not in open_set
    return False


def _cell_char(x, y):
    """The grid character at (x, y); out of bounds reads as wall '#'."""
    if 0 <= y < level.HEIGHT and 0 <= x < level.WIDTH:
        return level.GRID[y][x]
    return "#"


def _cast_one(px, py, ray_x, ray_y, open_set):
    """DDA-step one ray from (px, py) along (ray_x, ray_y).

    Returns a RayHit for the first solid cell the ray enters, or None if it
    never hits one within ``_MAX_STEPS``. The perpendicular distance is the
    projection of the hit onto the ray direction, which keeps walls free of
    the fisheye distortion a raw Euclidean distance would introduce.
    """
    map_x, map_y = math.floor(px), math.floor(py)
    delta_x = abs(1.0 / ray_x) if ray_x != 0 else math.inf
    delta_y = abs(1.0 / ray_y) if ray_y != 0 else math.inf
    if ray_x < 0:
        step_x = -1
        side_x = (px - map_x) * delta_x
    else:
        step_x = 1
        side_x = (map_x + 1 - px) * delta_x
    if ray_y < 0:
        step_y = -1
        side_y = (py - map_y) * delta_y
    else:
        step_y = 1
        side_y = (map_y + 1 - py) * delta_y

    for _ in range(_MAX_STEPS):
        if side_x < side_y:
            side_x += delta_x
            map_x += step_x
            side = 0
        else:
            side_y += delta_y
            map_y += step_y
            side = 1
        if _solid(map_x, map_y, open_set):
            break
    else:
        return None

    if side == 0:
        perp = (map_x - px + (1 - step_x) / 2) / ray_x
        wall_x = py + perp * ray_y
    else:
        perp = (map_y - py + (1 - step_y) / 2) / ray_y
        wall_x = px + perp * ray_x
    return RayHit(
        perp=perp,
        cell=_cell_char(map_x, map_y),
        wall_x=wall_x - math.floor(wall_x),
        side=side,
        map_x=map_x,
        map_y=map_y,
    )


def cast_rays(pos, angle_deg, width=DEFAULT_WIDTH, fov_deg=DEFAULT_FOV_DEG,
              open_doors=()):
    """Cast one DDA ray per screen column; return a list of RayHit (or None).

    pos: (x, y) world-cell floats. angle_deg: facing in degrees, 0 = east,
    increasing clockwise (screen y grows downward). The rays spread across a
    camera plane of ``fov_deg`` total field of view, centred on the facing.
    open_doors: door cells that are open; every other door cell occludes.
    """
    open_set = frozenset(open_doors)
    rad = math.radians(angle_deg)
    dir_x, dir_y = math.cos(rad), math.sin(rad)
    half = math.tan(math.radians(fov_deg) / 2)
    plane_x, plane_y = -math.sin(rad) * half, math.cos(rad) * half
    hits = []
    for x in range(width):
        camera_x = 2.0 * x / width - 1.0
        ray_x = dir_x + plane_x * camera_x
        ray_y = dir_y + plane_y * camera_x
        hits.append(_cast_one(pos[0], pos[1], ray_x, ray_y, open_set))
    return hits


def render_frame(pos, angle_deg, width=DEFAULT_WIDTH, height=DEFAULT_HEIGHT,
                 fov_deg=DEFAULT_FOV_DEG, open_doors=()):
    """Render walls into an RGB frame buffer; return (frame, z_buffer).

    frame: list of ``height`` rows; ``frame[y][x]`` is an (r, g, b) tuple.
    z_buffer: list of ``width`` floats — the perpendicular distance to the wall
    in each column, the depth buffer sprite occlusion (T007) tests against.
    """
    hits = cast_rays(pos, angle_deg, width, fov_deg, open_doors)
    frame: list[list[tuple[int, int, int]]] = [
        [BACKGROUND] * width for _ in range(height)
    ]
    z_buffer: list[float] = []
    for x, hit in enumerate(hits):
        if hit is None:
            z_buffer.append(math.inf)
            continue
        z_buffer.append(hit.perp)
        colour = CELL_COLOURS[hit.cell]
        line_height = height / hit.perp
        draw_start = max(0, int((height - line_height) / 2))
        draw_end = min(height, int((height + line_height) / 2))
        for y in range(draw_start, draw_end):
            frame[y][x] = colour
    return frame, z_buffer