"""Everything the user makes, kept as plain files under data/.

data/voices/<id>/                         reference clips, one per speaking style
data/projects/<id>/                       settings and pronunciations of one project
data/projects/<id>/episodes/<id>/         lines, stems and the finished audio
"""

import shutil
import time
import uuid
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from backend import config
from backend.moods import Style, closest_recorded
from backend.sheet import Bed, CueKind

Language = Literal["ur", "hi", "en"]
QualityName = Literal["fast", "balanced", "best"]
BedChoice = Literal["hum", "file", "none"]
Status = Literal["queued", "running", "done", "failed", "cancelled"]
Stage = Literal["", "voice", "sounds", "mix"]


def new_id() -> str:
    return uuid.uuid4().hex[:12]


class Clip(BaseModel):
    transcript: str
    seconds: float


class Voice(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    language: Language
    clips: dict[Style, Clip] = {}
    created: float = Field(default_factory=time.time)

    @property
    def folder(self) -> Path:
        return config.VOICES / self.id

    @property
    def hum(self) -> Path:
        return self.folder / "hum.wav"

    def audio(self, style: Style) -> Path:
        return self.folder / f"{style}.wav"

    def best_style(self, wanted: Style) -> Style:
        return closest_recorded(wanted, set(self.clips))


class Project(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    voice_id: str = ""
    quality: QualityName = "balanced"
    speed: float = Field(default=1.0, ge=0.6, le=1.5)
    bed: BedChoice = "hum"
    pronunciations: dict[str, str] = {}
    created: float = Field(default_factory=time.time)

    @property
    def folder(self) -> Path:
        return config.PROJECTS / self.id

    @property
    def bed_file(self) -> Path:
        return self.folder / "bed.wav"


class Effect(BaseModel):
    kind: CueKind
    description: str
    level: float
    options: list[str] = []
    """Ids of matching sounds, best first."""
    titles: list[str] = []
    chosen: int = 0
    enabled: bool = True


class Line(BaseModel):
    text: str
    style: Style = "main"
    speed: float = 1.0
    pause: float
    dead_silence: bool = False
    bed: Bed = Bed()
    effects: list[Effect] = []
    status: Status = "queued"
    pronunciation: float | None = None
    similarity: float | None = None
    weak_words: list[str] = []
    heard: str = ""
    takes: int = 0
    version: int = 0
    """Grows with every new recording, so browsers do not play an old one."""


class Episode(BaseModel):
    id: str = Field(default_factory=new_id)
    project_id: str
    title: str
    language: Language
    lines: list[Line]
    status: Status = "queued"
    stage: Stage = ""
    progress: float = 0
    error: str = ""
    seconds: float = 0
    version: int = 0
    created: float = Field(default_factory=time.time)

    @property
    def folder(self) -> Path:
        return config.PROJECTS / self.project_id / "episodes" / self.id

    @property
    def final(self) -> Path:
        return self.folder / "final.wav"

    @property
    def busy(self) -> bool:
        return self.status in ("queued", "running")

    def line_audio(self, index: int) -> Path:
        return self.folder / "lines" / f"{index + 1:02}.wav"


type Item = Voice | Project | Episode


def save(item: Item) -> None:
    """Write through a second file, so a crash never leaves half a file."""
    item.folder.mkdir(parents=True, exist_ok=True)
    draft = item.folder / "info.tmp"
    draft.write_text(item.model_dump_json(indent=2), encoding="utf-8")
    draft.replace(item.folder / "info.json")


def _load[T: (Voice, Project, Episode)](kind: type[T], folder: Path, pattern: str) -> dict[str, T]:
    paths = folder.glob(f"{pattern}/info.json")
    items = [kind.model_validate_json(path.read_text(encoding="utf-8")) for path in paths]
    return {item.id: item for item in items}


def load_voices() -> dict[str, Voice]:
    return _load(Voice, config.VOICES, "*")


def load_projects() -> dict[str, Project]:
    return _load(Project, config.PROJECTS, "*")


def load_episodes() -> dict[str, Episode]:
    return _load(Episode, config.PROJECTS, "*/episodes/*")


def delete(item: Item) -> None:
    shutil.rmtree(item.folder)
