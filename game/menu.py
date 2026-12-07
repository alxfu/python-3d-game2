"""The ESC menu state machine: pause, restart, quit (AC10).

Pure Python, no pygame import (plan.md): the game loop (T012) feeds it key
and mouse events and reads ``state`` to decide what to run. States:

- PLAYING  the game runs; ESC opens the menu
- PAUSED   the game is paused and the menu offers Resume / Restart / Quit
- DEAD     the player died; the menu offers only Restart / Quit
- QUIT     the game has ended; all input is ignored

Restart calls the ``reset_game`` callback the game loop supplies (the game
state itself lives in entities.py, T008/T009) and returns to PLAYING.
"""

from enum import Enum


class MenuState(Enum):
    """The four states of the menu state machine."""

    PLAYING = "playing"
    PAUSED = "paused"
    DEAD = "dead"
    QUIT = "quit"


class Menu:
    """ESC menu state machine driven by key and mouse events.

    ``reset_game`` is a zero-argument callable that restores all game state
    to its initial values; the menu calls it when Restart is selected.
    """

    def __init__(self, reset_game):
        self._reset_game = reset_game
        self.state = MenuState.PLAYING
        self.selected = 0

    @property
    def menu_open(self):
        """True while the menu is on screen (paused or dead)."""
        return self.state in (MenuState.PAUSED, MenuState.DEAD)

    @property
    def options(self):
        """The menu entries for the current state, in order."""
        if self.state is MenuState.PAUSED:
            return ("Resume", "Restart", "Quit")
        if self.state is MenuState.DEAD:
            return ("Restart", "Quit")
        return ()

    def press_esc(self):
        """ESC toggles the pause menu; ignored when dead or quit."""
        if self.state is MenuState.PLAYING:
            self.state = MenuState.PAUSED
            self.selected = 0
        elif self.state is MenuState.PAUSED:
            self.state = MenuState.PLAYING

    def player_died(self):
        """The player's health reached 0: open the dead menu."""
        if self.state in (MenuState.PLAYING, MenuState.PAUSED):
            self.state = MenuState.DEAD
            self.selected = 0

    def move_up(self):
        """Move the selection up, wrapping around."""
        if self.menu_open:
            self.selected = (self.selected - 1) % len(self.options)

    def move_down(self):
        """Move the selection down, wrapping around."""
        if self.menu_open:
            self.selected = (self.selected + 1) % len(self.options)

    def press_enter(self):
        """Activate the selected option; ignored when the menu is closed."""
        if self.menu_open:
            self._activate(self.options[self.selected])

    def click(self, index):
        """Activate the option at ``index`` (mouse click); out of range is a no-op."""
        if self.menu_open and 0 <= index < len(self.options):
            self._activate(self.options[index])

    def _activate(self, option):
        if option == "Resume":
            self.state = MenuState.PLAYING
        elif option == "Restart":
            self._reset_game()
            self.state = MenuState.PLAYING
        elif option == "Quit":
            self.state = MenuState.QUIT