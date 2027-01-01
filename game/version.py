"""The version string, read from pyproject.toml.

Kept free of pygame so ``python -m game --version`` can answer without
importing the window stack and printing exactly one line.
"""

import tomllib
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def version_string():
    """``python-3d-game <version>`` with the name and version from
    pyproject.toml."""
    with PYPROJECT.open("rb") as handle:
        data = tomllib.load(handle)
    return f"{data['project']['name']} {data['project']['version']}"