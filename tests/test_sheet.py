from pathlib import Path

from backend.pipeline import create_episode
from backend.sheet import read_sheet
from backend.store import Project

EXAMPLE = (Path(__file__).parent.parent / "examples" / "episode.txt").read_text(encoding="utf-8")


def test_reads_every_chunk_once_and_speaks_only_urdu():
    sheet = read_sheet(EXAMPLE)
    assert len(sheet.chunks) == 8
    assert sheet.title == "The Moonlight Seller"
    assert not any(char.isascii() and char.isalpha() for c in sheet.chunks for char in c.text)


def test_reads_speed_silence_and_mood():
    chunks = read_sheet(EXAMPLE).chunks
    assert (chunks[1].speed, chunks[1].pause) == (0.95, 0.4)
    assert [i for i, chunk in enumerate(chunks, 1) if chunk.dead_silence] == [5]


def test_reads_bed_silences():
    chunks = read_sheet(EXAMPLE).chunks
    assert chunks[4].bed.silent_end == 0.5
    assert chunks[5].bed.silent_start == 1.5
    assert (chunks[7].bed.level, chunks[7].bed.fade_end) == (-24, 1.2)


def test_splits_joined_sounds_and_keeps_their_levels():
    cues = read_sheet(EXAMPLE).chunks[2].cues
    assert [(cue.description, cue.level) for cue in cues] == [
        ("Crowd murmur", -16),
        ("children laughing", -18),
        ("footsteps running", -17),
    ]


def test_none_means_no_sound():
    chunks = read_sheet(EXAMPLE).chunks
    assert [cue.kind for cue in chunks[1].cues] == ["transition"]
    assert [cue.kind for cue in chunks[3].cues] == ["foley"]
    assert chunks[5].cues == []


def test_plain_text_is_a_script_too():
    sheet = read_sheet("پہلا جملہ۔ دوسرا جملہ۔")
    assert [chunk.text for chunk in sheet.chunks] == ["پہلا جملہ۔", "دوسرا جملہ۔"]


def test_creates_an_episode_from_a_sheet():
    episode = create_episode(Project(name="Test"), EXAMPLE)
    assert episode.language == "ur"
    assert sum(len(line.effects) for line in episode.lines) == 11
