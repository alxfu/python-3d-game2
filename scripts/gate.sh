#!/usr/bin/env bash
# The gate command. Must exit 0. CI runs exactly this.
set -euo pipefail
cd "$(dirname "$0")/.."
export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-dummy}"
export SDL_AUDIODRIVER="${SDL_AUDIODRIVER:-dummy}"
uv run ruff check .
uv run pytest -q
uv run python -m game --smoke
