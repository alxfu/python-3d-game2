"""T005/T006/T007: DDA raycast, door occlusion, z-buffer, floor/ceiling
textures and billboarded sprites with z-buffer occlusion.

Expected values are hand-computed from the approved level grid (spec.md
"Level layout") and the module's geometry (60-degree FOV camera plane,
perpendicular-distance DDA, row-distance floor/ceiling casting). Axis-aligned
rays are exact in binary floating point; rays through cos/sin of non-axis
angles use pytest.approx with a tight tolerance because of ~1e-16 platform
noise. Angle convention matches game.movement: degrees, 0 = east (+x),
increasing clockwise (screen y grows downward).
"""

import builtins

import pytest

from game import renderer, textures

# The player start cell centre, in the start room (spec.md: S at (3,3)).
START = (3.5, 3.5)
W = 320
H = 240
CENTER = W // 2  # 160, the middle column (camera_x == 0)

# The code-computed texture palettes (game.textures). The renderer must sample
# these in the right screen region; the sets let the tests assert a pixel is a
# shade of the intended texture without re-deriving the sampling formula.
FLOOR_COLORS = {px for row in textures.get("floor") for px in row}
CEIL_COLORS = {px for row in textures.get("ceiling") for px in row}
WALL_COLORS = {px for row in textures.get("wall") for px in row}
DOOR_COLORS = {px for row in textures.get("door") for px in row}
PILLAR_COLORS = {px for row in textures.get("pillar") for px in row}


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


def test_wall_strip_is_centered_with_ceiling_above_floor_below():
    # AC1: the centre column of an east-facing view (closed door ahead) shows a
    # wall strip through the middle of the screen, ceiling texture at the top
    # and floor texture at the bottom (the strip is ~53 px tall, centred on
    # row 120, so rows 0 and 239 are ceiling/floor, not void).
    frame, _ = renderer.render_frame(START, 0.0, W, H)
    assert frame[H // 2][CENTER] not in FLOOR_COLORS | CEIL_COLORS
    assert frame[0][CENTER] in CEIL_COLORS
    assert frame[H - 1][CENTER] in FLOOR_COLORS


def test_wall_strip_uses_the_cell_texture():
    # AC1: the renderer distinguishes cell types by texture. Facing east (closed
    # door) the screen centre is a door-texture shade; facing west (wall) it is
    # a wall-texture shade.
    door_frame, _ = renderer.render_frame(START, 0.0, W, H)
    wall_frame, _ = renderer.render_frame(START, 180.0, W, H)
    assert door_frame[H // 2][CENTER] in DOOR_COLORS
    assert wall_frame[H // 2][CENTER] in WALL_COLORS


def test_closer_wall_produces_taller_strip_than_farther_wall():
    # AC1 geometry: a nearer wall subtends a taller strip. Facing west the wall
    # is at perp 2.5; facing east the door is at perp 4.5. The west view must
    # paint more wall-texture pixels (neither floor nor ceiling shade) in the
    # centre column than the east view.
    west, _ = renderer.render_frame(START, 180.0, W, H)
    east, _ = renderer.render_frame(START, 0.0, W, H)
    fc = FLOOR_COLORS | CEIL_COLORS
    west_count = sum(1 for y in range(H) if west[y][CENTER] not in fc)
    east_count = sum(1 for y in range(H) if east[y][CENTER] not in fc)
    assert west_count > east_count


# --- T006: floor and ceiling texture casting --------------------------


def test_floor_region_below_the_wall_strip_is_floor_texture():
    # AC1/AC4: below the wall strip the frame is the code-computed floor
    # texture (two dark-slate shades), never the void background.
    frame, _ = renderer.render_frame(START, 0.0, W, H)
    bottom = {frame[H - 1][x] for x in range(W)}
    assert bottom, "bottom row rendered nothing"
    assert bottom <= FLOOR_COLORS, f"bottom row is not floor texture: {bottom}"


def test_ceiling_region_above_the_wall_strip_is_ceiling_texture():
    # AC1/AC4: above the wall strip the frame is the code-computed ceiling
    # texture (two dark-blue shades), never the void background.
    frame, _ = renderer.render_frame(START, 0.0, W, H)
    top = {frame[0][x] for x in range(W)}
    assert top, "top row rendered nothing"
    assert top <= CEIL_COLORS, f"top row is not ceiling texture: {top}"


def test_bottom_center_pixel_is_the_floor_grid_line():
    # Hand-computed: from (3.5,3.5) facing east the bottom-centre pixel casts
    # to floor cell (4,3) at texel (32,32); the floor grid line is (54,60,68).
    frame, _ = renderer.render_frame(START, 0.0, W, H)
    assert frame[H - 1][CENTER] == (54, 60, 68)


def test_top_center_pixel_is_the_ceiling_grid_line():
    # Hand-computed: the top-centre pixel casts to ceiling texel (32,32);
    # the ceiling grid line is (42,50,74).
    frame, _ = renderer.render_frame(START, 0.0, W, H)
    assert frame[0][CENTER] == (42, 50, 74)


def test_floor_and_ceiling_at_a_diagonal_angle():
    # Edge: a 45-degree view casts floor/ceiling across cell diagonals; the
    # top row is still ceiling texture and the bottom row floor texture.
    frame, _ = renderer.render_frame(START, 45.0, W, H)
    assert {frame[0][x] for x in range(W)} <= CEIL_COLORS
    assert {frame[H - 1][x] for x in range(W)} <= FLOOR_COLORS


def test_open_door_reveals_the_pillar_texture():
    # AC1: with the door (8,3) open the centre column shows the pillar texture
    # (amber) instead of the closed door.
    frame, _ = renderer.render_frame(START, 0.0, W, H, open_doors={(8, 3)})
    assert frame[H // 2][CENTER] in PILLAR_COLORS


def test_render_frame_reads_no_files(monkeypatch):
    # AC4: rendering reads no image files; every texture is code-computed.
    def no_open(*args, **kwargs):
        raise AssertionError("render_frame must not read files")

    monkeypatch.setattr(builtins, "open", no_open)
    frame, _ = renderer.render_frame(START, 0.0, W, H)
    assert len(frame) == H


# --- T007: billboarded sprites with z-buffer occlusion -----------------

# Code-computed sprite colours (game.sprites), hand-verified against the
# sprite designs pinned by tests/test_sprites.py. The renderer must paint
# these at the projected screen positions and skip the transparency
# sentinel (0, 0, 0).
HEALTH_CORE = (140, 255, 160)   # health cell bright core (GREEN_BRIGHT)
SHIMMER_CORE = (170, 110, 230)  # shimmer bright core (VIOLET_LIGHT)


def test_sprite_in_front_of_a_wall_is_drawn_at_its_projected_position():
    # AC1: a health cell at (6.5,3.5), 3 cells east of the start, projects to
    # the screen centre (depth 3.0 -> spriteHeight 80, rows 80..159, cols
    # 120..199). Its centre pixel is the bright green core; without the sprite
    # that pixel is the closed-door texture.
    frame, z = renderer.render_frame(START, 0.0, W, H)
    assert frame[H // 2][CENTER] in DOOR_COLORS  # sanity: door behind
    renderer.draw_sprites(frame, z, START, 0.0,
                          [("health cell", 6.5, 3.5)], W, H)
    assert frame[H // 2][CENTER] == HEALTH_CORE


def test_closed_door_occludes_a_sprite_behind_it():
    # Z-buffer occlusion: a health cell at (10.5,3.5) is 7 cells east, behind
    # the closed door (8,3) whose centre-column depth is 4.5. The sprite depth
    # 7.0 > 4.5, so it is hidden and the centre pixel stays door texture.
    frame, z = renderer.render_frame(START, 0.0, W, H)
    renderer.draw_sprites(frame, z, START, 0.0,
                          [("health cell", 10.5, 3.5)], W, H)
    assert frame[H // 2][CENTER] in DOOR_COLORS
    assert frame[H // 2][CENTER] != HEALTH_CORE


def test_open_door_reveals_the_sprite_behind_it():
    # Z-buffer + door state: opening (8,3) pushes the centre depth to 8.5 (the
    # pillar behind), so the sprite at depth 7.0 is now in front and its green
    # core shows at the screen centre.
    frame, z = renderer.render_frame(START, 0.0, W, H, open_doors={(8, 3)})
    renderer.draw_sprites(frame, z, START, 0.0,
                          [("health cell", 10.5, 3.5)], W, H)
    assert frame[H // 2][CENTER] == HEALTH_CORE


def test_sprite_behind_the_camera_is_not_drawn():
    # Edge: a sprite at (1.5,3.5) is behind the player facing east (depth
    # -2.0). It is skipped; the frame is identical to a no-sprite render.
    plain, _ = renderer.render_frame(START, 0.0, W, H)
    frame, z = renderer.render_frame(START, 0.0, W, H)
    renderer.draw_sprites(frame, z, START, 0.0,
                          [("health cell", 1.5, 3.5)], W, H)
    assert frame == plain


def test_transparent_sprite_pixels_show_the_background():
    # AC1/AC4: the health cell's corner texel (0,0) is the transparency
    # sentinel, so the sprite's top-left screen pixel (row 80, col 120) keeps
    # the background, while the opaque centre shows the green core.
    plain, _ = renderer.render_frame(START, 0.0, W, H)
    frame, z = renderer.render_frame(START, 0.0, W, H)
    renderer.draw_sprites(frame, z, START, 0.0,
                          [("health cell", 6.5, 3.5)], W, H)
    assert frame[80][120] == plain[80][120]        # transparent corner
    assert frame[H // 2][CENTER] == HEALTH_CORE     # opaque core


def test_nearer_sprite_is_drawn_over_a_farther_one():
    # AC1 billboarding: a health cell at depth 2.0 and a shimmer at depth 3.0
    # both project to the screen centre. Passed nearest-first, the renderer
    # must still draw farthest-first so the nearer health cell's green core
    # wins the centre pixel (a near-to-far draw would leave it violet).
    frame, z = renderer.render_frame(START, 0.0, W, H)
    renderer.draw_sprites(frame, z, START, 0.0, [
        ("health cell", 5.5, 3.5),   # depth 2.0, nearer
        ("Shimmer", 6.5, 3.5),       # depth 3.0, farther
    ], W, H)
    assert frame[H // 2][CENTER] == HEALTH_CORE


def test_sprite_off_center_is_projected_to_its_screen_column():
    # AC1: a health cell at (16.5,20.0) seen from (14.5,20.5) facing east
    # projects to screen column 90 (depth 2.0, spriteHeight 120), not the
    # centre column. Its centre pixel is the green core; the centre column
    # shows the wall behind, proving the horizontal projection is real.
    pos = (14.5, 20.5)
    frame, z = renderer.render_frame(pos, 0.0, W, H)
    renderer.draw_sprites(frame, z, pos, 0.0,
                          [("health cell", 16.5, 20.0)], W, H)
    assert frame[H // 2][90] == HEALTH_CORE
    assert frame[H // 2][CENTER] != HEALTH_CORE


def test_empty_sprite_list_leaves_the_frame_unchanged():
    # Edge: no sprites -> the frame is exactly the wall/floor render.
    plain, _ = renderer.render_frame(START, 0.0, W, H)
    frame, z = renderer.render_frame(START, 0.0, W, H)
    renderer.draw_sprites(frame, z, START, 0.0, [], W, H)
    assert frame == plain


def test_draw_sprites_reads_no_files(monkeypatch):
    # AC4: drawing sprites reads no image files; the grids are code-computed.
    frame, z = renderer.render_frame(START, 0.0, W, H)

    def no_open(*args, **kwargs):
        raise AssertionError("draw_sprites must not read files")

    monkeypatch.setattr(builtins, "open", no_open)
    renderer.draw_sprites(frame, z, START, 0.0,
                          [("Shimmer", 6.5, 3.5), ("health cell", 5.5, 3.5)],
                          W, H)
    assert len(frame) == H