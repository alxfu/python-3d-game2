"""Code-generated audio: every sound effect and the music loop.

Pure Python (math, random, array) — no numpy, no audio file read or write
(AGENTS.md, spec 002 AC9). Buffers are 16-bit signed integers at
SAMPLE_RATE Hz, built with the array module. All designs are original.
"""

import math
import random
from array import array

SAMPLE_RATE = 22050

# Peak amplitude for generated samples, with headroom below the 16-bit limit.
AMPLITUDE = 12000

# Seed for the one use of randomness (the defeat shimmer), so generation is
# deterministic across runs.
_NOISE_SEED = 20261207


def _clamp16(value):
    """Clamp a float sample to the signed 16-bit range."""
    iv = round(value)
    if iv < -32768:
        return -32768
    if iv > 32767:
        return 32767
    return iv


def _square(phase):
    """Square wave in [-1, 1] from a phase angle."""
    return 1.0 if math.fmod(phase, 2.0 * math.pi) < math.pi else -1.0


def _sine(phase):
    """Sine wave in [-1, 1] from a phase angle."""
    return math.sin(phase)


def _triangle(phase):
    """Triangle wave in [-1, 1] from a phase angle."""
    return (2.0 / math.pi) * math.asin(math.sin(phase))


def _tone(duration, freq_fn, wave, amp_fn):
    """Render one SFX: a wave whose frequency and amplitude vary with time.

    freq_fn(t) and amp_fn(t) take the time in seconds; the result is a
    16-bit signed sample buffer.
    """
    n = int(duration * SAMPLE_RATE)
    buf = array("h")
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        phase += 2.0 * math.pi * freq_fn(t) / SAMPLE_RATE
        buf.append(_clamp16(wave(phase) * amp_fn(t) * AMPLITUDE))
    return buf


def _fire():
    # A descending square-wave zap: 880 Hz down to 110 Hz, fading out.
    return _tone(
        0.25,
        lambda t: 880.0 - 770.0 * (t / 0.25),
        _square,
        lambda t: 1.0 - 0.7 * (t / 0.25),
    )


def _enemy_hit():
    # A short click: a brief high square burst with a fast decay.
    return _tone(
        0.05,
        lambda t: 2000.0,
        _square,
        lambda t: math.exp(-t * 60.0),
    )


def _enemy_defeat():
    # A decaying noise shimmer: seeded noise under a decaying envelope,
    # plus a high wavering tone. Deterministic via the fixed seed.
    rng = random.Random(_NOISE_SEED)
    duration = 0.4
    n = int(duration * SAMPLE_RATE)
    buf = array("h")
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        decay = (1.0 - t / duration) ** 2
        phase += 2.0 * math.pi * (1200.0 + 300.0 * math.sin(2.0 * math.pi * 9.0 * t)) / SAMPLE_RATE
        noise = rng.uniform(-1.0, 1.0)
        buf.append(_clamp16((0.6 * noise + 0.4 * _sine(phase)) * decay * AMPLITUDE))
    return buf


def _player_hurt():
    # A low buzz: a 90 Hz square amplitude-modulated at 25 Hz.
    return _tone(
        0.3,
        lambda t: 90.0,
        _square,
        lambda t: 0.5 + 0.5 * math.sin(2.0 * math.pi * 25.0 * t),
    )


def _pickup():
    # A rising blip: 440 Hz up to 1320 Hz.
    return _tone(
        0.15,
        lambda t: 440.0 + 880.0 * (t / 0.15),
        _sine,
        lambda t: 1.0 - 0.4 * (t / 0.15),
    )


def _door():
    # A low mechanical whir: a 55 Hz square with a slow 7 Hz amplitude
    # wobble and a little seeded noise.
    rng = random.Random(_NOISE_SEED + 1)
    duration = 0.5
    n = int(duration * SAMPLE_RATE)
    buf = array("h")
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        phase += 2.0 * math.pi * 55.0 / SAMPLE_RATE
        wobble = 0.6 + 0.4 * math.sin(2.0 * math.pi * 7.0 * t)
        envelope = min(1.0, t / 0.05) * (1.0 - 0.5 * (t / duration))
        buf.append(_clamp16((_square(phase) + 0.3 * rng.uniform(-1.0, 1.0)) * wobble * envelope * AMPLITUDE))
    return buf


def _death():
    # A descending tone: a sine falling from 440 Hz to 55 Hz over a second.
    return _tone(
        1.0,
        lambda t: 440.0 - 385.0 * t,
        _sine,
        lambda t: 1.0 - 0.6 * t,
    )


_SFX = {
    "fire": _fire,
    "enemy_hit": _enemy_hit,
    "enemy_defeat": _enemy_defeat,
    "player_hurt": _player_hurt,
    "pickup": _pickup,
    "door": _door,
    "death": _death,
}

# The original music: an A-minor chiptune loop, 16 seconds, 120 BPM.
# Four two-second bars (Am F C G); the lead is a square-wave eighth-note
# arpeggio over a triangle-wave bass. The second pass lifts the lead an
# octave. The note sequence is original, written for this spec.
_MUSIC_CHORDS = (
    (110.00, (440.00, 523.25, 659.25)),  # Am: A2 bass, A4 C5 E5 lead
    (87.31, (349.23, 440.00, 523.25)),  # F:  F2 bass, F4 A4 C5 lead
    (130.81, (523.25, 659.25, 783.99)),  # C:  C3 bass, C5 E5 G5 lead
    (98.00, (392.00, 493.88, 587.33)),  # G:  G2 bass, G4 B4 D5 lead
)
_MUSIC_ARPEGGIO = (0, 1, 2, 1, 0, 1, 2, 1)  # eight eighth notes per bar
_MUSIC_SECONDS = 16.0

_music_cache = None


def _add_tone(mix, start, freq, n, wave, amp):
    """Add one fixed-frequency note into a float mix buffer at `start`."""
    phase = 0.0
    step = 2.0 * math.pi * freq / SAMPLE_RATE
    for i in range(n):
        mix[start + i] += wave(phase) * amp
        phase += step


def music_loop():
    """The original ~16-second music loop as a 16-bit signed sample buffer.

    Generated once and cached; deterministic across runs.
    """
    global _music_cache
    if _music_cache is not None:
        return _music_cache

    total = int(_MUSIC_SECONDS * SAMPLE_RATE)
    mix = [0.0] * total
    bar_n = int(2.0 * SAMPLE_RATE)  # one bar = 2 seconds at 120 BPM
    eighth_n = bar_n // 8
    pos = 0
    for pass_index in range(2):
        octave = 2.0 ** pass_index  # second pass: lead an octave up
        for bass_f, tones in _MUSIC_CHORDS:
            _add_tone(mix, pos, bass_f, bar_n, _triangle, 0.30)
            for step_index, tone_index in enumerate(_MUSIC_ARPEGGIO):
                _add_tone(
                    mix,
                    pos + step_index * eighth_n,
                    tones[tone_index] * octave,
                    eighth_n,
                    _square,
                    0.35,
                )
            pos += bar_n
    buf = array("h", (_clamp16(v * AMPLITUDE) for v in mix))
    _music_cache = buf
    return buf


def sfx(name):
    """Return the code-computed sample buffer for one named sound effect."""
    return _SFX[name]()


def generate_all():
    """Return every sound effect and the music loop as sample buffers."""
    buffers = {name: make() for name, make in _SFX.items()}
    buffers["music"] = music_loop()
    return buffers
