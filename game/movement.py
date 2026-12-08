"""Keys and mouse deltas -> new position/angle, with sliding.

Pure Python, no window or audio dependency (AGENTS.md). The player is a
position (x, y) in world-cell floats plus a facing angle in degrees.
Turning is applied first; movement then follows the new facing direction.
The displacement is applied axis by axis, so a blocked axis keeps the old
coordinate and the player slides along walls instead of passing through.
"""

import math

from game import collision

# Tuning for this task (design decisions, recorded in the handoff):
MOVE_SPEED = 4.0          # cells per second
TURN_SPEED = 180.0        # degrees per second
MOUSE_SENSITIVITY = 0.1   # degrees per pixel of horizontal mouse movement
PLAYER_RADIUS = 0.3       # body radius in cells
MAX_STEP = 0.5            # per-step displacement clamp, well below one cell


def step(pos, angle, forward=0, turn=0, mouse_dx=0, dt=1.0, open_doors=()):
    """Advance the player one step; return (new_pos, new_angle).

    pos: (x, y) world-cell floats. angle: facing in degrees, 0 = east,
    increasing clockwise (screen y grows downward), normalised to
    [0, 360). forward: -1 backward, 0 none, +1 forward. turn: -1 left,
    0 none, +1 right. mouse_dx: horizontal mouse movement in pixels.
    dt: step duration in seconds. open_doors: door cells that are open;
    every other door cell is solid for collision.
    """
    # --- turning: keyboard rate plus mouse look, both continuous ---
    angle = angle + turn * TURN_SPEED * dt + mouse_dx * MOUSE_SENSITIVITY
    angle = angle % 360.0

    # --- movement along the facing direction ---
    if forward:
        rad = math.radians(angle)
        dx = math.cos(rad) * MOVE_SPEED * forward * dt
        dy = math.sin(rad) * MOVE_SPEED * forward * dt
        # Clamp the per-step displacement well below one cell so a long
        # frame can never tunnel through a 1-cell wall.
        dist = math.hypot(dx, dy)
        if dist > MAX_STEP:
            scale = MAX_STEP / dist
            dx *= scale
            dy *= scale
        # Apply the displacement axis by axis: a blocked axis keeps the
        # old coordinate, so the player slides along walls.
        nx = pos[0] + dx
        if not collision.overlaps_solid(nx, pos[1], PLAYER_RADIUS, open_doors):
            pos = (nx, pos[1])
        ny = pos[1] + dy
        if not collision.overlaps_solid(pos[0], ny, PLAYER_RADIUS, open_doors):
            pos = (pos[0], ny)
    return pos, angle
