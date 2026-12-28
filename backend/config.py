"""Paths and model choices."""

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
DATA = ROOT / "data"
SOUNDS = DATA / "sounds"
VOICES = DATA / "voices"
PROJECTS = DATA / "projects"
MOOD_EXAMPLES = ROOT / "examples" / "moods"
FRONTEND = ROOT / "frontend" / "dist"

SAMPLE_RATE = 24_000
ASR_RATE = 16_000

TTS_REPO = "k2-fsa/OmniVoice"
ASR_REPO = "deepdml/faster-whisper-large-v3-turbo-ct2"
SPEAKER_REPO = "microsoft/wavlm-base-plus-sv"
MATCHER_REPO = "laion/clap-htsat-unfused"
SOUNDS_REPO = "Fhrozen/FSD50k"

# Pinned, so an upstream change cannot alter the sound or the code that runs here.
REVISIONS = {
    TTS_REPO: "3fc979d1cd72492cd679c5ac2611e0d7ac047ba1",
    ASR_REPO: "4df90f75321148c3a29a9e2351b7ddf8f5b115a8",
    SPEAKER_REPO: "feb593a6c23c1cc3d9510425c29b0a14d2b07b1e",
    MATCHER_REPO: "8fa0f1c6d0433df6e97c127f64b2a1d6c0dcda8a",
    SOUNDS_REPO: "ccf1acaff12f3f4a4c10052dddafbb6d22152c9b",
}
IGNORED_FILES = ["*.wav", "*.png", "*.md", "optimizer*", "*.pt", "*.pth"]

LANGUAGE_NAMES = {"ur": "Urdu", "hi": "Hindi", "en": "English"}


@dataclass(frozen=True)
class Quality:
    steps: int
    takes: int
    """Most recordings per line. Recording stops early once a take is good enough."""


QUALITIES = {
    "fast": Quality(steps=16, takes=1),
    "balanced": Quality(steps=32, takes=3),
    "best": Quality(steps=32, takes=6),
}

# Download sizes in bytes, to show progress on first start.
DOWNLOADS = {
    TTS_REPO: 3_267_500_000,
    ASR_REPO: 1_621_000_000,
    SPEAKER_REPO: 404_600_000,
    MATCHER_REPO: 617_900_000,
}
