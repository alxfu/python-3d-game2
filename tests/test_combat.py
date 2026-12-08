"""AC6 combat tests (T009): firing, damage, enemy attacks, death.

Spec: specs/002-first-person-combat-level/spec.md, AC6 and
"Player and weapon numbers". Every test names the criterion it proves.

Most tests build a custom state on the open south-hall floor (row 15,
x6-22 is clear floor) so the geometry never interferes; the map is fixed,
so positions are chosen from the approved grid.
"""

import math

from game import entities


def _state(x=7.5, y=15.5, angle=0.0, health=100, ammo=40, alive=True,
           enemies=(), projectiles=(), doors=()):
    """A custom state with the player at (x, y) and the given entities."""
    return entities.GameState(
        player=entities.Player(x=x, y=y, angle=angle, health=health,
                               ammo=ammo, alive=alive),
        pickups=[],
        doors=list(doors),
        enemies=list(enemies),
        projectiles=list(projectiles),
    )


def _shimmer(x, y, health=30):
    return entities.Enemy(x=x, y=y, kind="Shimmer", health=health)


def _rumbler(x, y, health=45):
    return entities.Enemy(x=x, y=y, kind="Rumbler", health=health)


# --- new_state carries the approved enemy table -----------------------


def test_new_state_has_the_approved_enemies():
    # Spec "Enemy placements": eight enemies, Shimmer 30 / Rumbler 45 health.
    state = entities.new_state()
    assert len(state.enemies) == 8
    assert {(e.x, e.y, e.kind) for e in state.enemies} == {
        (12.5, 2.5, "Shimmer"), (16.5, 4.5, "Rumbler"),
        (14.5, 8.5, "Shimmer"), (8.5, 16.5, "Rumbler"),
        (14.5, 20.5, "Shimmer"), (20.5, 18.5, "Rumbler"),
        (21.5, 6.5, "Shimmer"), (2.5, 19.5, "Rumbler"),
    }
    for e in state.enemies:
        assert e.health == (30 if e.kind == "Shimmer" else 45)
    assert state.projectiles == []


# --- AC6: firing spends ammo and damages the first enemy in sight -----


def test_ac6_firing_spends_one_ammo():
    # AC6: "when the player fires with ammo greater than 0, ammo decreases
    # by 1" — even when no enemy is hit.
    state = _state(ammo=40)
    entities.fire(state)
    assert state.player.ammo == 39


def test_ac6_fire_with_zero_ammo_spends_nothing_and_hits_nothing():
    # AC6 edge: firing requires ammo greater than 0.
    state = _state(ammo=0, enemies=[_shimmer(10.5, 15.5)])
    entities.fire(state)
    assert state.player.ammo == 0
    assert state.enemies[0].health == 30


def test_ac6_fire_while_dead_does_nothing():
    # AC6: the dead state ends the player's actions.
    state = _state(alive=False, ammo=40, enemies=[_shimmer(10.5, 15.5)])
    entities.fire(state)
    assert state.player.ammo == 40
    assert state.enemies[0].health == 30


def test_ac6_fire_damages_the_first_enemy_in_line_of_sight():
    # AC6: "the first enemy in the player's line of sight within weapon
    # range takes damage" — the nearer enemy is hit, the farther one is not.
    near = _shimmer(10.5, 15.5)   # 3.0 cells east of the player
    far = _shimmer(13.5, 15.5)    # 6.0 cells east
    state = _state(enemies=[near, far])
    entities.fire(state)
    assert near.health == 15      # 30 - 15 weapon damage
    assert far.health == 30
    assert state.player.ammo == 39


def test_ac6_shimmer_dies_in_two_shots_and_is_removed():
    # Spec: Shimmer health 30, weapon 15 damage -> 2 shots;
    # AC6: "when an enemy's health reaches 0, it is removed from play".
    enemy = _shimmer(10.5, 15.5)
    state = _state(enemies=[enemy])
    entities.fire(state)
    assert enemy.health == 15
    assert state.enemies == [enemy]
    entities.fire(state)
    assert state.enemies == []
    assert state.player.ammo == 38


def test_ac6_rumbler_dies_in_three_shots_and_is_removed():
    # Spec: Rumbler health 45, weapon 15 damage -> 3 shots.
    enemy = _rumbler(10.5, 15.5)
    state = _state(enemies=[enemy])
    entities.fire(state)
    entities.fire(state)
    assert enemy.health == 15
    assert state.enemies == [enemy]
    entities.fire(state)
    assert state.enemies == []
    assert state.player.ammo == 37


def test_ac6_enemy_beyond_weapon_range_is_not_damaged():
    # Spec: weapon range 12 cells. The enemy sits 13.0 cells east on the
    # same clear row; ammo is still spent.
    enemy = _shimmer(20.5, 15.5)
    state = _state(enemies=[enemy])
    entities.fire(state)
    assert enemy.health == 30
    assert state.player.ammo == 39


def test_ac6_enemy_at_the_range_boundary_is_damaged():
    # Spec: "within a range of 12 cells" — exactly 12.0 cells is in range.
    enemy = _shimmer(19.5, 15.5)  # 12.0 cells east of (7.5, 15.5)
    state = _state(enemies=[enemy])
    entities.fire(state)
    assert enemy.health == 15


def test_ac6_wall_blocks_the_shot():
    # AC6: the enemy must be "in the player's line of sight" — a wall cell
    # between player and enemy stops the hitscan. Row 1: x7-9 are walls.
    enemy = _shimmer(10.5, 1.5)
    state = _state(x=1.5, y=1.5, enemies=[enemy])
    entities.fire(state)
    assert enemy.health == 30
    assert state.player.ammo == 39


def test_ac6_closed_door_blocks_the_shot_and_an_open_door_does_not():
    # AC6 + AC8: a closed door occludes; once opened, the shot passes.
    # The door cell is (8, 3); the player faces east along row 3.
    enemy = _shimmer(10.5, 3.5)
    door = entities.Door(x=8, y=3)
    state = _state(x=3.5, y=3.5, enemies=[enemy], doors=[door])
    entities.fire(state)
    assert enemy.health == 30          # closed door blocks
    door.open = True
    entities.fire(state)
    assert enemy.health == 15          # open door does not block
    assert state.player.ammo == 38


# --- AC6: enemy attacks ------------------------------------------------


def test_ac6_shimmer_fires_a_slow_spark_at_the_player():
    # Spec: the Shimmer "fires slow spark projectiles at the player",
    # 10 damage each. One step with the player in sight at 5 cells spawns
    # exactly one spark aimed at the player at the spec speed.
    state = _state(enemies=[_shimmer(12.5, 15.5)])
    entities.step(state, entities.Inputs(), dt=0.1)
    assert len(state.projectiles) == 1
    spark = state.projectiles[0]
    assert spark.damage == 10
    assert math.isclose(math.hypot(spark.vx, spark.vy), 3.0, abs_tol=1e-9)
    assert spark.vx < 0 and spark.vy == 0  # aimed west, along the row
    assert 7.5 < spark.x < 12.5            # between shimmer and player


def test_ac6_shimmer_does_not_fire_without_line_of_sight():
    # Plan: "a Shimmer alerts when the player is in line of sight and
    # within range and fires". Row 1 x7-9 are walls between them.
    state = _state(x=1.5, y=1.5, enemies=[_shimmer(10.5, 1.5)])
    entities.step(state, entities.Inputs(), dt=0.1)
    assert state.projectiles == []


def test_ac6_shimmer_does_not_fire_out_of_range():
    # The shimmer is 13.0 cells away on a clear row: beyond its alert range.
    state = _state(enemies=[_shimmer(20.5, 15.5)])
    entities.step(state, entities.Inputs(), dt=0.1)
    assert state.projectiles == []


def test_ac6_shimmer_respects_its_fire_cooldown():
    # One spark per cooldown window, not one per frame.
    state = _state(enemies=[_shimmer(12.5, 15.5)])
    entities.step(state, entities.Inputs(), dt=0.1)
    assert len(state.projectiles) == 1
    entities.step(state, entities.Inputs(), dt=0.1)
    assert len(state.projectiles) == 1  # still cooling down


def test_ac6_spark_hit_reduces_health_by_ten_and_is_removed():
    # AC6: "when an enemy has the player in line of sight within attack
    # range, the player's health decreases" — the spark deals 10.
    spark = entities.Projectile(x=8.0, y=15.5, vx=-3.0, vy=0.0, damage=10)
    state = _state(projectiles=[spark])
    entities.step(state, entities.Inputs(), dt=0.1)
    assert state.player.health == 90
    assert state.projectiles == []


def test_ac6_spark_is_removed_on_a_wall_hit_without_damage():
    # Plan: projectiles are "removed on a wall or player hit". The spark
    # flies west into the wall cell (5, 15) and never reaches the player.
    spark = entities.Projectile(x=6.4, y=15.5, vx=-3.0, vy=0.0, damage=10)
    state = _state(projectiles=[spark])
    entities.step(state, entities.Inputs(), dt=0.2)
    assert state.projectiles == []
    assert state.player.health == 100


def test_ac6_rumbler_lumbers_toward_the_player():
    # Spec: the Rumbler "lumbers toward the player". At 2.0 cells/second
    # and dt=0.5 it closes exactly 1.0 cell along the clear row.
    enemy = _rumbler(12.5, 15.5)
    state = _state(enemies=[enemy])
    entities.step(state, entities.Inputs(), dt=0.5)
    assert math.isclose(enemy.x, 11.5, abs_tol=1e-9)
    assert math.isclose(enemy.y, 15.5, abs_tol=1e-9)


def test_ac6_rumbler_contact_damages_the_player_by_fifteen():
    # Spec: "Rumbler contact: 15 damage". The rumbler stands 0.7 cells
    # away — inside contact range — with clear line of sight.
    state = _state(enemies=[_rumbler(8.2, 15.5)])
    entities.step(state, entities.Inputs(), dt=0.1)
    assert state.player.health == 85


def test_ac6_rumbler_contact_respects_its_attack_cooldown():
    # Contact damage lands once per cooldown window, not once per frame.
    state = _state(enemies=[_rumbler(8.2, 15.5)])
    entities.step(state, entities.Inputs(), dt=0.1)
    entities.step(state, entities.Inputs(), dt=0.1)
    assert state.player.health == 85


# --- AC6: death ---------------------------------------------------------


def test_ac6_player_health_reaching_zero_enters_the_dead_state():
    # AC6: "when the player's health reaches 0, the game enters a dead
    # state". A 10-damage spark on 10 health kills.
    spark = entities.Projectile(x=8.0, y=15.5, vx=-3.0, vy=0.0, damage=10)
    state = _state(health=10, projectiles=[spark])
    entities.step(state, entities.Inputs(), dt=0.1)
    assert state.player.health == 0
    assert state.player.alive is False


def test_ac6_health_is_clamped_at_zero_and_never_goes_negative():
    # AC6 edge: 5 health minus 10 damage is death at 0, not -5.
    spark = entities.Projectile(x=8.0, y=15.5, vx=-3.0, vy=0.0, damage=10)
    state = _state(health=5, projectiles=[spark])
    entities.step(state, entities.Inputs(), dt=0.1)
    assert state.player.health == 0
    assert state.player.alive is False


def test_ac6_a_dead_player_freezes_the_game():
    # The dead state ends play: a step with a forward key held changes
    # nothing.
    state = _state(alive=False)
    entities.step(state, entities.Inputs(forward=1), dt=1.0)
    assert state.player.x == 7.5
    assert state.player.y == 15.5


# --- sprite contract for the renderer ----------------------------------


def test_sprite_list_includes_enemies_and_sparks():
    # Conductor contract: enemy and projectile sprites feed
    # renderer.draw_sprites through sprite_list with placement names.
    state = entities.new_state()
    sprites = entities.sprite_list(state)
    assert ("Shimmer", 12.5, 2.5) in sprites
    assert ("Rumbler", 16.5, 4.5) in sprites
    state.projectiles.append(
        entities.Projectile(x=9.0, y=15.5, vx=-3.0, vy=0.0, damage=10)
    )
    assert ("spark", 9.0, 15.5) in entities.sprite_list(state)
    # A defeated enemy drops out of the sprite list.
    state.enemies = []
    assert ("Shimmer", 12.5, 2.5) not in entities.sprite_list(state)