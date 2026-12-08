"""AC4: enemy, pickup and projectile sprites are code-computed grids of RGB
colors with a transparency sentinel; no image file is read during generation;
and the repo contains no image asset files.

The expected pixel colors below are written out as literals from the approved
designs in plan.md ("game/sprites.py"): Shimmer = violet prism with amber
shard edges, Rumbler = grey-green block construct, health/ammo cells =
glowing diamonds, spark = small violet dot. They are not recomputed from
the module.
"""

import builtins
from pathlib import Path

import pytest

import game.sprites as s

ROOT = Path(__file__).resolve().parent.parent

# The approved sprite names, as used in the spec placement tables.
NAMES = ("Shimmer", "Rumbler", "health cell", "ammo cell", "spark")

# The approved palette, written out as literals.
TRANSPARENT = (0, 0, 0)
VIOLET_DARK = (80, 40, 130)
VIOLET = (122, 60, 190)
VIOLET_LIGHT = (170, 110, 230)
AMBER = (255, 176, 59)
GREY_GREEN_LIGHT = (140, 155, 135)
GREY_GREEN = (110, 125, 105)
GREY_GREEN_DARK = (70, 82, 68)
GREEN_BRIGHT = (140, 255, 160)
GREEN = (60, 200, 90)
GREEN_DARK = (30, 120, 55)
AMBER_BRIGHT = (255, 220, 130)
AMBER_DARK = (200, 130, 40)

# The approved sprite sizes.
SIZES = {"Shimmer": 32, "Rumbler": 32, "health cell": 16, "ammo cell": 16, "spark": 8}


def test_ac4_shimmer_is_a_32x32_violet_prism_with_amber_shard_edges():
    # AC4: the Shimmer sprite is a code-computed 32x32 RGB grid: a violet
    # prism (bright core, dark left facet, violet right facet) with amber
    # shard edges, on a transparent background.
    grid = s.shimmer()
    assert len(grid) == 32
    assert all(len(row) == 32 for row in grid)
    # bright core, well inside the prism
    assert grid[15][15] == VIOLET_LIGHT
    # left facet vs right facet
    assert grid[15][10] == VIOLET_DARK
    assert grid[15][20] == VIOLET
    # amber shard edges: top, bottom, left, right
    assert grid[3][15] == AMBER
    assert grid[28][15] == AMBER
    assert grid[15][6] == AMBER
    assert grid[15][25] == AMBER
    # just outside the diamond: transparent (boundary edge case)
    assert grid[2][15] == TRANSPARENT
    assert grid[29][15] == TRANSPARENT
    assert grid[15][2] == TRANSPARENT
    assert grid[15][29] == TRANSPARENT
    # corners are transparent background
    assert grid[0][0] == TRANSPARENT
    assert grid[31][31] == TRANSPARENT


def test_ac4_rumbler_is_a_32x32_grey_green_block_construct():
    # AC4: the Rumbler sprite is a code-computed 32x32 RGB grid: a light
    # grey-green head with a dark visor band over a grey-green body split by
    # dark seams, on a transparent background.
    grid = s.rumbler()
    assert len(grid) == 32
    assert all(len(row) == 32 for row in grid)
    # head block and its visor band
    assert grid[5][15] == GREY_GREEN_LIGHT
    assert grid[6][15] == GREY_GREEN_DARK
    # body block
    assert grid[12][10] == GREY_GREEN
    # horizontal seam row and vertical seam column
    assert grid[15][10] == GREY_GREEN_DARK
    assert grid[12][15] == GREY_GREEN_DARK
    # bottom edge of the body, then transparent below it (boundary)
    assert grid[27][10] == GREY_GREEN
    assert grid[28][10] == TRANSPARENT
    # outside the construct: transparent
    assert grid[10][24] == TRANSPARENT
    assert grid[3][15] == TRANSPARENT
    assert grid[0][0] == TRANSPARENT


def test_ac4_health_cell_is_a_16x16_green_glowing_diamond():
    # AC4: the health cell sprite is a code-computed 16x16 RGB grid: a green
    # diamond with a bright glowing core, a green body, a dark edge band,
    # on a transparent background.
    grid = s.health_cell()
    assert len(grid) == 16
    assert all(len(row) == 16 for row in grid)
    assert grid[7][7] == GREEN_BRIGHT  # glowing core
    assert grid[7][4] == GREEN  # body between core and edge
    assert grid[7][3] == GREEN_DARK  # diamond edge band
    assert grid[7][1] == TRANSPARENT  # just outside the diamond (boundary)
    assert grid[0][0] == TRANSPARENT  # corner background


def test_ac4_ammo_cell_is_a_16x16_amber_glowing_diamond():
    # AC4: the ammo cell sprite is a code-computed 16x16 RGB grid: an amber
    # diamond with a bright glowing core, an amber body, a dark edge band,
    # on a transparent background.
    grid = s.ammo_cell()
    assert len(grid) == 16
    assert all(len(row) == 16 for row in grid)
    assert grid[7][7] == AMBER_BRIGHT  # glowing core
    assert grid[7][4] == AMBER  # body between core and edge
    assert grid[7][3] == AMBER_DARK  # diamond edge band
    assert grid[7][1] == TRANSPARENT  # just outside the diamond (boundary)
    assert grid[0][0] == TRANSPARENT  # corner background


def test_ac4_spark_is_an_8x8_violet_dot():
    # AC4: the spark projectile sprite is a code-computed 8x8 RGB grid: a
    # small violet dot with a bright core, on a transparent background.
    grid = s.spark()
    assert len(grid) == 8
    assert all(len(row) == 8 for row in grid)
    assert grid[3][3] == VIOLET_LIGHT  # bright core
    assert grid[3][2] == VIOLET  # dot body
    assert grid[3][1] == TRANSPARENT  # just outside the dot (boundary)
    assert grid[0][0] == TRANSPARENT  # corner background


def test_ac4_every_pixel_is_an_rgb_tuple_or_the_transparency_sentinel():
    # AC4: each sprite is a grid of RGB colors; every pixel is either the
    # transparency sentinel or a 3-tuple of ints in 0..255.
    for name in NAMES:
        for row in s.sprite(name):
            for px in row:
                assert px == TRANSPARENT or (
                    isinstance(px, tuple)
                    and len(px) == 3
                    and all(isinstance(c, int) and 0 <= c <= 255 for c in px)
                )


def test_ac4_sprite_lookup_maps_spec_names_to_grids():
    # AC4: sprite() resolves the spec placement-table names to the grids.
    assert s.sprite("Shimmer") == s.shimmer()
    assert s.sprite("Rumbler") == s.rumbler()
    assert s.sprite("health cell") == s.health_cell()
    assert s.sprite("ammo cell") == s.ammo_cell()
    assert s.sprite("spark") == s.spark()
    with pytest.raises(KeyError):
        s.sprite("nonexistent")


def test_ac4_sprites_are_deterministic_pure_functions():
    # AC4: generation is pure computation — the same grid every call.
    assert s.shimmer() == s.shimmer()
    assert s.rumbler() == s.rumbler()
    assert s.health_cell() == s.health_cell()
    assert s.ammo_cell() == s.ammo_cell()
    assert s.spark() == s.spark()


def test_ac4_sprite_generation_reads_no_files(monkeypatch):
    # AC4: sprites are code-computed with no image file read. Opening any
    # file during generation fails the test.
    def no_open(*args, **kwargs):
        raise AssertionError("sprite generation must not read files")

    monkeypatch.setattr(builtins, "open", no_open)
    sizes = {"Shimmer": 32, "Rumbler": 32, "health cell": 16, "ammo cell": 16, "spark": 8}
    for name, size in sizes.items():
        grid = s.sprite(name)
        assert len(grid) == size
        assert all(len(row) == size for row in grid)


def test_ac4_repo_contains_no_image_asset_files():
    # AC4: the repo contains no image asset files anywhere. Dependency and
    # build trees (.venv, __pycache__, ...) are gitignored installs, not repo
    # content, so they are skipped — pygame-ce itself ships example images.
    skip = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache",
            ".worktrees", "node_modules", "build", "dist", "vendor"}
    offenders = []
    for path in ROOT.rglob("*"):
        if skip & set(path.parts):
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".svg"}:
            offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []