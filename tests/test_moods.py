from pathlib import Path

from backend import config
from backend.moods import LINES, MOODS, closest_recorded, find_mood
from backend.phonetics import compare
from backend.sheet import read_sheet

EXAMPLE = (Path(__file__).parent.parent / "examples" / "episode.txt").read_text(encoding="utf-8")


def test_reads_the_mood_of_every_chunk():
    styles = [chunk.style for chunk in read_sheet(EXAMPLE).chunks]
    assert styles == [
        *("main", "reverent", "lively", "mocking"),
        *("tense", "calm", "intense", "soft"),
    ]


def test_no_direction_means_normal():
    assert find_mood("", "Speed 1.0x.") == "main"


def test_missing_moods_use_the_closest_one():
    assert closest_recorded("mocking", {"main", "lively"}) == "lively"
    assert closest_recorded("mocking", {"main"}) == "main"
    assert closest_recorded("tense", {"main", "soft"}) == "soft"
    assert all(closest_recorded(mood.style, {"main"}) == "main" for mood in MOODS)


def test_the_line_is_the_same_in_urdu_and_hindi():
    assert compare(LINES["ur"], LINES["hi"]).score > 0.85


def test_every_mood_has_an_example():
    assert all((config.MOOD_EXAMPLES / f"{mood.style}.mp3").exists() for mood in MOODS)
