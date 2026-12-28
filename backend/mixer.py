"""Place voice, effects and vocal bed on one timeline and master the result."""

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import librosa
import numpy as np
import pyloudnorm
import soundfile as sf
from pedalboard import (
    Compressor,
    HighpassFilter,
    Limiter,
    LowpassFilter,
    Pedalboard,
    PitchShift,
    Reverb,
)
from pedalboard.io import AudioFile
from scipy.ndimage import uniform_filter1d

from backend.engine import read_audio
from backend.moods import BY_STYLE, Style
from backend.sheet import Bed, CueKind

RATE = 48_000
MASTER_LUFS = -14.0  # What the short-video platforms play at.
CEILING_DB = -1.0
LEAD_IN = 0.25
TAIL = 0.6
LONG_SOUND = 4.0
"""Recordings longer than this are atmospheres: they fill the whole line."""
TRANSITION_LENGTH = 1.6
HIT_LENGTH = 3.0
DUCK_DB = -5.0


@dataclass
class Placed:
    """One sound effect."""

    path: Path
    kind: CueKind
    level: float


@dataclass
class Segment:
    """One spoken line, the silence after it, and what plays underneath."""

    voice: np.ndarray
    style: Style
    pause: float
    dead_silence: bool
    bed: Bed
    effects: list[Placed] = field(default_factory=list)


@dataclass
class Mix:
    voice: np.ndarray
    effects: np.ndarray
    bed: np.ndarray
    master: np.ndarray


def gain(level: float) -> float:
    return 10 ** (level / 20)


def _seconds(value: float) -> int:
    return round(value * RATE)


def loudness(audio: np.ndarray) -> float:
    """Level of the loudest 0.4 seconds, so quiet stretches do not count."""
    mono = audio if audio.ndim == 1 else audio.mean(axis=0)
    if not mono.size:
        return 0.0
    power = uniform_filter1d(mono.astype(np.float64) ** 2, min(_seconds(0.4), mono.size))
    return float(np.sqrt(max(power.max(), 0)))


def _fade(audio: np.ndarray, start: float, end: float) -> np.ndarray:
    audio = audio.copy()
    size = audio.shape[-1]
    head, tail = min(_seconds(start), size // 2), min(_seconds(end), size // 2)
    if head:
        audio[..., :head] *= np.sin(np.linspace(0, np.pi / 2, head)) ** 2
    if tail:
        audio[..., -tail:] *= np.cos(np.linspace(0, np.pi / 2, tail)) ** 2
    return audio


@lru_cache(maxsize=128)
def _load_effect(path: Path) -> np.ndarray:
    audio = read_audio(path, RATE)
    loud = np.flatnonzero(np.abs(audio) > 0.05 * (np.abs(audio).max(initial=0) or 1))
    return audio[max(0, loud[0] - _seconds(0.02)) :] if loud.size else audio


def _stretch_to(audio: np.ndarray, length: int) -> np.ndarray:
    """Repeat an atmosphere with crossfades until it is long enough."""
    overlap = min(_seconds(0.5), audio.size // 3)
    result = audio
    while result.size < length and overlap:
        ramp = np.linspace(0, 1, overlap)
        joint = result[-overlap:] * np.sqrt(1 - ramp) + audio[:overlap] * np.sqrt(ramp)
        result = np.concatenate([result[:-overlap], joint, audio[overlap:]])
    return result[:length]


def _voice_chain(audio: np.ndarray) -> np.ndarray:
    chain = Pedalboard(
        [
            HighpassFilter(75),
            Compressor(threshold_db=-22, ratio=2.5, attack_ms=8, release_ms=120),
        ]
    )
    return chain(audio.astype(np.float32), RATE)


def _steady_part(take: np.ndarray) -> tuple[np.ndarray, float, float] | None:
    """The longest held note of a take, its pitch, and how much that pitch wobbles."""
    hop = 1024
    pitch, voiced, _ = librosa.pyin(take, fmin=70, fmax=450, sr=RATE, hop_length=hop)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], voiced.astype(int), [0]])))
    runs = list(zip(edges[::2], edges[1::2], strict=True))
    if not runs:
        return None
    start, end = max(runs, key=lambda run: run[1] - run[0])
    if (end - start) * hop < _seconds(1.2):
        return None
    note = pitch[start:end]
    return take[start * hop : end * hop], float(np.median(note)), float(note.std() / note.mean())


def hum_loop(takes: list[np.ndarray]) -> np.ndarray:
    """Layer takes of the narrator humming into one calm stereo loop. No instrument is involved."""
    notes = [note for take in takes if (note := _steady_part(take))]
    if len(notes) < 2:
        raise ValueError("This voice could not hum. Choose another background for the project.")
    notes = sorted(notes, key=lambda note: note[2])[:4]
    target = float(np.median([pitch for _, pitch, _ in notes]))
    tuned = []
    for audio, pitch, _ in notes:
        steps = float(12 * np.log2(target / pitch))
        shifted = Pedalboard([PitchShift(steps)])(audio.astype(np.float32), RATE)
        faded = _fade(shifted, 0.6, 0.6)
        tuned.append(faded / (loudness(faded) or 1))

    # Each side repeats the notes in its own order, so breaths never fall together.
    hop = min(audio.size for audio in tuned) - _seconds(0.6)
    rounds = 2 * len(tuned)
    length = hop * rounds
    loop = np.zeros((2, length), dtype=np.float32)
    for side, channel in enumerate(loop):
        for position in range(rounds):
            audio = tuned[(position + side * len(tuned) // 2) % len(tuned)]
            start = position * hop + side * hop // 2
            np.add.at(channel, np.arange(start, start + audio.size) % length, audio)
    center = loop.mean(axis=0)
    loop = 0.6 * loop + 0.4 * center
    room = Pedalboard(
        [
            HighpassFilter(90),
            LowpassFilter(3000),
            Reverb(room_size=0.7, wet_level=0.25, dry_level=0.7),
        ]
    )
    # Play it twice and keep the second half: the reverb then runs across the seam.
    return room(np.tile(loop, 2), RATE)[:, length:]


def _bed_curve(segments: list[Segment], starts: list[int], ends: list[int], total: int):
    """The loudness of the bed over time, following the sheet's levels and silences."""
    points: list[tuple[float, float]] = [(0, 0.0)]

    def move(at: float, value: float, ramp: float) -> None:
        at = max(at, points[-1][0])
        points.append((at, points[-1][1]))
        points.append((at + _seconds(ramp), value))

    for segment, start, end in zip(segments, starts, ends, strict=True):
        level = gain(segment.bed.level)
        if segment.bed.silent_start:
            move(start, 0, 0.1)
            move(start + _seconds(segment.bed.silent_start), level, 0.8)
        else:
            move(start, level, 0.6)
        quiet = segment.bed.silent_end or (segment.pause if segment.dead_silence else 0)
        if quiet:
            ramp = segment.bed.fade_end
            move(end - _seconds(quiet), 0, ramp)
    move(max(ends[-1], total - _seconds(TAIL)), 0, TAIL)
    times, values = zip(*points, strict=True)
    return np.interp(np.arange(total), times, values)


def _place_effects(track: np.ndarray, segment: Segment, start: int, end: int, voice: float) -> None:
    if segment.dead_silence:
        end -= _seconds(segment.pause)
    start += _seconds(segment.bed.silent_start)
    room = end - start
    foley = [effect for effect in segment.effects if effect.kind == "foley"]
    for effect in segment.effects:
        audio = _load_effect(effect.path)
        offset = 0
        if effect.kind == "transition":
            audio = _fade(audio[: _seconds(TRANSITION_LENGTH)], 0.02, 0.4)
        elif audio.size > _seconds(LONG_SOUND):
            audio = _fade(_stretch_to(audio, room), 0.35, 0.5)
        else:
            # Several short sounds follow one another through the line.
            offset = int(room * 0.75 * foley.index(effect) / len(foley))
            audio = _fade(audio[: _seconds(HIT_LENGTH)], 0.005, 0.25)
        first = start + offset
        limit = end if segment.dead_silence else track.shape[1]
        audio = audio[: max(0, limit - first)]
        if peak := loudness(audio):
            if first + audio.size == end:
                audio = _fade(audio, 0, 0.08)
            track[:, first : first + audio.size] += audio * (voice * gain(effect.level) / peak)


def mix(segments: list[Segment], bed: np.ndarray | None) -> Mix:
    """The bed is a mono or stereo loop, or None for no background."""
    starts, ends = [], []
    position = _seconds(LEAD_IN)
    for segment in segments:
        starts.append(position)
        position += segment.voice.size + _seconds(segment.pause)
        ends.append(position)
    total = position + _seconds(TAIL)

    voice = np.zeros(total, dtype=np.float32)
    for segment, start in zip(segments, starts, strict=True):
        level = loudness(segment.voice)
        balanced = segment.voice * (0.1 * gain(BY_STYLE[segment.style].gain) / (level or 1))
        voice[start : start + segment.voice.size] = _fade(balanced, 0.005, 0.02)
    voice = _voice_chain(voice)
    level = loudness(voice)

    effects = np.zeros((2, total), dtype=np.float32)
    for segment, start, end in zip(segments, starts, ends, strict=True):
        _place_effects(effects, segment, start, end, level)
    # Effects step back a little while somebody speaks.
    speaking = np.sqrt(uniform_filter1d(voice.astype(np.float64) ** 2, _seconds(0.25)).clip(0))
    amount = uniform_filter1d((speaking / level * 3).clip(0, 1), _seconds(0.15))
    effects *= (1 - amount * (1 - gain(DUCK_DB))).astype(np.float32)

    hum = np.zeros((2, total), dtype=np.float32)
    if bed is not None and bed.size:
        hum[:] = np.take(np.atleast_2d(bed), np.arange(total), axis=1, mode="wrap")
        hum *= level / (loudness(hum) or 1)
        hum *= _bed_curve(segments, starts, ends, total).astype(np.float32)

    return _master(np.stack([voice, voice]), effects, hum)


def _master(voice: np.ndarray, effects: np.ndarray, hum: np.ndarray) -> Mix:
    """Bring the mix to platform loudness. The stems get the same gain, so they still add up."""
    meter = pyloudnorm.Meter(RATE)
    together = voice + effects + hum
    boost = gain(MASTER_LUFS - meter.integrated_loudness(together.T))
    limiter = Pedalboard([Limiter(threshold_db=CEILING_DB - 0.5, release_ms=80)])
    master = limiter((together * boost).astype(np.float32), RATE)
    trim = gain(MASTER_LUFS - meter.integrated_loudness(master.T))
    peak = float(np.abs(master).max()) or 1
    master = master * min(trim, gain(CEILING_DB) / peak)
    return Mix(voice * boost, effects * boost, hum * boost, master)


def save(result: Mix, folder: Path) -> float:
    """Write the finished mix and its stems. Returns the length in seconds."""
    stems = folder / "stems"
    stems.mkdir(parents=True, exist_ok=True)
    for name in ("voice", "effects", "bed"):
        sf.write(stems / f"{name}.wav", getattr(result, name).T, RATE, subtype="PCM_24")
    sf.write(folder / "final.wav", result.master.T, RATE, subtype="PCM_24")
    with AudioFile(str(folder / "final.mp3"), "w", RATE, 2, quality=320) as file:
        file.write(result.master.astype(np.float32))
    return result.master.shape[1] / RATE
