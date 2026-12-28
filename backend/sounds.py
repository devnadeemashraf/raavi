"""Find sound effects by description in FSD50K, a library of 51,000 recordings.

Only public-domain clips are used, so no credits are needed. Music is kept out twice: by the
library's labels and titles, and by listening to every clip before it is accepted.
"""

import csv
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import hf_hub_download
from pydantic import BaseModel
from transformers import ClapModel, ClapProcessor

from backend import config
from backend.engine import model_path, read_audio

MATCHER_RATE = 48_000
CANDIDATES = 8
SPLITS = ("dev", "eval")
INDEX = config.SOUNDS / "index.json"
VECTORS = config.SOUNDS / "vectors.npy"

BANNED_LABELS = {
    "Music",
    "Musical_instrument",
    "Singing",
    "Speech",
    "Speech_synthesizer",
    "Ringtone",
    "Chime",
    "Bell",
    "Alarm",
    "Fart",
    "Burping_and_eructation",
    "Toilet_flush",
    "Gunshot_and_gunfire",
}
# Crowds are also labelled as speech, and are wanted.
CROWD_LABELS = {"Crowd", "Chatter", "Laughter", "Cheering"}
BANNED_WORDS = re.compile(
    r"\b(?:music|melod|songs?\b|beats?\b|loop|bpm|synth|piano|guitar|violin|cello|flute|drum|"
    r"tabla|sitar|trumpet|horns?\b|organ\b|harp|bass\b|chords?\b|notes?\b|tones?\b|tun(?:e|ing)|"
    r"choir|sing(?:s|ing|ers?)?\b|chant|vocal|chime|bells?\b|gong|cymbal|snare|hi-?hat|percuss|"
    r"orchestra|instrument|jingle|remix|dj\b|techno|game|8.?bit|laser|robot|alien|zombie|monster)",
    re.IGNORECASE,
)
MUSIC_PROMPTS = [
    "music with instruments",
    "a musical melody",
    "a synthesizer or piano note",
    "drums and percussion rhythm",
    "a person singing",
]
MOST_MUSIC = 0.25
"""Clips that resemble any of the music prompts more than this are refused."""


class Sound(BaseModel):
    id: str
    title: str
    split: str
    text: str

    @property
    def file(self) -> str:
        return f"clips/{self.split}/{self.id}.wav"

    @property
    def path(self) -> Path:
        return config.SOUNDS / self.file


def _library_file(name: str) -> Path:
    path = config.SOUNDS / name
    if path.exists():
        return path
    return Path(
        hf_hub_download(
            config.SOUNDS_REPO,
            name,
            repo_type="dataset",
            revision=config.REVISIONS[config.SOUNDS_REPO],
            local_dir=config.SOUNDS,
        )
    )


def _readable(text: str) -> str:
    text = re.sub(r"\.(wav|aiff?|mp3|flac|ogg)\b", "", text, flags=re.IGNORECASE)
    return re.sub(r"[\W_\d]+", " ", text).strip()


def list_allowed() -> list[Sound]:
    sounds = []
    for split in SPLITS:
        with _library_file(f"labels/{split}.csv").open(encoding="utf-8") as file:
            labels = {row["fname"]: row["labels"].split(",") for row in csv.DictReader(file)}
        info = json.loads(
            _library_file(f"metadata/{split}_clips_info_FSD50K.json").read_text(encoding="utf-8")
        )
        for key, clip in info.items():
            tags = " ".join(clip["tags"])
            kinds = set(labels.get(key, []))
            banned = kinds & BANNED_LABELS
            if kinds & CROWD_LABELS:
                banned -= {"Speech"}
            if (
                not kinds
                or banned
                or "publicdomain/zero" not in clip["license"]
                or BANNED_WORDS.search(f"{clip['title']} {tags}")
            ):
                continue
            title = _readable(clip["title"])
            text = f"{title}. {_readable(' '.join(sorted(kinds)))}. {_readable(tags)}"[:300]
            sounds.append(Sound(id=key, title=title, split=split, text=text))
    return sounds


def _download(sounds: list[Sound]) -> None:
    with ThreadPoolExecutor(CANDIDATES) as pool:
        list(pool.map(lambda sound: _library_file(sound.file), sounds))


class SoundLibrary:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._matcher: tuple[ClapModel, ClapProcessor] | None = None
        self._sounds: list[Sound] = []
        self._vectors = np.empty((0, 512), dtype=np.float32)
        self._music: np.ndarray | None = None

    def _load(self) -> tuple[ClapModel, ClapProcessor]:
        if self._matcher is None:
            path = model_path(config.MATCHER_REPO)
            self._matcher = (
                ClapModel.from_pretrained(path).eval(),
                ClapProcessor.from_pretrained(path),
            )
        return self._matcher

    def _embed(self, **inputs) -> np.ndarray:
        model, processor = self._load()
        batch = processor(return_tensors="pt", padding=True, **inputs).to(model.device)
        with torch.inference_mode():
            embed = model.get_text_features if "text" in inputs else model.get_audio_features
            result = embed(**batch)
        vectors = getattr(result, "pooler_output", result).cpu().numpy()
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    def prepare(self) -> None:
        """Build the search index once, then load it from disk."""
        with self._lock:
            if self._sounds:
                return
            if not VECTORS.exists():
                config.SOUNDS.mkdir(parents=True, exist_ok=True)
                sounds = list_allowed()
                # Similar lengths together need less padding, which saves most of the time.
                sounds.sort(key=lambda sound: len(sound.text))
                matcher, _ = self._load()
                if torch.cuda.is_available():
                    matcher.to("cuda")
                parts = [
                    self._embed(text=[sound.text for sound in sounds[i : i + 64]])
                    for i in range(0, len(sounds), 64)
                ]
                matcher.to("cpu")
                torch.cuda.empty_cache()
                INDEX.write_text(
                    json.dumps([sound.model_dump() for sound in sounds]), encoding="utf-8"
                )
                np.save(VECTORS, np.concatenate(parts))
            index = json.loads(INDEX.read_text(encoding="utf-8"))
            self._vectors = np.load(VECTORS)
            self._sounds = [Sound(**item) for item in index]

    def get(self, sound_id: str) -> Sound | None:
        self.prepare()
        return next((sound for sound in self._sounds if sound.id == sound_id), None)

    def _search(self, description: str) -> tuple[np.ndarray, list[Sound]]:
        wanted = self._embed(text=[f"the sound of {description.lower()}"])[0]
        order = np.argsort(-(self._vectors @ wanted))[:CANDIDATES]
        return wanted, [self._sounds[i] for i in order]

    def fetch(self, descriptions: list[str]) -> None:
        """Download what these descriptions will need, so that find() does not have to wait."""
        self.prepare()
        for description in descriptions:
            with self._lock:
                _, sounds = self._search(description)
            _download(sounds)

    def find(self, description: str) -> list[Sound]:
        """The best matches first. Every one was downloaded and checked for music."""
        self.prepare()
        with self._lock:
            wanted, sounds = self._search(description)
            _download(sounds)
            if self._music is None:
                self._music = self._embed(text=MUSIC_PROMPTS)
            clips = [read_audio(sound.path, MATCHER_RATE)[: 10 * MATCHER_RATE] for sound in sounds]
            heard = self._embed(audio=clips, sampling_rate=MATCHER_RATE)
            fit = heard @ wanted
            music = (heard @ self._music.T).max(axis=1)
            ranked = sorted(zip(sounds, fit, music, strict=True), key=lambda item: -item[1])
            return [sound for sound, score, tune in ranked if tune < MOST_MUSIC < score]
