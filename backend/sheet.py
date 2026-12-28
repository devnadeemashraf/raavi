"""Read an episode sheet: what is spoken, how, the silences, and the sound design.

A sheet is plain text with "--- CHUNK_01 ---" and "--- BEAT 01 (...) ---" blocks of
"FIELD: value" lines. Text without such blocks is treated as a plain script.
"""

import re
from typing import Literal

from pydantic import BaseModel

from backend.moods import Style, find_mood
from backend.text import split_sentences

CueKind = Literal["transition", "foley"]

DEFAULT_PAUSE = 0.3
BED_LEVEL = -25.0
HARD_CUT = 0.15

BLOCK = re.compile(r"^-{3}\s*(CHUNK|BEAT)[_ ]*(\d+)\b.*?-{3}\s*$", re.MULTILINE)
SECTION = re.compile(r"^={5,}\s*$", re.MULTILINE)
FIELD = re.compile(r"^([A-Z][A-Z0-9_]+):[ \t]*(.*)$", re.MULTILINE)
SECONDS = r"(\d+(?:\.\d+)?)\s*s\b"
LEVEL = re.compile(r"\(?(-\d+(?:\.\d+)?)\s*dB\)?", re.IGNORECASE)
SILENT = re.compile(r"0%|\bmuted?\b|\bsilence\b", re.IGNORECASE)
CUE_SPLIT = re.compile(r"\s+plus\s+|,?\s*followed by\s+|;\s*", re.IGNORECASE)
CUE_NOISE = re.compile(r"^(?:and|then|into)\b|\bnon-musical\b|\([^)]*\)", re.IGNORECASE)


class Cue(BaseModel):
    kind: CueKind
    description: str
    level: float
    """Loudness in dB relative to the voice."""


class Bed(BaseModel):
    level: float = BED_LEVEL
    silent_start: float = 0
    silent_end: float = 0
    fade_end: float = HARD_CUT


class Chunk(BaseModel):
    text: str
    style: Style = "main"
    speed: float = 1.0
    pause: float = DEFAULT_PAUSE
    dead_silence: bool = False
    """Cut every other sound during the pause."""
    bed: Bed = Bed()
    cues: list[Cue] = []


class Sheet(BaseModel):
    title: str
    chunks: list[Chunk]


def _number(pattern: str, text: str, default: float) -> float:
    match = re.search(pattern, text, re.IGNORECASE)
    return float(match.group(1)) if match else default


def _cues(kind: CueKind, text: str, default_level: float) -> list[Cue]:
    if re.match(r"none\b", text, re.IGNORECASE):
        return []
    levels = [(match.start(), float(match.group(1))) for match in LEVEL.finditer(text)]
    # Words after the last level describe the mix, not another sound.
    end = levels[-1][0] if levels else len(text)
    cues = []
    position = 0
    for part in CUE_SPLIT.split(text[:end]):
        start = text.index(part, position)
        position = start + len(part)
        level = next((value for at, value in levels if at >= start), default_level)
        description = CUE_NOISE.sub(" ", LEVEL.sub(" ", part))
        description = re.sub(r"\s+", " ", description).strip(" ,.")
        if description:
            cues.append(Cue(kind=kind, description=description, level=level))
    return cues


def _bed(text: str) -> Bed:
    bed = Bed(level=_number(r"(-\d+(?:\.\d+)?)\s*dB", text, BED_LEVEL))
    if SILENT.search(text):
        bed.silent_start = _number(rf"first\s+{SECONDS}", text, 0)
        bed.silent_end = _number(rf"final\s+{SECONDS}", text, 0)
        if bed.silent_end and re.search(r"\bfades?\b", text, re.IGNORECASE):
            bed.fade_end = bed.silent_end
    return bed


def _blocks(source: str) -> dict[tuple[str, int], dict[str, str]]:
    marks = list(BLOCK.finditer(source))
    blocks = {}
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(source)
        body = SECTION.split(source[mark.end() : end])[0]
        fields = {name: value.strip() for name, value in FIELD.findall(body)}
        blocks[mark.group(1), int(mark.group(2))] = fields
    return blocks


def _plain(source: str) -> Sheet:
    chunks = [Chunk(text=sentence) for sentence in split_sentences(source)]
    return Sheet(title=chunks[0].text[:60] if chunks else "", chunks=chunks)


def read_sheet(source: str) -> Sheet:
    source = source.replace("\r\n", "\n")
    blocks = _blocks(source)
    beats = {}
    for (kind, number), fields in blocks.items():
        if kind == "BEAT":
            reference = re.search(r"\d+", fields.get("CHUNK_REF", ""))
            beats[int(reference.group()) if reference else number] = fields

    chunks = []
    for (kind, number), fields in blocks.items():
        text = fields.get("SPOKEN_TEXT_URDU") or fields.get("SPOKEN_TEXT", "")
        if kind != "CHUNK" or not text:
            continue
        beat = beats.get(number, {})
        settings = fields.get("TTS_SPEED_AND_SETTINGS", "")
        silence = fields.get("SILENCE_AFTER_CHUNK", "")
        chunks.append(
            Chunk(
                text=text,
                style=find_mood(fields.get("VOCAL_PERSONA_AND_EMOTION", ""), settings),
                speed=_number(r"speed\s*(\d+(?:\.\d+)?)", settings, 1.0),
                pause=_number(SECONDS, silence, DEFAULT_PAUSE),
                dead_silence="dead silence" in silence.lower(),
                bed=_bed(beat.get("BASE_BED_AUDIO", "")),
                cues=_cues("transition", beat.get("TRANSITION_SFX", "None"), -17)
                + _cues("foley", beat.get("ACTION_FOLEY", "None"), -15),
            )
        )
    if not chunks:
        return _plain(source)
    title = re.search(r"^EPISODE_TITLE:[ \t]*(.+)$", source, re.MULTILINE)
    return Sheet(title=title.group(1).strip() if title else chunks[0].text[:60], chunks=chunks)
