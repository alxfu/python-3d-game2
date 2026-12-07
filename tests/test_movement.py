"""AC2 + AC3: player movement, turning, mouse look and wall collision.

Expected values are written out explicitly (hand-computed from the module's
tuning: MOVE_SPEED=4.0 cells/s, TURN_SPEED=180 deg/s, MOUSE_SENSITIVITY=0.1
deg/px, MAX_STEP=0.5 cells). Axis-aligned moves are exact in binary floating
point and asserted with ==; diagonal moves use pytest.approx with a tight
tolerance because cos/sin of non-axis angles carry ~1e-16 platform noise.
Angle convention: degrees, 0 = east (+x), increasing clockwise (y down),
normalised into [0, 360).
"""

import pytest

from game import collision, movement
from game import map as level

R = movement.PLAYER_RADIUS  # 0.3, the player body radius


# --- AC2: position changes along the facing direction ------------------


def test_ac2_forward_key_moves_along_facing_east():
    # AC2: forward held, facing east (0 deg): x grows by MOVE_SPEED*dt = 0.4.
    pos, _ = movement.step((3.5, 3.5), 0.0, forward=1, dt=0.1)
    assert pos == (3.9, 3.5)


def test_ac2_forward_key_moves_along_facing_south():
    # AC2: forward held, facing south (90 deg): y grows by 0.4.
    pos, _ = movement.step((3.5, 3.5), 90.0, forward=1, dt=0.1)
    assert pos[0] == pytest.approx(3.5, abs=1e-9)
    assert pos[1] == pytest.approx(3.9, abs=1e-9)


def test_ac2_backward_key_moves_opposite_facing():
    # AC2: backward held, facing east: x shrinks by 0.4.
    pos, _ = movement.step((3.5, 3.5), 0.0, forward=-1, dt=0.1)
    assert pos == (3.1, 3.5)


def test_ac2_no_forward_key_no_movement():
    # Edge: forward=0 moves nothing, even with a facing that would move.
    pos, angle = movement.step((3.5, 3.5), 90.0, forward=0, dt=0.1)
    assert pos == (3.5, 3.5)
    assert angle == 90.0


def test_ac2_diagonal_move_follows_facing_direction():
    # AC2: facing 45 deg (south-east) in the open central hall, a 0.4-cell
    # step moves 0.4*cos45 = 0.28284271247461906 along each axis.
    pos, _ = movement.step((10.5, 1.5), 45.0, forward=1, dt=0.1)
    assert pos[0] == pytest.approx(10.782842712474618, abs=1e-9)
    assert pos[1] == pytest.approx(1.7828427124746191, abs=1e-9)


def test_ac2_per_step_displacement_is_clamped_below_one_cell():
    # tasks note: clamp the per-step displacement below one cell. A full
    # second of walking (4.0 cells raw) is clamped to MAX_STEP = 0.5.
    pos, _ = movement.step((3.5, 3.5), 0.0, forward=1, dt=1.0)
    assert pos == (4.0, 3.5)
    assert pos[0] - 3.5 == 0.5  # exactly MAX_STEP, well below one cell


# --- AC2: turning is a small continuous increment ----------------------


def test_ac2_turn_key_is_a_small_continuous_increment():
    # AC2: holding the right-turn key for 0.1 s rotates the facing by
    # TURN_SPEED * dt = 18 degrees — small, and far below a 90-degree snap.
    _, angle = movement.step((3.5, 3.5), 0.0, turn=1, dt=0.1)
    assert angle == 18.0
    assert angle < 90.0  # not a snap


def test_ac2_turn_accumulates_across_steps():
    # AC2: two consecutive turn steps accumulate (18 + 18 = 36) — turning is
    # continuous, not snapped to a grid of angles.
    _, angle = movement.step((3.5, 3.5), 0.0, turn=1, dt=0.1)
    _, angle = movement.step((3.5, 3.5), angle, turn=1, dt=0.1)
    assert angle == 36.0


def test_ac2_turn_left_decreases_angle_and_wraps():
    # AC2: left turn from 0 deg goes to -18 deg, normalised to 342.
    _, angle = movement.step((3.5, 3.5), 0.0, turn=-1, dt=0.1)
    assert angle == 342.0


def test_ac2_turn_rate_scales_with_dt():
    # AC2: the increment is a rate — half the dt halves the angle.
    _, a1 = movement.step((3.5, 3.5), 0.0, turn=1, dt=0.05)
    assert a1 == 9.0
    _, a2 = movement.step((3.5, 3.5), 0.0, turn=1, dt=0.2)
    assert a2 == 36.0


def test_ac2_angle_wraps_into_0_360():
    # Edge: 350 + 18 = 368 wraps to 8.
    _, angle = movement.step((3.5, 3.5), 350.0, turn=1, dt=0.1)
    assert angle == 8.0


# --- AC2: mouse delta rotates proportionally ---------------------------


def test_ac2_mouse_delta_rotates_proportionally():
    # AC2: MOUSE_SENSITIVITY = 0.1 deg/px: 50 px -> 5 deg, 100 px -> 10 deg.
    # Double the delta, double the angle.
    _, a1 = movement.step((3.5, 3.5), 0.0, mouse_dx=50)
    assert a1 == 5.0
    _, a2 = movement.step((3.5, 3.5), 0.0, mouse_dx=100)
    assert a2 == 10.0


def test_ac2_mouse_left_rotates_negative():
    # Edge: moving the mouse left (negative dx) rotates left: -2.5 -> 357.5.
    _, angle = movement.step((3.5, 3.5), 0.0, mouse_dx=-25)
    assert angle == 357.5


def test_ac2_mouse_and_turn_key_combine():
    # AC2: keyboard turn and mouse look add up in one step: 18 + 5 = 23.
    _, angle = movement.step((3.5, 3.5), 0.0, turn=1, mouse_dx=50, dt=0.1)
    assert angle == 23.0


def test_ac2_turning_does_not_change_position():
    # Turning (key or mouse) never moves the player.
    pos, _ = movement.step((3.5, 3.5), 0.0, turn=1, mouse_dx=50, dt=0.1)
    assert pos == (3.5, 3.5)


# --- AC3: movement collision -------------------------------------------


def test_ac3_step_into_closed_door_is_blocked():
    # AC3 / tasks note: a closed door cell is solid. The player at (7.5, 3.5)
    # (touching the closed door at (8, 3) from the west) cannot step east.
    pos, _ = movement.step((7.5, 3.5), 0.0, forward=1, dt=0.1)
    assert pos == (7.5, 3.5)


def test_ac3_step_through_open_door_is_allowed():
    # AC3: with (8, 3) open, the same step is accepted: 7.5 + 0.4 = 7.9.
    pos, _ = movement.step((7.5, 3.5), 0.0, forward=1, dt=0.1, open_doors=((8, 3),))
    assert pos == (7.9, 3.5)


def test_ac3_diagonal_move_slides_along_wall():
    # AC3: "or slides along the wall, never through it". The player at
    # (6.5, 2.5) faces south-east; wall cell (7, 2) blocks the x axis,
    # floor cell (6, 3) allows the y axis: the player slides south, x
    # unchanged, and never overlaps a solid cell.
    pos, _ = movement.step((6.5, 2.5), 45.0, forward=1, dt=0.1)
    assert pos[0] == 6.5  # blocked axis, bit-exact
    assert pos[1] == pytest.approx(2.782842712474619, abs=1e-9)  # slid south
    assert collision.overlaps_solid(pos[0], pos[1], R) is False


# --- AC3: every wall cell of the level ---------------------------------


def _approaches():
    """(floor_x, floor_y, angle) for every wall cell the player can stand
    next to, from each of its floor neighbours, facing the wall."""
    out = []
    for y, row in enumerate(level.GRID):
        for x, ch in enumerate(row):
            if ch not in "#P":
                continue
            for dx, dy, ang in (
                (1, 0, 180.0),   # floor east of wall -> face west
                (-1, 0, 0.0),    # floor west of wall -> face east
                (0, 1, 270.0),   # floor south of wall -> face north
                (0, -1, 90.0),   # floor north of wall -> face south
            ):
                fx, fy = x + dx, y + dy
                if not level.is_wall(fx, fy) and not level.is_door(fx, fy):
                    out.append((fx, fy, ang))
    return out


APPROACHES = _approaches()


def test_ac3_there_are_wall_approaches_to_test():
    # Sanity: the parametrised test below is not vacuously empty.
    assert len(APPROACHES) > 0


@pytest.mark.parametrize("fx,fy,angle", APPROACHES)
def test_ac3_step_toward_every_wall_cell_never_enters_it(fx, fy, angle):
    # AC3: from the centre of a floor cell next to a wall, a full-speed step
    # (clamped to MAX_STEP) toward the wall never moves the player into it:
    # the position is unchanged (head-on, so no slide) and never overlaps a
    # solid cell. Covers every wall cell of the level that can be stood
    # next to, from every floor neighbour.
    pos, _ = movement.step((fx + 0.5, fy + 0.5), angle, forward=1, dt=1.0)
    assert collision.overlaps_solid(pos[0], pos[1], R) is False
    assert (int(pos[0]), int(pos[1])) == (fx, fy)
    assert abs(pos[0] - (fx + 0.5)) < 1e-9
    assert abs(pos[1] - (fy + 0.5)) < 1e-9
