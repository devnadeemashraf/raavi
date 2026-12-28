"""Turn the user's recordings into one short, clean reference clip with its transcript."""

from pathlib import Path

import numpy as np
import soundfile as sf

from backend import config, store
from backend.engine import Engine, read_audio
from backend.moods import LINES, Style
from backend.phonetics import compare

# OmniVoice clones best from 3 to 10 seconds; longer clips make it slower and less exact.
SHORTEST, IDEAL, LONGEST = 3.0, 8.0, 11.0
PAUSE = 0.12
MARGIN = 0.1
LONGEST_READING = 16.0
CORRECT_READING = 0.85


def pick_span(words: list, total: float) -> tuple[int, int] | None:
    """Choose the clearest run of words that starts and ends at a pause."""
    count = len(words)
    starts = [i for i in range(count) if i == 0 or words[i].start - words[i - 1].end >= PAUSE]
    ends = [i for i in range(count) if i == count - 1 or words[i + 1].start - words[i].end >= PAUSE]

    def rate(span: tuple[int, int]) -> float:
        run = words[span[0] : span[1] + 1]
        clarity = float(np.mean([word.probability for word in run]))
        return clarity - 0.03 * abs(run[-1].end - run[0].start - IDEAL)

    def search(start_points: list[int], end_points: list[int]) -> list[tuple[int, int]]:
        return [
            (a, b)
            for a in start_points
            for b in end_points
            if b >= a and SHORTEST <= words[b].end - words[a].start <= LONGEST
        ]

    # Someone who never pauses still gets a clip, cut between two words.
    spans = search(starts, ends) or search(list(range(count)), list(range(count)))
    if spans:
        return max(spans, key=rate)
    return (0, count - 1) if count and total <= LONGEST + 1 else None


def add_clip(engine: Engine, voice: store.Voice, style: Style, files: list[Path]) -> None:
    """Find the clearest few seconds in the files and store them for one speaking style."""
    best: tuple[float, np.ndarray, str] | None = None
    for file in files:
        audio = read_audio(file)
        total = len(audio) / config.SAMPLE_RATE
        words = engine.listen(audio, config.SAMPLE_RATE, voice.language)
        span = pick_span(words, total)
        if span is None:
            continue
        first, last = span
        before = words[first - 1].end if first else 0.0
        after = words[last + 1].start if last + 1 < len(words) else total
        start = max(before, words[first].start - MARGIN, 0.0)
        end = min(after, words[last].end + MARGIN, total)
        run = words[first : last + 1]
        clarity = float(np.mean([word.probability for word in run]))
        clip = audio[int(start * config.SAMPLE_RATE) : int(end * config.SAMPLE_RATE)]
        if best is None or clarity > best[0]:
            best = clarity, clip, "".join(word.word for word in run).strip()
    if best is None:
        raise ValueError("No clear speech was found. Record 5 to 30 seconds in a quiet room.")

    _, clip, transcript = best
    _store(voice, style, clip, transcript)


def add_reading(engine: Engine, voice: store.Voice, style: Style, file: Path) -> None:
    """Store a recording of the app's own line, after checking that it was read correctly."""
    line = LINES[voice.language]
    audio = read_audio(file)
    words = engine.listen(audio, config.SAMPLE_RATE, voice.language)
    if not words:
        raise ValueError("Nothing was heard. Check that the right microphone is used.")
    heard = "".join(word.word for word in words).strip()
    if compare(line, heard).score < CORRECT_READING:
        raise ValueError(f"The reading differs from the line. Please read it again. Heard: {heard}")
    start = max(words[0].start - MARGIN, 0)
    end = words[-1].end + 2 * MARGIN
    if end - start > LONGEST_READING:
        raise ValueError(f"Please read a little faster: at most {LONGEST_READING:.0f} seconds.")
    clip = audio[int(start * config.SAMPLE_RATE) : int(end * config.SAMPLE_RATE)]
    _store(voice, style, clip, line)


def _store(voice: store.Voice, style: Style, clip: np.ndarray, transcript: str) -> None:
    voice.folder.mkdir(parents=True, exist_ok=True)
    sf.write(voice.audio(style), clip, config.SAMPLE_RATE)
    if style == "main":
        voice.hum.unlink(missing_ok=True)  # It was made from the old sample.
    voice.clips[style] = store.Clip(transcript=transcript, seconds=len(clip) / config.SAMPLE_RATE)
    store.save(voice)
