"""--version flag tests (autocode card t_0c05afe4).

Goal: `python -m game --version` prints `python-3d-game <version>` with the
version taken from pyproject.toml and exits 0 without opening a window.

The window-opening functions (run_game, smoke_run) are stubbed only to
detect the side effect the goal forbids; the flag handling itself is the
thing under test and is never stubbed.
"""

import os
import subprocess
import sys
import tomllib
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
# Suppress pygame's import-time banner so capsys sees only the flag's output.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

REPO = Path(__file__).resolve().parents[1]


def _pyproject_version():
    """The version pyproject.toml declares — the goal's source of truth."""
    with (REPO / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)["project"]["version"]


def _forbid_window(monkeypatch):
    """Make any window-opening call fail the test instead of hanging."""
    import game.main

    def opened_window():
        raise AssertionError("the --version flag opened a window")

    monkeypatch.setattr(game.main, "run_game", opened_window)
    monkeypatch.setattr(game.main, "smoke_run", opened_window)


def test_version_flag_prints_name_and_pyproject_version(capsys, monkeypatch):
    """Goal: main(["--version"]) prints `python-3d-game <version>` with the
    version taken from pyproject.toml, returns 0, and opens no window."""
    import pygame

    from game.main import main

    _forbid_window(monkeypatch)

    assert main(["--version"]) == 0
    assert capsys.readouterr().out == f"python-3d-game {_pyproject_version()}\n"
    # No window: pygame was never initialised.
    assert not pygame.get_init()


def test_version_flag_wins_over_other_flags(capsys, monkeypatch):
    """Goal edge: with --version plus another flag, the version still prints
    and no window opens."""
    from game.main import main

    _forbid_window(monkeypatch)

    assert main(["--version", "--smoke"]) == 0
    assert capsys.readouterr().out == f"python-3d-game {_pyproject_version()}\n"


def test_python_m_game_version_exits_zero_headless():
    """Goal: `python -m game --version` exits 0 with the dummy SDL drivers,
    printing exactly one line `python-3d-game <version>`."""
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    proc = subprocess.run(
        [sys.executable, "-m", "game", "--version"],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == f"python-3d-game {_pyproject_version()}\n"