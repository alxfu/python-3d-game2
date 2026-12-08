"""Game state and rules: player, pickups and doors (T008).

Pure Python, no window or audio dependency (AGENTS.md). ``new_state``
builds the initial state from the approved map; ``step`` advances one
frame — movement (with sliding, via game.movement), pickup collection on
overlap, and door use. ``open_doors`` and ``line_of_sight`` expose the
live door state so opened doors become passable and non-occluding (AC8).
Enemies, projectiles and combat are T009.
"""

import math
from dataclasses import dataclass

from game import map as level
from game import movement

# Spec numbers ("Player and weapon numbers", "Pickup placements").
MAX_HEALTH = 100
MAX_AMMO = 100
START_HEALTH = 100
START_AMMO = 40
HEALTH_PICKUP_AMOUNT = 25
AMMO_PICKUP_AMOUNT = 20

# A door opens when used from within this many cells of its centre.
USE_RANGE = 1.5


@dataclass
class Player:
    x: float
    y: float
    angle: float  # degrees, 0 = east, increasing clockwise (y down)
    health: int = START_HEALTH
    ammo: int = START_AMMO
    alive: bool = True  # set False by combat (T009) when health hits 0


@dataclass
class Pickup:
    x: int
    y: int
    kind: str  # "health cell" | "ammo cell" (placement-table names)


@dataclass
class Door:
    x: int
    y: int
    open: bool = False


@dataclass
class GameState:
    player: Player
    pickups: list
    doors: list


@dataclass
class Inputs:
    """One frame of player input, mapped from keyboard/mouse by the caller."""

    forward: int = 0  # -1 back, 0 none, +1 forward
    turn: int = 0  # -1 left, 0 none, +1 right
    mouse_dx: float = 0.0
    use: bool = False  # E / right button: open doors within range


def new_state():
    """The initial game state: the player at the start cell facing east,
    the eight approved pickups, and the four doors closed."""
    sx, sy = level.start_position()
    return GameState(
        player=Player(x=sx + 0.5, y=sy + 0.5, angle=0.0),
        pickups=[
            Pickup(x=x, y=y, kind=kind)
            for x, y, _area, kind, _effect in level.pickup_placements()
        ],
        doors=[Door(x=x, y=y) for x, y in level.door_cells()],
    )


def open_doors(state):
    """The open door cells as (x, y) tuples — the ``open_doors`` argument
    both movement.step and renderer.cast_rays take (AC8)."""
    return tuple((d.x, d.y) for d in state.doors if d.open)


def _solid(x, y, open_set):
    """True if cell (x, y) blocks movement or sight: a wall/pillar, or a
    closed door."""
    if level.is_wall(x, y):
        return True
    if level.is_door(x, y):
        return (x, y) not in open_set
    return False


def line_of_sight(state, tx, ty):
    """True if no wall or closed door cell blocks the straight line from
    the player to (tx, ty) (AC8).

    Walks the cells the segment enters with a DDA-style traversal; the
    player's own cell is not tested. Out-of-bounds cells read as wall.
    """
    px, py = state.player.x, state.player.y
    open_set = frozenset(open_doors(state))
    dx, dy = tx - px, ty - py
    if dx == 0 and dy == 0:
        return True
    cx, cy = math.floor(px), math.floor(py)
    step_x = 1 if dx > 0 else -1
    step_y = 1 if dy > 0 else -1
    t_delta_x = abs(1.0 / dx) if dx != 0 else math.inf
    t_delta_y = abs(1.0 / dy) if dy != 0 else math.inf
    t_max_x = ((cx + (1 if dx > 0 else 0)) - px) / dx if dx != 0 else math.inf
    t_max_y = ((cy + (1 if dy > 0 else 0)) - py) / dy if dy != 0 else math.inf
    for _ in range(4 * (level.WIDTH + level.HEIGHT)):
        if t_max_x < t_max_y:
            t = t_max_x
            t_max_x += t_delta_x
            cx += step_x
        else:
            t = t_max_y
            t_max_y += t_delta_y
            cy += step_y
        if t > 1.0:
            return True  # the segment ends before entering this cell
        if _solid(cx, cy, open_set):
            return False
    return True


def step(state, inputs, dt=1.0):
    """Advance the game one frame; mutate ``state`` in place and return it.

    Order: movement (closed doors solid, open doors passable), pickup
    collection at the new position, then door use (AC7, AC8).
    """
    p = state.player
    pos, angle = movement.step(
        (p.x, p.y),
        p.angle,
        forward=inputs.forward,
        turn=inputs.turn,
        mouse_dx=inputs.mouse_dx,
        dt=dt,
        open_doors=open_doors(state),
    )
    p.x, p.y = pos
    p.angle = angle
    _collect_pickups(state)
    if inputs.use:
        _use_doors(state)
    return state


def _collect_pickups(state):
    """Remove every pickup whose cell contains the player centre, applying
    its effect capped at the maximum (AC7)."""
    p = state.player
    cell = (math.floor(p.x), math.floor(p.y))
    remaining = []
    for pk in state.pickups:
        if (pk.x, pk.y) == cell:
            if pk.kind == "health cell":
                p.health = min(p.health + HEALTH_PICKUP_AMOUNT, MAX_HEALTH)
            elif pk.kind == "ammo cell":
                p.ammo = min(p.ammo + AMMO_PICKUP_AMOUNT, MAX_AMMO)
        else:
            remaining.append(pk)
    state.pickups = remaining


def _use_doors(state):
    """Open every closed door whose centre is within USE_RANGE of the
    player; an opened door stays open permanently (AC8)."""
    p = state.player
    for d in state.doors:
        if not d.open:
            dist = math.hypot(d.x + 0.5 - p.x, d.y + 0.5 - p.y)
            if dist <= USE_RANGE:
                d.open = True


def sprite_list(state):
    """The live pickups as (name, x, y) tuples for renderer.draw_sprites,
    with placement-table names and cell-centre positions (conductor note).
    Enemies and projectiles are added by T009."""
    return [(pk.kind, pk.x + 0.5, pk.y + 0.5) for pk in state.pickups]