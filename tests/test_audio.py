"""AC9: sound effects and music are code-computed sample sequences with no
audio file read, and the repo contains no audio asset files.

The tests check the concrete properties the spec names: 16-bit signed sample
buffers at 22050 Hz, a ~16-second music loop, deterministic generation, no
file I/O during generation, and a repo scan for audio asset extensions.
"""

import builtins
import io
import itertools
from array import array
from pathlib import Path

import pytest

from game import audio

REPO_ROOT = Path(__file__).resolve().parents[1]

# The extensions AC9 forbids as audio asset files.
AUDIO_EXTENSIONS = {".wav", ".mp3", ".ogg", ".mod", ".it", ".xm", ".flac"}

# Every buffer generate_all() must return: the seven SFX plus the music loop.
EXPECTED_NAMES = {
    "fire",
    "enemy_hit",
    "enemy_defeat",
    "player_hurt",
    "pickup",
    "door",
    "death",
    "music",
}


def _crossings_per_second(samples, start, end):
    """Count sign changes per second in samples[start:end] (a pitch proxy)."""
    seg = samples[start:end]
    crossings = sum(1 for a, b in itertools.pairwise(seg) if (a < 0) != (b < 0))
    return crossings / ((end - start) / audio.SAMPLE_RATE)


def test_ac9_sample_rate_is_22050():
    # The plan fixes the sample rate at 22050 Hz.
    assert audio.SAMPLE_RATE == 22050


def test_ac9_generate_all_returns_every_sfx_and_music():
    # AC9: every sound effect and the music loop are generated.
    buffers = audio.generate_all()
    assert set(buffers) == EXPECTED_NAMES


def test_ac9_every_buffer_is_a_16bit_signed_sample_sequence():
    # AC9: each buffer is a code-computed sequence of 16-bit signed samples.
    for name, buf in audio.generate_all().items():
        assert isinstance(buf, array), name
        assert buf.typecode == "h", name
        assert len(buf) > 0, name
        assert min(buf) >= -32768, name
        assert max(buf) <= 32767, name


def test_ac9_generation_reads_no_file(monkeypatch):
    # AC9: no audio file read — generation must not open any file.
    def guard(*args, **kwargs):
        raise AssertionError("audio generation must not read files")

    monkeypatch.setattr(builtins, "open", guard)
    monkeypatch.setattr(io, "open", guard)
    try:
        buffers = audio.generate_all()
    finally:
        monkeypatch.undo()
    assert set(buffers) == EXPECTED_NAMES


def test_ac9_repo_contains_no_audio_asset_files():
    # AC9: the repo contains no audio asset files anywhere. Dependency and
    # build trees (.venv, __pycache__, ...) are gitignored installs, not repo
    # content, so they are skipped — pygame-ce itself ships example .wav files.
    skip = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache",
            ".worktrees", "node_modules", "build", "dist", "vendor"}
    offenders = []
    for path in REPO_ROOT.rglob("*"):
        if skip & set(path.parts):
            continue
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
            offenders.append(str(path.relative_to(REPO_ROOT)))
    assert offenders == []


def test_ac9_fire_zap_descends_in_pitch():
    # The fire SFX is a descending square-wave zap: the pitch (zero-crossing
    # rate) of the first quarter is clearly higher than the last quarter's.
    buf = audio.sfx("fire")
    q = len(buf) // 4
    first = _crossings_per_second(buf, 0, q)
    last = _crossings_per_second(buf, len(buf) - q, len(buf))
    assert first > 800  # starts near 880 Hz -> ~1760 crossings/s
    assert last > 100  # ends near 110 Hz -> ~220 crossings/s, not silence
    assert first > last


def test_ac9_pickup_blip_rises_in_pitch():
    # The pickup SFX is a rising blip: the last quarter is higher-pitched
    # than the first quarter.
    buf = audio.sfx("pickup")
    q = len(buf) // 4
    first = _crossings_per_second(buf, 0, q)
    last = _crossings_per_second(buf, len(buf) - q, len(buf))
    assert last > first
    assert last > 500  # ends near 1320 Hz -> ~2640 crossings/s


def test_ac9_death_tone_descends_in_pitch():
    # The death SFX is a descending tone: first quarter higher than last.
    buf = audio.sfx("death")
    q = len(buf) // 4
    first = _crossings_per_second(buf, 0, q)
    last = _crossings_per_second(buf, len(buf) - q, len(buf))
    assert first > 500  # starts near 440 Hz -> ~880 crossings/s
    assert first > last


def test_ac9_music_loop_is_about_sixteen_seconds():
    # The plan: an original ~16-second music loop.
    seconds = len(audio.music_loop()) / audio.SAMPLE_RATE
    assert 14.0 <= seconds <= 18.0


def test_ac9_generation_is_deterministic():
    # Fixed original note sequence and seeded noise: two runs are identical.
    assert audio.generate_all() == audio.generate_all()


def test_ac9_unknown_sfx_name_raises():
    # Edge case: only the seven named SFX exist.
    with pytest.raises(KeyError):
        audio.sfx("does_not_exist")
