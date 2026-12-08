"""T012 smoke-run tests (AC1): the gate's headless smoke line.

AC1: ./scripts/gate.sh exits 0, including a headless smoke run
(SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy) that renders a fixed number
of frames of the level and generates every sound-effect and music buffer.

The tests set the dummy SDL drivers themselves so they pass under a bare
`uv run pytest` too; the gate exports them for the subprocess run.
"""

import ast
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

REPO = Path(__file__).resolve().parents[1]

# The eight buffers audio.generate_all() must produce (spec: seven SFX + music).
EXPECTED_BUFFERS = {
    "fire",
    "enemy_hit",
    "enemy_defeat",
    "player_hurt",
    "pickup",
    "door",
    "death",
    "music",
}


def test_smoke_renders_ten_frames_and_generates_every_audio_buffer():
    """AC1: the smoke run renders the fixed 10 frames and generates every
    sound-effect and music buffer, and reports both."""
    from game.main import smoke_run

    result = smoke_run()

    assert result["frames"] == 10
    assert set(result["buffers"]) == EXPECTED_BUFFERS
    assert all(len(buf) > 0 for buf in result["buffers"].values())
    # The music loop is the 16-second loop at 22050 Hz: 352800 samples.
    assert len(result["buffers"]["music"]) == 352800


def test_smoke_run_is_idempotent_and_leaves_pygame_uninitialised():
    """AC1 edge: running the smoke twice in one process works (the gate may
    run it after pytest in the same shell) and quits pygame cleanly."""
    import pygame

    from game.main import smoke_run

    first = smoke_run()
    second = smoke_run()
    assert first["frames"] == second["frames"] == 10
    assert not pygame.get_init()


def test_python_m_game_smoke_exits_zero_headless():
    """AC1: `python -m game --smoke` is the gate's smoke line; it must exit
    0 with the dummy SDL drivers, exactly as the gate runs it."""
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    proc = subprocess.run(
        [sys.executable, "-m", "game", "--smoke"],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "smoke ok" in proc.stdout


def test_main_smoke_flag_returns_zero_without_running_the_loop():
    """AC1: main(["--smoke"]) runs the smoke and returns 0 instead of
    entering the interactive game loop."""
    from game.main import main

    assert main(["--smoke"]) == 0


def test_gate_script_runs_ruff_pytest_and_the_smoke_line():
    """AC1: the gate was extended, never weakened — it still runs ruff and
    pytest and now also the headless smoke run."""
    text = (REPO / "scripts" / "gate.sh").read_text()
    assert "uv run ruff check ." in text
    assert "uv run pytest -q" in text
    assert "uv run python -m game --smoke" in text
    # The gate exports the dummy SDL drivers so the smoke line runs headless.
    assert 'export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-dummy}"' in text
    assert 'export SDL_AUDIODRIVER="${SDL_AUDIODRIVER:-dummy}"' in text


def test_only_main_imports_pygame():
    """Plan constraint: game/main.py is the only module that imports pygame;
    the rules modules stay pure Python and unit-testable."""
    for path in sorted((REPO / "game").glob("*.py")):
        tree = ast.parse(path.read_text())
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split(".")[0])
        if path.stem != "main":
            assert "pygame" not in modules, f"{path.name} imports pygame"