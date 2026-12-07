"""AC3: a body of radius r never overlaps a wall cell or a closed door cell.

The tests place bodies at hand-computed positions next to specific cells of
the approved level and assert the concrete overlap result. Closed doors are
solid; a door listed in open_doors is passable.
"""

import pytest

from game import collision
from game import map as level

R = 0.3  # the player body radius used by the game

WALL_CELLS = tuple(
    (x, y)
    for y, row in enumerate(level.GRID)
    for x, ch in enumerate(row)
    if ch in "#P"
)

# Wall cells the player can actually stand next to: those with at least one
# floor ('.' or 'S') neighbour. Interior and border walls have none.
ADJACENT_WALL_CELLS = tuple(
    (x, y)
    for (x, y) in WALL_CELLS
    if any(
        not level.is_wall(x + dx, y + dy) and not level.is_door(x + dx, y + dy)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
    )
)


# --- walls ---------------------------------------------------------------


def test_body_center_inside_wall_cell_overlaps():
    # AC3: a body whose center is inside a '#' cell overlaps it.
    assert collision.overlaps_solid(0.5, 0.5, R) is True


def test_body_center_inside_pillar_cell_overlaps():
    # AC3: pillar cells ('P') are walls too: (12, 3) is a pillar.
    assert collision.overlaps_solid(12.5, 3.5, R) is True


def test_body_center_in_floor_cell_clear_of_walls_does_not_overlap():
    # AC3: the start cell (3, 3) is floor; a body at its center with radius
    # 0.3 is far from every solid cell (the nearest face is 2.5 units away).
    assert collision.overlaps_solid(3.5, 3.5, R) is False


def test_body_touching_wall_face_exactly_does_not_overlap():
    # Edge case: distance exactly equal to the radius is touching, not
    # overlapping. Wall cell (7, 2) is '#'; its west face is x = 7.0. A
    # body at (6.5, 2.5) with radius 0.5 touches that face exactly, and
    # (7, 2) is inside the scan range, so this pins the strict inequality:
    # touching must NOT count as overlap (sliding along a wall depends on
    # it). 0.5 and 0.25 are exact in binary floating point.
    assert collision.overlaps_solid(6.5, 2.5, 0.5) is False


def test_body_just_past_touching_wall_face_overlaps():
    # Edge case: one hundredth of a unit past the touching distance is an
    # overlap. Body at (1.29, 3.5), radius 0.3, wall face at x = 1.0.
    assert collision.overlaps_solid(1.29, 3.5, R) is True


def test_body_in_corner_between_two_walls_overlaps():
    # AC3: cell (7, 1) is '#' and cell (7, 0) is '#'; a body at (7.5, 1.5)
    # with radius 0.3 overlaps both.
    assert collision.overlaps_solid(7.5, 1.5, R) is True


def test_body_out_of_bounds_is_solid():
    # Edge case: out-of-bounds coordinates read as wall, so a body there
    # always overlaps (the level is enclosed; this never happens in play).
    assert collision.overlaps_solid(-1.0, -1.0, R) is True
    assert collision.overlaps_solid(24.5, 12.5, R) is True


# --- doors --------------------------------------------------------------


def test_closed_door_cell_is_solid():
    # AC3 / tasks note: a closed door cell ('D' at (8, 3)) is solid.
    assert collision.overlaps_solid(8.5, 3.5, R) is True


def test_open_door_cell_is_passable():
    # AC3: with (8, 3) listed in open_doors, a body at its center does not
    # overlap; the neighbouring floor cells are still clear.
    assert collision.overlaps_solid(8.5, 3.5, R, open_doors=((8, 3),)) is False
    assert collision.overlaps_solid(7.5, 3.5, R, open_doors=((8, 3),)) is False


def test_only_listed_doors_open():
    # Edge case: opening (8, 3) does not open the other three doors.
    # (19, 5), (14, 11) and (15, 11) stay solid.
    open_doors = ((8, 3),)
    assert collision.overlaps_solid(19.5, 5.5, R, open_doors=open_doors) is True
    assert collision.overlaps_solid(14.5, 11.5, R, open_doors=open_doors) is True
    assert collision.overlaps_solid(15.5, 11.5, R, open_doors=open_doors) is True


# --- every wall cell of the level --------------------------------------


@pytest.mark.parametrize("wx,wy", WALL_CELLS)
def test_ac3_body_at_center_of_every_wall_cell_overlaps(wx, wy):
    # AC3: for every wall cell of the level (all 236 of them), a body
    # centered in that cell overlaps it — the collision test covers the
    # whole grid, not samples.
    assert collision.overlaps_solid(wx + 0.5, wy + 0.5, R) is True


def test_ac3_there_are_adjacent_wall_cells_to_test():
    # Sanity: the adjacency test below is not vacuously empty.
    assert len(ADJACENT_WALL_CELLS) > 0


@pytest.mark.parametrize("wx,wy", ADJACENT_WALL_CELLS)
def test_ac3_body_next_to_every_reachable_wall_cell_does_not_overlap(wx, wy):
    # AC3: a body standing one radius (plus a hair of float margin) away
    # from a wall cell's face, on the floor side, does not overlap it —
    # the collision test has no false positives at reachable positions.
    # Only wall cells with a floor ('.' or 'S') neighbour are covered:
    # interior and border walls can never be stood next to. The margin
    # keeps the assertion robust against the float representation of
    # 0.5 + 0.3; the exact-touching boundary is pinned by the
    # hand-computed tests above.
    eps = 1e-6
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = wx + dx, wy + dy
        if not level.is_wall(nx, ny) and not level.is_door(nx, ny):
            bx = wx + 0.5 + dx * (0.5 + R + eps)
            by = wy + 0.5 + dy * (0.5 + R + eps)
            assert collision.overlaps_solid(bx, by, R) is False
            return
    pytest.fail(f"wall cell ({wx}, {wy}) has no floor neighbour")
