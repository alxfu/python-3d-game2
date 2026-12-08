"""AC4: the texture module generates every texture in code as a 64x64 grid of
RGB tuples, with no image file read, and the repo contains no image assets.

The approved designs come from specs/002-first-person-combat-level/plan.md:
wall = vertical stripes (two steel-blue shades), pillar = checkerboard (two
amber shades), door = horizontal bands (two teal shades), floor = subtle grid
(two dark-slate shades), ceiling = subtle grid (two dark-blue shades), and a
muzzle flash tint.
"""

import builtins
import os
from pathlib import Path

import pytest

import game.textures as t

ROOT = Path(__file__).resolve().parent.parent
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".svg"}
SKIP_DIRS = {
    ".git",
    ".venv",
    ".worktrees",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
}


def _pixels(grid):
    return [px for row in grid for px in row]


def _distinct(grid):
    return set(_pixels(grid))


def _is_valid_rgb_grid(grid):
    if len(grid) != 64:
        return False
    for row in grid:
        if len(row) != 64:
            return False
        for px in row:
            if not (isinstance(px, tuple) and len(px) == 3):
                return False
            if not all(isinstance(c, int) and 0 <= c <= 255 for c in px):
                return False
    return True


@pytest.mark.parametrize("name", ["wall", "pillar", "door", "floor", "ceiling", "muzzle"])
def test_ac4_each_texture_is_a_64x64_rgb_grid(name):
    # AC4: every texture is a code-computed 64x64 grid of RGB tuples.
    grid = t.get(name)
    assert _is_valid_rgb_grid(grid), f"{name} is not a 64x64 grid of RGB tuples"


def test_ac4_unknown_texture_name_raises_key_error():
    # AC4: requesting an unknown texture name is an error.
    with pytest.raises(KeyError):
        t.get("nope")


def test_ac4_names_lists_all_six_textures():
    # AC4: the module exposes exactly the six approved textures.
    assert set(t.NAMES) == {"wall", "pillar", "door", "floor", "ceiling", "muzzle"}


def test_ac4_texture_generation_reads_no_files(monkeypatch):
    # AC4: texture generation is pure computation; it reads no files.
    def no_open(*args, **kwargs):
        raise AssertionError("texture generation must not read files")

    monkeypatch.setattr(builtins, "open", no_open)
    for name in t.NAMES:
        assert _is_valid_rgb_grid(t.get(name))


def test_ac4_repo_contains_no_image_asset_files():
    # AC4: the repo contains no image asset files anywhere.
    offenders = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if Path(fn).suffix.lower() in IMAGE_SUFFIXES:
                offenders.append(str(Path(dirpath) / fn))
    assert offenders == []


def test_ac4_wall_is_vertical_stripes_two_steel_blue_shades():
    # AC4 / plan: wall = vertical stripes, two steel-blue shades.
    grid = t.get("wall")
    colors = _distinct(grid)
    assert len(colors) == 2, "wall must use exactly two shades"
    for c in colors:
        assert c[2] > c[1] > c[0], f"wall shade {c} is not steel-blue (b > g > r)"
    # Vertical stripes: color is constant down each column.
    for x in range(64):
        assert grid[0][x] == grid[63][x], f"wall column {x} is not constant"
    # Stripe width 8, alternating with period 16.
    top = [grid[0][x] for x in range(64)]
    assert top[0] == top[7], "stripe width is not 8"
    assert top[0] != top[8], "adjacent stripes are the same shade"
    assert top[0] == top[16], "stripe period is not 16"
    assert top[8] == top[24], "stripe period is not 16"


def test_ac4_pillar_is_checkerboard_two_amber_shades():
    # AC4 / plan: pillar = checkerboard, two amber shades.
    grid = t.get("pillar")
    colors = _distinct(grid)
    assert len(colors) == 2, "pillar must use exactly two shades"
    for c in colors:
        assert c[0] > c[1] > c[2], f"pillar shade {c} is not amber (r > g > b)"
    a = grid[0][0]
    b = grid[0][8]
    assert a != b, "checkerboard must use two distinct shades"
    # Block size 8: within a block the color is constant.
    assert grid[0][0] == grid[0][7]
    assert grid[0][0] == grid[7][0]
    # Neighbouring blocks differ; diagonal blocks match.
    assert grid[0][0] != grid[0][8]
    assert grid[0][0] != grid[8][0]
    assert grid[0][0] == grid[8][8]
    assert grid[0][8] == grid[8][0]
    # The whole grid follows the 8px checkerboard parity.
    for y in range(64):
        for x in range(64):
            expected = a if (x // 8 + y // 8) % 2 == 0 else b
            assert grid[y][x] == expected


def test_ac4_door_is_horizontal_bands_two_teal_shades():
    # AC4 / plan: door = horizontal bands, two teal shades.
    grid = t.get("door")
    colors = _distinct(grid)
    assert len(colors) == 2, "door must use exactly two shades"
    for c in colors:
        assert c[1] > c[0] and c[2] > c[0], f"door shade {c} is not teal (g,b > r)"
    # Horizontal bands: color is constant across each row.
    for y in range(64):
        assert grid[y][0] == grid[y][63], f"door row {y} is not constant"
    # Band height 8, alternating with period 16.
    left = [grid[y][0] for y in range(64)]
    assert left[0] == left[7], "band height is not 8"
    assert left[0] != left[8], "adjacent bands are the same shade"
    assert left[0] == left[16], "band period is not 16"
    assert left[8] == left[24], "band period is not 16"


def test_ac4_floor_is_subtle_grid_two_dark_slate_shades():
    # AC4 / plan: floor = subtle grid, two dark-slate shades.
    grid = t.get("floor")
    colors = _distinct(grid)
    assert len(colors) == 2, "floor must use exactly two shades"
    for c in colors:
        assert max(c) < 100, f"floor shade {c} is not dark"
        assert c[2] >= c[1] >= c[0], f"floor shade {c} is not slate (b >= g >= r)"
    c1, c2 = tuple(colors)
    assert max(abs(a - b) for a, b in zip(c1, c2)) <= 40, "floor shades are not subtle"
    # Grid lines every 16 px; the corner (0,0) is on a line.
    line_color = grid[0][0]
    base_color = grid[1][1]
    assert line_color != base_color, "grid line and base must differ"
    for y in range(64):
        for x in range(64):
            expected = line_color if (x % 16 == 0 or y % 16 == 0) else base_color
            assert grid[y][x] == expected


def test_ac4_ceiling_is_subtle_grid_two_dark_blue_shades():
    # AC4 / plan: ceiling = subtle grid, two dark-blue shades.
    grid = t.get("ceiling")
    colors = _distinct(grid)
    assert len(colors) == 2, "ceiling must use exactly two shades"
    for c in colors:
        assert max(c) < 100, f"ceiling shade {c} is not dark"
        assert c[2] > c[1] > c[0], f"ceiling shade {c} is not dark-blue (b > g > r)"
    c1, c2 = tuple(colors)
    assert max(abs(a - b) for a, b in zip(c1, c2)) <= 40, "ceiling shades are not subtle"
    line_color = grid[0][0]
    base_color = grid[1][1]
    assert line_color != base_color, "grid line and base must differ"
    for y in range(64):
        for x in range(64):
            expected = line_color if (x % 16 == 0 or y % 16 == 0) else base_color
            assert grid[y][x] == expected


def test_ac4_muzzle_is_a_warm_flash_tint():
    # AC4 / plan: muzzle = flash tint (warm radial gradient).
    grid = t.get("muzzle")
    for px in _pixels(grid):
        assert px[0] >= px[1] >= px[2], f"muzzle pixel {px} is not warm (r >= g >= b)"
    # Radial flash: the center is brighter than the corners.
    center = grid[32][32]
    corner = grid[0][0]
    assert sum(center) > sum(corner), "muzzle center is not brighter than corner"
