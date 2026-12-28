import numpy as np
import pyloudnorm
import pytest
import soundfile as sf

from backend.mixer import (
    CEILING_DB,
    LEAD_IN,
    MASTER_LUFS,
    RATE,
    Placed,
    Segment,
    gain,
    hum_loop,
    mix,
)
from backend.sheet import Bed


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    """Two spoken lines; the first ends in a second of dead silence."""
    random = np.random.default_rng(0)
    hiss = tmp_path_factory.mktemp("sounds") / "hiss.wav"
    sf.write(hiss, random.standard_normal(RATE * 6) * 0.2, RATE)
    time = np.arange(RATE * 2) / RATE
    tone = sum(np.sin(2 * np.pi * 120 * n * time) / n for n in range(1, 9))
    voice = (tone * 0.1 * (1 + 0.5 * np.sin(2 * np.pi * 3 * time))).astype(np.float32)
    wind = Placed(hiss, "foley", -15)
    first = Segment(voice, "main", 1.0, True, Bed(silent_end=1.0), [wind])
    second = Segment(voice, "soft", 0.5, False, Bed(), [wind])
    return mix([first, second], voice)


def test_reaches_platform_loudness_without_clipping(result):
    level = pyloudnorm.Meter(RATE).integrated_loudness(result.master.T)
    assert level == pytest.approx(MASTER_LUFS, abs=0.7)
    assert np.abs(result.master).max() <= gain(CEILING_DB) + 1e-6


def test_dead_silence_is_silent_and_sound_returns(result):
    end = round((LEAD_IN + 3) * RATE)
    assert np.abs(result.master[:, end - RATE // 2 : end - RATE // 20]).max() < 1e-4
    assert np.abs(result.effects[:, end + RATE // 2 : end + RATE]).max() > 1e-3


def test_effects_and_bed_stay_below_the_voice(result):
    def level(audio):
        return np.sqrt((audio[:, RATE : 2 * RATE] ** 2).mean())

    assert level(result.bed) < level(result.effects) < level(result.voice)


def test_bed_can_be_left_out():
    line = Segment(np.ones(RATE, dtype=np.float32) * 0.1, "main", 0.3, False, Bed())
    assert not mix([line], None).bed.any()


def test_hum_loop_joins_without_a_click():
    time = np.arange(RATE * 3) / RATE
    takes = [
        sum(np.sin(2 * np.pi * pitch * n * time) / n for n in range(1, 6)).astype(np.float32) * 0.1
        for pitch in (200, 205, 210)
    ]
    loop = hum_loop(takes)
    seam = np.abs(loop[:, 0] - loop[:, -1]).max()
    assert seam <= np.abs(np.diff(loop, axis=1)).max() * 1.5
