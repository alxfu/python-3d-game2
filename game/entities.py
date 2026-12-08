"""Game state and rules: player, pickups, doors, enemies and combat (T008/T009).

Pure Python, no window or audio dependency (AGENTS.md). ``new_state``
builds the initial state from the approved map; ``step`` advances one
frame — movement (with sliding, via game.movement), enemy AI, projectile
movement, pickup collection on overlap, and door use. ``fire`` is the
player's instant hitscan (AC6). ``open_doors`` and ``line_of_sight``
expose the live door state so opened doors become passable and
non-occluding (AC8).
"""

import math
from dataclasses import dataclass, field

from game import collision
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

# Combat numbers (spec "Player and weapon numbers" and "Enemy placements").
WEAPON_DAMAGE = 15
WEAPON_RANGE = 12.0        # cells; the pulse caster's hitscan range
RAY_SAMPLE = 0.05          # hitscan sampling step, well under one cell
HIT_RADIUS = 0.5           # an enemy body is a half-cell radius round it
SHIMMER_HEALTH = 30
RUMBLER_HEALTH = 45
SHIMMER_DAMAGE = 10        # spark projectile
RUMBLER_DAMAGE = 15        # contact
SHIMMER_RANGE = 10.0       # alert range: fires only within this, in sight
SHIMMER_COOLDOWN = 2.0     # seconds between sparks
SPARK_SPEED = 3.0          # cells per second — slow enough to dodge
RUMBLER_SPEED = 2.0        # cells per second lumber
RUMBLER_CONTACT_RANGE = 1.0
RUMBLER_COOLDOWN = 1.0     # seconds between contact hits
PROJECTILE_HIT_RADIUS = 0.5
ENEMY_RADIUS = 0.3         # body radius for enemy sliding collision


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
class Enemy:
    x: float
    y: float
    kind: str  # "Shimmer" | "Rumbler" (placement-table names)
    health: int
    cooldown: float = 0.0  # seconds until this enemy may attack again


@dataclass
class Projectile:
    x: float
    y: float
    vx: float  # cells per second
    vy: float
    damage: int


@dataclass
class GameState:
    player: Player
    pickups: list
    doors: list
    enemies: list = field(default_factory=list)
    projectiles: list = field(default_factory=list)


@dataclass
class Inputs:
    """One frame of player input, mapped from keyboard/mouse by the caller."""

    forward: int = 0  # -1 back, 0 none, +1 forward
    turn: int = 0  # -1 left, 0 none, +1 right
    mouse_dx: float = 0.0
    use: bool = False  # E / right button: open doors within range


def new_state():
    """The initial game state: the player at the start cell facing east,
    the eight approved pickups, the eight approved enemies and the four
    doors closed."""
    sx, sy = level.start_position()
    return GameState(
        player=Player(x=sx + 0.5, y=sy + 0.5, angle=0.0),
        pickups=[
            Pickup(x=x, y=y, kind=kind)
            for x, y, _area, kind, _effect in level.pickup_placements()
        ],
        doors=[Door(x=x, y=y) for x, y in level.door_cells()],
        enemies=[
            Enemy(
                x=x + 0.5,
                y=y + 0.5,
                kind=kind,
                health=SHIMMER_HEALTH if kind == "Shimmer" else RUMBLER_HEALTH,
            )
            for x, y, _area, kind in level.enemy_placements()
        ],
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

    Order: movement (closed doors solid, open doors passable), enemy AI,
    projectile movement, pickup collection at the new position, then door
    use (AC6, AC7, AC8). A dead player freezes the game (AC6).
    """
    p = state.player
    if not p.alive:
        return state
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
    _enemy_ai(state, dt)
    _move_projectiles(state, dt)
    _collect_pickups(state)
    if inputs.use:
        _use_doors(state)
    return state


def fire(state):
    """The player's instant hitscan (AC6): spend one ammo and damage the
    first enemy in the facing direction within WEAPON_RANGE that is not
    occluded by a wall or a closed door. Does nothing when the player is
    dead or out of ammo."""
    p = state.player
    if not p.alive or p.ammo <= 0:
        return state
    p.ammo -= 1
    open_set = frozenset(open_doors(state))
    dx, dy = math.cos(math.radians(p.angle)), math.sin(math.radians(p.angle))
    steps = int(WEAPON_RANGE / RAY_SAMPLE)
    for i in range(steps + 1):
        t = i * RAY_SAMPLE
        sx, sy = p.x + dx * t, p.y + dy * t
        if _solid(math.floor(sx), math.floor(sy), open_set):
            break  # occluded by a wall or a closed door
        hit = min(
            (
                e for e in state.enemies
                if math.hypot(e.x - sx, e.y - sy) <= HIT_RADIUS
                and math.hypot(e.x - p.x, e.y - p.y) <= WEAPON_RANGE
            ),
            key=lambda e: math.hypot(e.x - p.x, e.y - p.y),
            default=None,
        )
        if hit is not None:
            _damage_enemy(state, hit, WEAPON_DAMAGE)
            break
    return state


def _damage_enemy(state, enemy, damage):
    """Apply damage; an enemy whose health reaches 0 is removed from play
    (AC6)."""
    enemy.health -= damage
    if enemy.health <= 0:
        state.enemies.remove(enemy)


def _hurt_player(state, damage):
    """Reduce player health, clamped at 0; health 0 sets the dead state
    (AC6)."""
    p = state.player
    p.health = max(0, p.health - damage)
    if p.health <= 0:
        p.alive = False


def _enemy_ai(state, dt):
    """Update every enemy (AC6): a Shimmer alerts when the player is in
    line of sight within SHIMMER_RANGE and fires a spark projectile on
    its cooldown; a Rumbler lumbers toward the player and damages on
    contact."""
    p = state.player
    open_set = frozenset(open_doors(state))
    for e in state.enemies:
        e.cooldown = max(0.0, e.cooldown - dt)
        dist = math.hypot(p.x - e.x, p.y - e.y)
        if e.kind == "Shimmer":
            if (
                dist <= SHIMMER_RANGE
                and e.cooldown <= 0
                and line_of_sight(state, e.x, e.y)
            ):
                _fire_spark(state, e, p)
                e.cooldown = SHIMMER_COOLDOWN
        elif e.kind == "Rumbler":
            if dist > RUMBLER_CONTACT_RANGE:
                _move_toward(e, p.x, p.y, RUMBLER_SPEED, dt, open_set)
            elif e.cooldown <= 0 and line_of_sight(state, e.x, e.y):
                _hurt_player(state, RUMBLER_DAMAGE)
                e.cooldown = RUMBLER_COOLDOWN


def _fire_spark(state, enemy, player):
    """Spawn one slow spark projectile from the enemy toward the player."""
    dx, dy = player.x - enemy.x, player.y - enemy.y
    dist = math.hypot(dx, dy)
    if dist == 0:
        return
    state.projectiles.append(
        Projectile(
            x=enemy.x,
            y=enemy.y,
            vx=dx / dist * SPARK_SPEED,
            vy=dy / dist * SPARK_SPEED,
            damage=SHIMMER_DAMAGE,
        )
    )


def _move_toward(enemy, tx, ty, speed, dt, open_set):
    """Move an enemy toward (tx, ty) at ``speed``, sliding axis-by-axis
    against walls and closed doors (the same collision test the player
    uses)."""
    dx, dy = tx - enemy.x, ty - enemy.y
    dist = math.hypot(dx, dy)
    if dist == 0:
        return
    step_len = speed * dt
    nx = enemy.x + dx / dist * step_len
    ny = enemy.y + dy / dist * step_len
    if not collision.overlaps_solid(nx, enemy.y, ENEMY_RADIUS, open_set):
        enemy.x = nx
    if not collision.overlaps_solid(enemy.x, ny, ENEMY_RADIUS, open_set):
        enemy.y = ny


def _move_projectiles(state, dt):
    """Move every projectile; remove it on a player hit (dealing its
    damage) or on a wall / closed-door cell (AC6)."""
    p = state.player
    open_set = frozenset(open_doors(state))
    remaining = []
    for pr in state.projectiles:
        pr.x += pr.vx * dt
        pr.y += pr.vy * dt
        if math.hypot(p.x - pr.x, p.y - pr.y) <= PROJECTILE_HIT_RADIUS:
            _hurt_player(state, pr.damage)
            continue
        if _solid(math.floor(pr.x), math.floor(pr.y), open_set):
            continue
        remaining.append(pr)
    state.projectiles = remaining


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
    """The live pickups, enemies and projectiles as (name, x, y) tuples
    for renderer.draw_sprites, with placement-table names ("health cell",
    "ammo cell", "Shimmer", "Rumbler", "spark") and world positions
    (conductor note)."""
    sprites = [(pk.kind, pk.x + 0.5, pk.y + 0.5) for pk in state.pickups]
    sprites += [(e.kind, e.x, e.y) for e in state.enemies]
    sprites += [("spark", pr.x, pr.y) for pr in state.projectiles]
    return sprites