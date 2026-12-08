"""T005: DDA raycast + door occlusion + z-buffer.

Expected values are hand-computed from the approved level grid (spec.md
"Level layout") and the module's geometry (60-degree FOV camera plane,
perpendicular-distance DDA). Axis-aligned rays are exact in binary floating
point; rays through cos/sin of non-axis angles use pytest.approx with a tight
tolerance because of ~1e-16 platform noise. Angle convention matches
game.movement: degrees, 0 = east (+x), increasing clockwise (screen y grows
downward).
"""

import pytest

from game import renderer

# The player start cell centre, in the start room (spec.md: S at (3,3)).
START = (3.5, 3.5)
W = 320
H = 240
CENTER = W // 2  # 160, the middle column (camera_x == 0)


# --- DDA raycast: perpendicular distance is correct -------------------


def test_center_ray_facing_east_hits_closed_door_at_perp_4_5():
    # DDA: facing east from (3.5,3.5), the closed door (8,3) blocks the centre
    # ray at its west face (x=8.0); perpendicular distance = 8.0 - 3.5 = 4.5.
    hit = renderer.cast_rays(START, 0.0, W)[CENTER]
    assert hit.perp == pytest.approx(4.5, abs=1e-9)
    assert hit.cell == "D"
    assert hit.side == 0  # x-side (vertical face)
    assert (hit.map_x, hit.map_y) == (8, 3)
    assert hit.wall_x == pytest.approx(0.5, abs=1e-9)  # head-on -> face centre


def test_open_door_does_not_occlude_ray_continues_to_pillar():
    # Door occlusion: with (8,3) open, the centre ray passes through and hits
    # the pillar (12,3) at its west face; perp = 12.0 - 3.5 = 8.5.
    hit = renderer.cast_rays(START, 0.0, W, open_doors={(8, 3)})[CENTER]
    assert hit.perp == pytest.approx(8.5, abs=1e-9)
    assert hit.cell == "P"
    assert (hit.map_x, hit.map_y) == (12, 3)


def test_facing_west_hits_wall_at_perp_2_5():
    # DDA: facing west from (3.5,3.5), the wall (0,3) blocks at its east face
    # (x=1.0); perp = 3.5 - 1.0 = 2.5.
    hit = renderer.cast_rays(START, 180.0, W)[CENTER]
    assert hit.perp == pytest.approx(2.5, abs=1e-9)
    assert hit.cell == "#"
    assert (hit.map_x, hit.map_y) == (0, 3)


def test_facing_north_hits_wall_at_perp_2_5_on_y_side():
    # DDA: facing north from (3.5,3.5), the wall (3,0) blocks at its south face
    # (y=1.0); perp = 3.5 - 1.0 = 2.5, on the y-side.
    hit = renderer.cast_rays(START, 270.0, W)[CENTER]
    assert hit.perp == pytest.approx(2.5, abs=1e-9)
    assert hit.cell == "#"
    assert hit.side == 1  # y-side (horizontal face)
    assert (hit.map_x, hit.map_y) == (3, 0)


def test_diagonal_ray_perp_is_projection_onto_facing_not_euclidean():
    # Fisheye correction: facing south-east (45 deg) from (3.5,3.5), the centre
    # ray hits wall (6,6). The perpendicular distance is the projection of the
    # hit onto the facing direction, 2.5*sqrt(2) = 3.5355339059327378.
    hit = renderer.cast_rays(START, 45.0, W)[CENTER]
    assert hit.perp == pytest.approx(3.5355339059327378, abs=1e-9)
    assert hit.cell == "#"
    assert (hit.map_x, hit.map_y) == (6, 6)


def test_flat_wall_gives_constant_perp_across_all_columns():
    # Fisheye correction: facing north at the flat row-0 wall, every column is
    # the same perpendicular distance (2.5). A Euclidean (non-corrected)
    # distance would grow toward the screen edges.
    hits = renderer.cast_rays(START, 270.0, W)
    for hit in hits:
        assert hit.perp == pytest.approx(2.5, abs=1e-9)


def test_close_wall_boundary_perp_is_small():
    # Boundary: player one cell from the closed door (8,3). From (7.5,3.5)
    # facing east, the door west face is at x=8.0; perp = 8.0 - 7.5 = 0.5.
    hit = renderer.cast_rays((7.5, 3.5), 0.0, W)[CENTER]
    assert hit.perp == pytest.approx(0.5, abs=1e-9)
    assert hit.cell == "D"


def test_every_column_hits_a_wall_in_the_enclosed_level():
    # The approved level is fully enclosed, so no ray escapes: every column
    # returns a hit for every facing tested.
    for angle in (0.0, 45.0, 90.0, 180.0, 270.0, 315.0):
        hits = renderer.cast_rays(START, angle, W)
        assert len(hits) == W
        assert all(hit is not None for hit in hits)


def test_angle_360_behaves_like_angle_0():
    # Edge: angles wrap. 360 deg == 0 deg (east).
    a = renderer.cast_rays(START, 0.0, W)[CENTER]
    b = renderer.cast_rays(START, 360.0, W)[CENTER]
    assert b.perp == pytest.approx(a.perp, abs=1e-9)
    assert b.cell == a.cell


def test_open_doors_accepts_any_collection_type():
    # open_doors may be a list, set, tuple or frozenset; all must occlude the
    # same way (the door (8,3) opens, the ray reaches the pillar at 8.5).
    for od in ([(8, 3)], {(8, 3)}, ((8, 3),), frozenset({(8, 3)})):
        hit = renderer.cast_rays(START, 0.0, W, open_doors=od)[CENTER]
        assert hit.cell == "P"
        assert hit.perp == pytest.approx(8.5, abs=1e-9)


# --- z-buffer for sprite occlusion ------------------------------------


def test_z_buffer_has_one_perp_per_column():
    # z-buffer: render_frame returns a z-buffer with one perpendicular distance
    # per column; the centre column matches the closed-door distance (4.5).
    _, z = renderer.render_frame(START, 0.0, W, H)
    assert len(z) == W
    assert z[CENTER] == pytest.approx(4.5, abs=1e-9)


def test_z_buffer_is_flat_for_a_flat_wall():
    # z-buffer fisheye correction: facing the flat row-0 wall, every column's
    # z-buffer entry is the same perpendicular distance (2.5).
    _, z = renderer.render_frame(START, 270.0, W, H)
    for value in z:
        assert value == pytest.approx(2.5, abs=1e-9)


def test_z_buffer_reflects_door_occlusion():
    # z-buffer + door occlusion: closing the door pulls the centre depth from
    # 8.5 (open, pillar behind) to 4.5 (closed door). A sprite at distance 6
    # would be occluded by the closed door (6 > 4.5) but visible through the
    # open one (6 < 8.5).
    _, z_closed = renderer.render_frame(START, 0.0, W, H)
    _, z_open = renderer.render_frame(START, 0.0, W, H, open_doors={(8, 3)})
    assert z_closed[CENTER] == pytest.approx(4.5, abs=1e-9)
    assert z_open[CENTER] == pytest.approx(8.5, abs=1e-9)


# --- frame buffer (AC1: renders frames) -------------------------------


def test_frame_is_height_rows_of_width_rgb_tuples():
    # AC1: render_frame produces a headless RGB frame buffer.
    frame, _ = renderer.render_frame(START, 0.0, W, H)
    assert len(frame) == H
    assert all(len(row) == W for row in frame)
    for row in frame:
        for pixel in row:
            assert len(pixel) == 3
            assert all(isinstance(c, int) and 0 <= c <= 255 for c in pixel)


def test_wall_strip_is_centered_with_background_above_below():
    # AC1: the centre column of an east-facing view (closed door ahead) shows a
    # wall strip through the middle of the screen and background at top and
    # bottom (the strip is ~53 px tall, centred, so rows 0 and 239 are void).
    frame, _ = renderer.render_frame(START, 0.0, W, H)
    assert frame[H // 2][CENTER] != renderer.BACKGROUND
    assert frame[0][CENTER] == renderer.BACKGROUND
    assert frame[H - 1][CENTER] == renderer.BACKGROUND


def test_wall_strip_uses_the_cell_colour():
    # AC1: the renderer distinguishes cell types. Facing east (closed door) the
    # screen centre is the door colour; facing west (wall) it is the wall colour.
    door_frame, _ = renderer.render_frame(START, 0.0, W, H)
    wall_frame, _ = renderer.render_frame(START, 180.0, W, H)
    assert door_frame[H // 2][CENTER] == renderer.CELL_COLOURS["D"]
    assert wall_frame[H // 2][CENTER] == renderer.CELL_COLOURS["#"]


def test_closer_wall_produces_taller_strip_than_farther_wall():
    # AC1 geometry: a nearer wall subtends a taller strip. Facing west the wall
    # is at perp 2.5; facing east the door is at perp 4.5. The west view must
    # paint more non-background pixels in the centre column.
    west, _ = renderer.render_frame(START, 180.0, W, H)
    east, _ = renderer.render_frame(START, 0.0, W, H)
    west_count = sum(1 for y in range(H) if west[y][CENTER] != renderer.BACKGROUND)
    east_count = sum(1 for y in range(H) if east[y][CENTER] != renderer.BACKGROUND)
    assert west_count > east_count