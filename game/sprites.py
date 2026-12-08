"""Enemy, pickup and projectile sprites, generated in code (AC4).

Every sprite is a code-computed grid of RGB tuples — no image file is read
or written. Pixels equal to TRANSPARENT are background and are skipped by
the renderer. All designs are original geometric shapes per plan.md:

- Shimmer: a floating violet prism (bright core, dark/violet facets) with
  amber shard edges.
- Rumbler: a bulky grey-green stone construct — light head with a dark
  visor band over a seamed grey-green body.
- Health cell: a green glowing diamond.
- Ammo cell: an amber glowing diamond.
- Spark: a small violet dot with a bright core.

Pure Python, no window or audio dependency (AGENTS.md).
"""

# Transparency sentinel: background pixels. Never a valid design colour.
TRANSPARENT = (0, 0, 0)

# Original palette (plan.md designs).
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


def _grid(size, pixel_fn):
    """Build a size x size grid by applying pixel_fn(x, y) to every cell."""
    return tuple(
        tuple(pixel_fn(x, y) for x in range(size)) for y in range(size)
    )


def _diamond(x, y, cx, cy, radius, core_r, edge_r, core, body, edge):
    """Diamond sprite pixel: bright core, body band, dark edge, else clear."""
    d = abs(x - cx) + abs(y - cy)
    if d > radius:
        return TRANSPARENT
    if d <= core_r:
        return core
    if d >= edge_r:
        return edge
    return body


def shimmer():
    """The Shimmer enemy: a floating violet prism with amber shard edges."""
    def pixel(x, y):
        d = abs(x - 15.5) + abs(y - 15.5)
        if d > 13:
            return TRANSPARENT
        if d <= 4:
            return VIOLET_LIGHT  # bright core
        if d >= 10:
            return AMBER  # shard edges
        return VIOLET_DARK if x < 15.5 else VIOLET  # two facets

    return _grid(32, pixel)


def rumbler():
    """The Rumbler enemy: a bulky grey-green stone construct."""
    def pixel(x, y):
        if 12 <= x <= 19 and 4 <= y <= 9:  # head
            if 13 <= x <= 18 and 6 <= y <= 7:
                return GREY_GREEN_DARK  # visor band
            return GREY_GREEN_LIGHT
        if 8 <= x <= 23 and 11 <= y <= 27:  # body
            if y in (15, 20) or x in (15, 16):
                return GREY_GREEN_DARK  # block seams
            return GREY_GREEN
        return TRANSPARENT

    return _grid(32, pixel)


def health_cell():
    """The health pickup: a green glowing diamond."""
    return _grid(16, lambda x, y: _diamond(x, y, 7.5, 7.5, 6, 2, 5,
                                            GREEN_BRIGHT, GREEN, GREEN_DARK))


def ammo_cell():
    """The ammo pickup: an amber glowing diamond."""
    return _grid(16, lambda x, y: _diamond(x, y, 7.5, 7.5, 6, 2, 5,
                                            AMBER_BRIGHT, AMBER, AMBER_DARK))


def spark():
    """The Shimmer's spark projectile: a small violet dot."""
    def pixel(x, y):
        d2 = (x - 3.5) ** 2 + (y - 3.5) ** 2
        if d2 > 6.25:
            return TRANSPARENT
        if d2 <= 1.0:
            return VIOLET_LIGHT  # bright core
        return VIOLET

    return _grid(8, pixel)


# Spec placement-table names -> sprite generators.
_SPRITES = {
    "Shimmer": shimmer,
    "Rumbler": rumbler,
    "health cell": health_cell,
    "ammo cell": ammo_cell,
    "spark": spark,
}


def sprite(name):
    """Return the grid for a sprite named as in the spec placement tables."""
    return _SPRITES[name]()