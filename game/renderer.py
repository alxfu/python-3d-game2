"""DDA raycast renderer: walls, closed doors, floor/ceiling and the z-buffer.

Pure Python, no window or audio dependency (AGENTS.md). ``cast_rays`` and
``render_frame`` return plain Python data (RGB tuples / floats), so the whole
renderer is unit-testable headless.

T005 casts walls and closed doors and fills the per-column z-buffer. T006 adds
per-pixel floor/ceiling casting (row-distance method) and samples the T003
code-computed textures for walls, floor and ceiling. T007 adds billboarded
sprites (``draw_sprites``) drawn with z-buffer occlusion.

Angle convention matches ``game.movement``: degrees, 0 = east (+x), increasing
clockwise because screen y grows downward.
"""

import math
from typing import NamedTuple

from game import map as level
from game import sprites, textures

DEFAULT_WIDTH = 320
DEFAULT_HEIGHT = 240
DEFAULT_FOV_DEG = 60.0

# Cell type -> texture name (game.textures). Walls, pillars and doors each
# sample their own code-computed texture (T003); no image file is read.
CELL_TEXTURES = {
    "#": "wall",
    "P": "pillar",
    "D": "door",
}
BACKGROUND = (16, 16, 24)  # void fallback: horizon row of a ray that hits nothing

# Textures are generated once and cached across frames (game.textures.get
# recomputes on every call; the renderer caches so a frame does not regenerate).
_tex_cache = {}


def _tex(name):
    """Return the named texture grid, cached after the first generation."""
    if name not in _tex_cache:
        _tex_cache[name] = textures.get(name)
    return _tex_cache[name]


# Sprites are generated once and cached across frames, for the same reason.
_sprite_cache = {}


def _sprite(name):
    """Return the named sprite grid, cached after the first generation."""
    if name not in _sprite_cache:
        _sprite_cache[name] = sprites.sprite(name)
    return _sprite_cache[name]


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
    """Render walls, floor and ceiling into an RGB frame buffer.

    frame: list of ``height`` rows; ``frame[y][x]`` is an (r, g, b) tuple.
    z_buffer: list of ``width`` floats — the perpendicular distance to the wall
    in each column, the depth buffer sprite occlusion (T007) tests against.

    Walls and closed doors are drawn as textured strips (T005 geometry, T003
    textures). Below and above each strip the floor and ceiling are cast per
    pixel with the row-distance method and sampled from the floor/ceiling
    textures (T006).
    """
    hits = cast_rays(pos, angle_deg, width, fov_deg, open_doors)

    # Per-column wall geometry: the strip's row span, perpendicular distance,
    # texture name and fractional texture column. None where a ray hits nothing.
    strips: list = []
    z_buffer: list[float] = []
    for hit in hits:
        if hit is None:
            z_buffer.append(math.inf)
            strips.append(None)
            continue
        z_buffer.append(hit.perp)
        line_height = height / hit.perp
        draw_start = max(0, int((height - line_height) / 2))
        draw_end = min(height, int((height + line_height) / 2))
        strips.append((draw_start, draw_end, hit.perp,
                       CELL_TEXTURES[hit.cell], hit.wall_x))

    frame: list[list[tuple[int, int, int]]] = [
        [BACKGROUND] * width for _ in range(height)
    ]

    # Floor and ceiling casting (row-distance method). For each screen row the
    # perpendicular distance to the floor/ceiling plane gives the world step
    # across the camera plane; every pixel the wall strips do not cover samples
    # the floor (below the horizon) or ceiling (above) texture at its world
    # position. The horizon row (p == 0) is left to the wall strips.
    rad = math.radians(angle_deg)
    dir_x, dir_y = math.cos(rad), math.sin(rad)
    half = math.tan(math.radians(fov_deg) / 2)
    plane_x, plane_y = -math.sin(rad) * half, math.cos(rad) * half
    ray0_x, ray0_y = dir_x - plane_x, dir_y - plane_y  # camera_x == -1
    ray1_x, ray1_y = dir_x + plane_x, dir_y + plane_y  # camera_x == +1
    floor_tex = _tex("floor")
    ceil_tex = _tex("ceiling")
    size = textures.SIZE
    for y in range(height):
        p = y - height / 2
        if p == 0:
            continue
        if p > 0:
            row_distance = (0.5 * height) / p
            tex = floor_tex
        else:
            row_distance = (0.5 * height) / -p
            tex = ceil_tex
        step_x = row_distance * (ray1_x - ray0_x) / width
        step_y = row_distance * (ray1_y - ray0_y) / width
        fx = pos[0] + row_distance * ray0_x
        fy = pos[1] + row_distance * ray0_y
        row = frame[y]
        for x in range(width):
            strip = strips[x]
            if strip is not None and strip[0] <= y < strip[1]:
                fx += step_x
                fy += step_y
                continue  # a wall strip covers this pixel
            cx = math.floor(fx)
            cy = math.floor(fy)
            row[x] = tex[int((fy - cy) * size) % size][int((fx - cx) * size) % size]
            fx += step_x
            fy += step_y

    # Wall strips, sampled from each cell's texture (T003).
    for x, strip in enumerate(strips):
        if strip is None:
            continue
        draw_start, draw_end, perp, tex_name, wall_x = strip
        tex = _tex(tex_name)
        line_height = height / perp
        tex_col = int(wall_x * size) % size
        for y in range(draw_start, draw_end):
            tex_row = int((y - draw_start) * size / line_height) % size
            frame[y][x] = tex[tex_row][tex_col]

    return frame, z_buffer


def draw_sprites(frame, z_buffer, pos, angle_deg, sprite_list,
                 width=DEFAULT_WIDTH, height=DEFAULT_HEIGHT,
                 fov_deg=DEFAULT_FOV_DEG):
    """Draw billboarded sprites into ``frame`` with z-buffer occlusion (T007).

    ``frame`` and ``z_buffer`` are the outputs of ``render_frame``; ``frame``
    is mutated in place. ``sprite_list`` is an iterable of ``(name, x, y)``
    where ``name`` is a placement-table string resolved by ``game.sprites``.

    Each sprite is one world cell tall, centred on the horizon, and drawn
    farthest-first so nearer sprites overwrite farther ones. A sprite column
    is drawn only where its depth is strictly less than that column's
    z-buffer entry, so walls and closed doors occlude it. Pixels equal to the
    transparency sentinel are skipped (AC4: the grids are code-computed).
    """
    rad = math.radians(angle_deg)
    dir_x, dir_y = math.cos(rad), math.sin(rad)
    half = math.tan(math.radians(fov_deg) / 2)
    plane_x, plane_y = -math.sin(rad) * half, math.cos(rad) * half
    inv_det = 1.0 / (plane_x * dir_y - dir_x * plane_y)

    # Transform each sprite into camera space; drop those behind the camera.
    billboards: list[tuple[float, float, str]] = []
    for name, sx, sy in sprite_list:
        rel_x = sx - pos[0]
        rel_y = sy - pos[1]
        transform_x = inv_det * (dir_y * rel_x - dir_x * rel_y)
        depth = inv_det * (-plane_y * rel_x + plane_x * rel_y)
        if depth <= 0:
            continue  # behind the camera
        billboards.append((depth, transform_x, name))

    # Draw farthest first so nearer sprites overwrite farther ones.
    billboards.sort(key=lambda b: b[0], reverse=True)

    for depth, transform_x, name in billboards:
        grid = _sprite(name)
        grid_h = len(grid)
        grid_w = len(grid[0])
        screen_x = int((width / 2) * (1 + transform_x / depth))
        sprite_height = abs(int(height / depth))
        if sprite_height <= 0:
            continue  # too far to be visible
        draw_start_y = -sprite_height // 2 + height // 2
        draw_end_y = sprite_height // 2 + height // 2
        quad_start_x = screen_x - sprite_height // 2
        y0 = max(0, draw_start_y)
        y1 = min(height, draw_end_y)
        x0 = max(0, quad_start_x)
        x1 = min(width, quad_start_x + sprite_height)
        for x in range(x0, x1):
            if depth >= z_buffer[x]:
                continue  # a wall or closed door is closer in this column
            tex_x = int((x - quad_start_x) * grid_w / sprite_height) % grid_w
            for y in range(y0, y1):
                tex_y = int((y - draw_start_y) * grid_h / sprite_height) % grid_h
                colour = grid[tex_y][tex_x]
                if colour != sprites.TRANSPARENT:
                    frame[y][x] = colour