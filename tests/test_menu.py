"""AC10: the ESC menu state machine — ESC pauses and opens the menu,
selecting Restart resets all game state to its initial values, selecting
Quit ends the game; when the player is dead only Restart and Quit are
offered.

The game state behind the menu lives in entities.py (T008/T009, not on this
branch), so the tests fake it with a small object whose reset() the menu
must call. The menu's contract is the state machine, not the state itself.
"""

import ast
import pathlib

import game.menu as m


class FakeGameState:
    """Stands in for the entities module's game state (outside this task)."""

    def __init__(self):
        self.health = 100
        self.ammo = 40
        self.position = (3.0, 3.0)
        self.reset_count = 0

    def reset(self):
        self.reset_count += 1
        self.health = 100
        self.ammo = 40
        self.position = (3.0, 3.0)


def make_menu():
    state = FakeGameState()
    return m.Menu(state.reset), state


# --- initial state ---------------------------------------------------------


def test_starts_playing_with_menu_closed():
    menu, _ = make_menu()
    assert menu.state is m.MenuState.PLAYING
    assert menu.menu_open is False
    assert menu.options == ()


# --- ESC pauses and opens the menu (AC10) ---------------------------------


def test_esc_during_play_pauses_and_opens_the_menu():
    menu, _ = make_menu()
    menu.press_esc()
    assert menu.state is m.MenuState.PAUSED
    assert menu.menu_open is True
    assert menu.options == ("Resume", "Restart", "Quit")
    assert menu.selected == 0


def test_esc_toggles_pause_off_again():
    menu, _ = make_menu()
    menu.press_esc()
    menu.press_esc()
    assert menu.state is m.MenuState.PLAYING
    assert menu.menu_open is False


def test_esc_during_dead_does_not_resume():
    menu, _ = make_menu()
    menu.player_died()
    menu.press_esc()
    assert menu.state is m.MenuState.DEAD
    assert menu.menu_open is True


def test_esc_during_quit_is_ignored():
    menu, _ = make_menu()
    menu.press_esc()
    menu.click(2)  # Quit
    assert menu.state is m.MenuState.QUIT
    menu.press_esc()
    assert menu.state is m.MenuState.QUIT


# --- menu options per state (AC10 note: dead offers only Restart/Quit) ----


def test_dead_menu_offers_only_restart_and_quit():
    menu, _ = make_menu()
    menu.player_died()
    assert menu.state is m.MenuState.DEAD
    assert menu.menu_open is True
    assert menu.options == ("Restart", "Quit")
    assert menu.selected == 0


def test_player_died_repeated_stays_dead():
    menu, _ = make_menu()
    menu.player_died()
    menu.player_died()
    assert menu.state is m.MenuState.DEAD


# --- Restart resets all game state (AC10) ---------------------------------


def test_restart_resets_all_game_state_and_resumes():
    menu, state = make_menu()
    state.health = 35
    state.ammo = 7
    state.position = (12.5, 8.25)
    menu.press_esc()
    menu.move_down()  # select Restart
    assert menu.selected == 1
    menu.press_enter()
    assert state.reset_count == 1
    assert state.health == 100
    assert state.ammo == 40
    assert state.position == (3.0, 3.0)
    assert menu.state is m.MenuState.PLAYING
    assert menu.menu_open is False


def test_restart_from_dead_resets_and_resumes():
    menu, state = make_menu()
    state.health = 0
    menu.player_died()
    menu.press_enter()  # Restart is first when dead
    assert state.reset_count == 1
    assert state.health == 100
    assert menu.state is m.MenuState.PLAYING


def test_resume_does_not_reset_state():
    menu, state = make_menu()
    menu.press_esc()
    menu.press_enter()  # Resume is first when paused
    assert menu.state is m.MenuState.PLAYING
    assert state.reset_count == 0


# --- Quit ends the game (AC10) --------------------------------------------


def test_quit_ends_the_game():
    menu, state = make_menu()
    menu.press_esc()
    menu.move_down()
    menu.move_down()  # select Quit
    assert menu.selected == 2
    menu.press_enter()
    assert menu.state is m.MenuState.QUIT
    assert state.reset_count == 0


def test_quit_from_dead_ends_the_game():
    menu, _ = make_menu()
    menu.player_died()
    menu.move_down()  # select Quit
    menu.press_enter()
    assert menu.state is m.MenuState.QUIT


def test_input_after_quit_is_ignored():
    menu, state = make_menu()
    menu.press_esc()
    menu.click(2)  # Quit
    menu.press_esc()
    menu.move_down()
    menu.press_enter()
    menu.click(0)
    assert menu.state is m.MenuState.QUIT
    assert state.reset_count == 0


# --- navigation and clicks -------------------------------------------------


def test_navigation_wraps_around_the_options():
    menu, _ = make_menu()
    menu.press_esc()
    menu.move_up()  # wraps from Resume to Quit
    assert menu.selected == 2
    assert menu.options[menu.selected] == "Quit"
    menu.move_down()  # wraps from Quit to Resume
    assert menu.selected == 0


def test_selection_resets_when_the_menu_opens():
    menu, _ = make_menu()
    menu.press_esc()
    menu.move_down()
    menu.move_down()  # selected == 2
    menu.press_esc()  # close the menu
    assert menu.state is m.MenuState.PLAYING
    menu.press_esc()  # reopen
    assert menu.selected == 0


def test_click_activates_the_clicked_option():
    menu, state = make_menu()
    menu.press_esc()
    menu.click(1)  # Restart
    assert state.reset_count == 1
    assert menu.state is m.MenuState.PLAYING


def test_click_out_of_range_is_a_noop():
    menu, _ = make_menu()
    menu.press_esc()
    menu.click(99)
    menu.click(-1)
    assert menu.state is m.MenuState.PAUSED


def test_enter_while_playing_is_a_noop():
    menu, state = make_menu()
    menu.press_enter()
    assert menu.state is m.MenuState.PLAYING
    assert state.reset_count == 0


# --- no pygame import (plan.md: game/menu.py is pure Python) -------------


def test_menu_module_does_not_import_pygame():
    source = pathlib.Path(m.__file__).read_text()
    tree = ast.parse(source)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
    assert "pygame" not in imported
    assert not any(name.startswith("pygame.") for name in imported)