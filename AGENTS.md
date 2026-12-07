# python-3d-game

A small first-person 3D game in Python: one level, in the style of early 1990s
corridor shooters. It is the pilot project of Alex's Hermes software factory.
This file is the project's constitution. Every worker reads it before acting.

## Principles

1. **Original work only.** The level, enemies, art, sounds and names are our
   own. Classic games set the genre and the feel; never reproduce their maps,
   sprites, textures, sounds, names or text.
2. **PG-13.** No blood, no gore. Hits and defeats use non-violent effects
   (flash, dissolve, puff of sparks).
3. **No external art pipeline.** Textures and sprites are drawn by code or are
   small hand-made files in the repo. No image generation, no downloaded
   asset packs.
4. **Small and readable.** The smallest design that meets the spec. Each new
   dependency needs a one-line reason in the feature's plan.md.
5. **Spec first.** Nothing is built without an approved spec in `specs/`.
   Specs follow the skill `factory-spec`.

## Stack

- Python 3.12 or newer, managed with `uv`. Never use system pip.
- Runtime dependencies are declared in `pyproject.toml`. `pygame-ce` is the
  expected choice for window, input and sound; the first plan.md confirms it
  or justifies another.
- Dev tools: `pytest`, `ruff`.

## Layout

```
game/            the package (importable as `game`)
tests/           pytest tests, test_*.py
specs/NNN-slug/  spec.md, plan.md, tasks.md per feature
scripts/gate.sh  the gate command
```

Game rules (map, collision, movement, pickups, doors) are pure Python with no
window or audio dependency, so they can be unit-tested. Rendering and input
sit in separate modules on top.

## Gate command

```
./scripts/gate.sh
```

It runs the linter and the tests and must exit 0. CI on GitHub runs the same
script on every pull request. Features extend the script (for example with a
headless run that renders a fixed number of frames); they never weaken it.

Headless runs set `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy`. There
is no display on the build host or in CI.

## Git

- `main` is protected by convention: nobody pushes to it. Work reaches `main`
  only through a pull request that Alex merges.
- Branches: `spec/NNN-slug` for specs, `task/NNN-slug/TNNN` for one task,
  `feature/NNN-slug` for the integrated feature that becomes the pull request.
- Commits: `test(TNNN): ...` before `feat(TNNN): ...`, so the order is visible.
- Never commit secrets, tokens or `.env` files.
