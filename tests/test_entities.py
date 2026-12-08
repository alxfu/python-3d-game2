"""AC7 + AC8: player state, pickups and doors (game/entities.py).

Expected values are written out explicitly from the spec numbers: health
starts at 100 (max 100), ammo at 40 (max 100), a health cell gives
+25, an ammo cell +20, the player starts at the centre of cell (3, 3),
i.e. (3.5, 3.5), facing east (0 degrees), and the four door cells are
(8, 3), (19, 5), (14, 11) and (15, 11).
"""

import pytest

from game import entities, movement, renderer
from game import map as level

# --- player state established by new_state() --------------------------


def test_new_state_player_starts_at_spec_values():
    # Card: player state (health, ammo, position, facing) is established
    # here. Spec: start cell S at (3, 3) facing east; health 100, ammo 40.
    state = entities.new_state()
    assert (state.player.x, state.player.y) == (3.5, 3.5)
    assert state.player.angle == 0.0
    assert state.player.health == 100
    assert state.player.ammo == 40


def test_new_state_has_the_approved_pickups_and_doors():
    # Spec: 8 pickup placements, 4 door cells, every door starts closed.
    state = entities.new_state()
    assert len(state.pickups) == 8
    assert {(p.x, p.y) for p in state.pickups} == {
        (5, 1), (17, 2), (7, 21), (21, 11),
        (1, 5), (11, 8), (15, 15), (20, 3),
    }
    assert {(d.x, d.y) for d in state.doors} == {
        (8, 3), (19, 5), (14, 11), (15, 11),
    }
    assert all(d.open is False for d in state.doors)
    assert level.door_cells() == ((8, 3), (19, 5), (14, 11), (15, 11))


# --- helpers -----------------------------------------------------------


def _state_with_player(x, y, health=100, ammo=40):
    """A fresh state with the player placed at (x, y) and given stats."""
    state = entities.new_state()
    state.player.x = x
    state.player.y = y
    state.player.health = health
    state.player.ammo = ammo
    return state


# --- AC7: pickups ------------------------------------------------------


def test_ac7_health_pickup_raises_health_and_is_removed():
    # AC7: walking onto the health cell at (5, 1) with health 50 raises
    # it to 75 and removes the pickup from play.
    state = _state_with_player(5.5, 1.5, health=50)
    entities.step(state, entities.Inputs())
    assert state.player.health == 75
    assert (5, 1) not in {(p.x, p.y) for p in state.pickups}
    assert len(state.pickups) == 7


def test_ac7_health_pickup_is_capped_at_the_maximum():
    # AC7: health 90 + 25 caps at 100, never 115.
    state = _state_with_player(5.5, 1.5, health=90)
    entities.step(state, entities.Inputs())
    assert state.player.health == 100


def test_ac7_ammo_pickup_raises_ammo_and_is_removed():
    # AC7: the ammo cell at (1, 5) with ammo 10 raises it to 30 and the
    # pickup is removed.
    state = _state_with_player(1.5, 5.5, ammo=10)
    entities.step(state, entities.Inputs())
    assert state.player.ammo == 30
    assert (1, 5) not in {(p.x, p.y) for p in state.pickups}
    assert len(state.pickups) == 7


def test_ac7_ammo_pickup_is_capped_at_the_maximum():
    # AC7: ammo 95 + 20 caps at 100.
    state = _state_with_player(1.5, 5.5, ammo=95)
    entities.step(state, entities.Inputs())
    assert state.player.ammo == 100


def test_ac7_pickup_is_not_collected_from_the_adjacent_cell():
    # Edge: standing at (4.5, 1.5), one cell west of the health cell at
    # (5, 1), collects nothing.
    state = _state_with_player(4.5, 1.5, health=50)
    entities.step(state, entities.Inputs())
    assert state.player.health == 50
    assert len(state.pickups) == 8


def test_ac7_walking_onto_a_pickup_cell_collects_it():
    # AC7 end to end: from (4.5, 1.5) facing east, a 0.5-cell step lands
    # the player centre at (5.0, 1.5) — inside the health cell — and the
    # pickup is collected (50 -> 75).
    state = _state_with_player(4.5, 1.5, health=50)
    entities.step(state, entities.Inputs(forward=1), dt=0.125)
    assert state.player.x == 5.0
    assert state.player.health == 75
    assert len(state.pickups) == 7


# --- AC8: doors --------------------------------------------------------


def test_ac8_closed_door_blocks_movement():
    # AC8: the door at (8, 3) is closed; the player at (7.5, 3.5) facing
    # east cannot step into it — position unchanged.
    state = _state_with_player(7.5, 3.5)
    entities.step(state, entities.Inputs(forward=1), dt=0.1)
    assert (state.player.x, state.player.y) == (7.5, 3.5)


def test_ac8_use_opens_a_door_within_range():
    # AC8: using (E) at (7.5, 3.5) opens the closed door at (8, 3);
    # centre distance 1.0 <= USE_RANGE.
    state = _state_with_player(7.5, 3.5)
    entities.step(state, entities.Inputs(use=True))
    door = next(d for d in state.doors if (d.x, d.y) == (8, 3))
    assert door.open is True


def test_ac8_use_at_the_range_boundary_opens_the_door():
    # Edge: centre distance exactly USE_RANGE (1.5) still opens the door.
    state = _state_with_player(7.0, 3.5)
    entities.step(state, entities.Inputs(use=True))
    door = next(d for d in state.doors if (d.x, d.y) == (8, 3))
    assert door.open is True


def test_ac8_use_out_of_range_opens_nothing():
    # Edge: at (6.5, 3.5) the door centre is 2.0 cells away — beyond
    # USE_RANGE — so no door opens.
    state = _state_with_player(6.5, 3.5)
    entities.step(state, entities.Inputs(use=True))
    assert all(d.open is False for d in state.doors)


def test_ac8_opened_door_is_passable_and_stays_open():
    # AC8: after use, the eastward step that was blocked now moves the
    # player through the door cell, and the door stays open on later
    # frames (it opens permanently).
    state = _state_with_player(7.5, 3.5)
    entities.step(state, entities.Inputs(use=True))
    entities.step(state, entities.Inputs(forward=1), dt=0.1)
    assert state.player.x == pytest.approx(7.9)
    for _ in range(3):
        entities.step(state, entities.Inputs())
    door = next(d for d in state.doors if (d.x, d.y) == (8, 3))
    assert door.open is True


def test_ac8_open_door_cells_feed_movement_and_rendering():
    # Conductor contract: movement.step and cast_rays both take
    # open_doors — the live door state must make an opened door
    # passable and non-occluding.
    state = _state_with_player(7.5, 3.5)
    assert entities.open_doors(state) == ()
    entities.step(state, entities.Inputs(use=True))
    assert entities.open_doors(state) == ((8, 3),)
    # Passable: the step that was blocked now succeeds.
    pos, _ = movement.step((7.5, 3.5), 0.0, forward=1, dt=0.1,
                           open_doors=entities.open_doors(state))
    assert pos == (7.9, 3.5)
    # Non-occluding: the middle ray east from (7.5, 3.5) no longer hits
    # the door; it reaches the pillar at (12, 3) behind it.
    closed = renderer.cast_rays((7.5, 3.5), 0.0, width=321)
    assert closed[160].cell == "D"
    opened = renderer.cast_rays((7.5, 3.5), 0.0, width=321,
                                open_doors=entities.open_doors(state))
    assert opened[160].cell == "P"
    assert opened[160].map_x == 12


# --- AC8: line of sight -----------------------------------------------


def test_ac8_closed_door_blocks_line_of_sight():
    # AC8: from (7.5, 3.5) the closed door at (8, 3) hides (9.5, 3.5)
    # on the far side.
    state = _state_with_player(7.5, 3.5)
    assert entities.line_of_sight(state, 9.5, 3.5) is False


def test_ac8_open_door_does_not_block_line_of_sight():
    # AC8: after use, the same sight line is clear.
    state = _state_with_player(7.5, 3.5)
    entities.step(state, entities.Inputs(use=True))
    assert entities.line_of_sight(state, 9.5, 3.5) is True


def test_ac8_wall_blocks_line_of_sight():
    # A wall cell blocks sight the same way: from (1.5, 1.5) the wall
    # run at (7..9, 1) hides (10.5, 1.5).
    state = _state_with_player(1.5, 1.5)
    assert entities.line_of_sight(state, 10.5, 1.5) is False


# --- sprite_list contract (conductor note) ----------------------------


def test_sprite_list_uses_placement_names_and_cell_centres():
    # Conductor contract: draw_sprites takes (name, x, y) with
    # placement-table names; entities supplies the live pickup list
    # (plus, since T009, the eight enemies).
    state = entities.new_state()
    sprites = entities.sprite_list(state)
    assert ("health cell", 5.5, 1.5) in sprites
    assert ("ammo cell", 1.5, 5.5) in sprites
    assert len(sprites) == 16  # 8 pickups + 8 enemies
    # Collected pickups drop out of the list.
    state.player.x, state.player.y = 5.5, 1.5
    entities.step(state, entities.Inputs())
    assert ("health cell", 5.5, 1.5) not in entities.sprite_list(state)
    assert len(entities.sprite_list(state)) == 15