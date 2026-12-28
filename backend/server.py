"""The local web server: a small JSON API plus the built interface."""

import logging
import os
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import soundfile as sf
import uvicorn
from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend import config, mixer, store, voices
from backend.engine import Engine, read_audio
from backend.moods import LINES, MOODS, ROMAN, Style
from backend.pipeline import Studio, create_episode
from backend.setup import Setup
from backend.sheet import Sheet, read_sheet
from backend.sounds import SoundLibrary

HOST, PORT = "127.0.0.1", 7870
Text = Annotated[str, Field(min_length=1)]

app = FastAPI(title="Raavi")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=[HOST, "localhost"])
engine = Engine()
library = SoundLibrary()
studio = Studio(engine, library)
setup = Setup(library)


@app.middleware("http")
async def refuse_other_sites(request: Request, call_next):
    """A web page open in the same browser must not be able to change anything here."""
    origin = request.headers.get("sec-fetch-site", "none")
    if request.method not in ("GET", "HEAD") and origin not in ("same-origin", "none"):
        return JSONResponse({"detail": "Requests from other sites are refused"}, 403)
    return await call_next(request)


class NewProject(BaseModel):
    name: Text


class ProjectChange(BaseModel):
    name: Text
    voice_id: str
    quality: store.QualityName
    speed: float = Field(ge=0.6, le=1.5)
    bed: store.BedChoice
    pronunciations: dict[str, str]


class Script(BaseModel):
    script: Text


class LineChange(BaseModel):
    text: Text


class EffectChange(BaseModel):
    chosen: int = Field(ge=0)
    enabled: bool


class VoiceChange(BaseModel):
    name: Text
    transcripts: dict[Style, Text]


def find[T](items: dict[str, T], key: str) -> T:
    if key not in items:
        raise HTTPException(404, "Not found")
    return items[key]


def find_idle(episode_id: str) -> store.Episode:
    episode = find(studio.episodes, episode_id)
    if episode.busy:
        raise HTTPException(409, "This episode is still in progress")
    return episode


def find_line(episode: store.Episode, index: int) -> store.Line:
    if not 0 <= index < len(episode.lines):
        raise HTTPException(404, "Line not found")
    return episode.lines[index]


def newest_first[T: (store.Voice, store.Project, store.Episode)](items: dict[str, T]) -> list[T]:
    return sorted(items.values(), key=lambda item: item.created, reverse=True)


def audio_file(path: Path, name: str | None = None) -> FileResponse:
    if not path.exists():
        raise HTTPException(404, "Not recorded yet")
    return FileResponse(path, filename=name)


@contextmanager
def uploaded(files: list[UploadFile]) -> Iterator[list[Path]]:
    with tempfile.TemporaryDirectory() as folder:
        paths = []
        for index, upload in enumerate(files):
            path = Path(folder) / str(index)
            with path.open("wb") as target:
                shutil.copyfileobj(upload.file, target)
            paths.append(path)
        try:
            yield paths
        except ValueError as error:  # Also raised for files that are not audio.
            raise HTTPException(422, str(error)) from error


def require_ready() -> None:
    if not setup.ready:
        raise HTTPException(503, "The first-time setup is not finished")


@app.get("/api/status")
def status() -> dict:
    return {
        "ready": setup.ready,
        "step": setup.step,
        "progress": setup.progress(),
        "error": setup.error,
        "device": engine.device,
    }


@app.post("/api/setup", status_code=202)
def retry_setup() -> None:
    setup.start()


@app.get("/api/moods")
def list_moods() -> dict:
    moods = [mood.model_dump(include={"style", "label", "direction"}) for mood in MOODS]
    return {"moods": moods, "lines": LINES, "roman": ROMAN}


@app.get("/api/moods/{style}/example")
def mood_example(style: Style) -> FileResponse:
    return audio_file(config.MOOD_EXAMPLES / f"{style}.mp3")


@app.get("/api/voices")
def list_voices() -> list[store.Voice]:
    return newest_first(studio.voices)


@app.post("/api/voices", status_code=201)
def add_voice(
    name: Annotated[str, Form(min_length=1)],
    language: Annotated[store.Language, Form()],
    files: list[UploadFile],
    reading: Annotated[bool, Form()] = False,
) -> store.Voice:
    """With reading, the file is a recording of the app's own line."""
    require_ready()
    voice = store.Voice(name=name, language=language)
    _add_sample(voice, "main", files, reading)
    studio.voices[voice.id] = voice
    return voice


@app.post("/api/voices/{voice_id}/clips/{style}")
def add_voice_clip(
    voice_id: str,
    style: Style,
    files: list[UploadFile],
    reading: Annotated[bool, Form()] = False,
) -> store.Voice:
    require_ready()
    voice = find(studio.voices, voice_id)
    _add_sample(voice, style, files, reading)
    return voice


def _add_sample(voice: store.Voice, style: Style, files: list[UploadFile], reading: bool) -> None:
    with uploaded(files) as paths:
        if reading:
            voices.add_reading(engine, voice, style, paths[0])
        else:
            voices.add_clip(engine, voice, style, paths)


@app.patch("/api/voices/{voice_id}")
def change_voice(voice_id: str, change: VoiceChange) -> store.Voice:
    voice = find(studio.voices, voice_id)
    voice.name = change.name
    for style, transcript in change.transcripts.items():
        if style in voice.clips:
            voice.clips[style].transcript = transcript
    store.save(voice)
    return voice


@app.delete("/api/voices/{voice_id}", status_code=204)
def delete_voice(voice_id: str) -> None:
    store.delete(find(studio.voices, voice_id))
    del studio.voices[voice_id]


@app.get("/api/voices/{voice_id}/clips/{style}")
def voice_audio(voice_id: str, style: Style) -> FileResponse:
    return audio_file(find(studio.voices, voice_id).audio(style))


@app.get("/api/projects")
def list_projects() -> list[store.Project]:
    return newest_first(studio.projects)


@app.post("/api/projects", status_code=201)
def add_project(new: NewProject) -> store.Project:
    recent = newest_first(studio.voices)
    project = store.Project(name=new.name, voice_id=recent[0].id if recent else "")
    store.save(project)
    studio.projects[project.id] = project
    return project


@app.patch("/api/projects/{project_id}")
def change_project(project_id: str, change: ProjectChange) -> store.Project:
    project = find(studio.projects, project_id)
    for name, value in change:
        setattr(project, name, value)
    store.save(project)
    return project


@app.delete("/api/projects/{project_id}", status_code=204)
def delete_project(project_id: str) -> None:
    project = find(studio.projects, project_id)
    episodes = [item for item in studio.episodes.values() if item.project_id == project_id]
    for episode in episodes:
        find_idle(episode.id)
    store.delete(project)
    del studio.projects[project_id]
    for episode in episodes:
        del studio.episodes[episode.id]


@app.put("/api/projects/{project_id}/bed")
def upload_bed(project_id: str, file: UploadFile) -> store.Project:
    project = find(studio.projects, project_id)
    with uploaded([file]) as paths:
        sf.write(project.bed_file, read_audio(paths[0], mixer.RATE), mixer.RATE)
    project.bed = "file"
    store.save(project)
    return project


@app.post("/api/sheet")
def preview_sheet(new: Script) -> Sheet:
    return read_sheet(new.script)


@app.get("/api/projects/{project_id}/episodes")
def list_episodes(project_id: str) -> list[store.Episode]:
    find(studio.projects, project_id)
    return [item for item in newest_first(studio.episodes) if item.project_id == project_id]


@app.post("/api/projects/{project_id}/episodes", status_code=201)
def add_episode(project_id: str, new: Script) -> store.Episode:
    require_ready()
    project = find(studio.projects, project_id)
    if project.voice_id not in studio.voices:
        raise HTTPException(422, "Choose a voice for this project first")
    try:
        episode = create_episode(project, new.script)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    studio.submit(episode, list(range(len(episode.lines))))
    return episode


@app.post("/api/episodes/{episode_id}/cancel", status_code=202)
def cancel_episode(episode_id: str) -> None:
    find(studio.episodes, episode_id)
    studio.cancel(episode_id)


@app.post("/api/episodes/{episode_id}/mix")
def mix_again(episode_id: str) -> store.Episode:
    """Finish what is missing, then mix with the current project settings."""
    episode = find_idle(episode_id)
    missing = [index for index, line in enumerate(episode.lines) if not line.version]
    studio.submit(episode, missing)
    return episode


@app.post("/api/episodes/{episode_id}/lines/{index}")
def record_line(episode_id: str, index: int, change: LineChange) -> store.Episode:
    episode = find_idle(episode_id)
    find_line(episode, index).text = change.text
    studio.submit(episode, [index])
    return episode


@app.patch("/api/episodes/{episode_id}/lines/{index}/effects/{number}")
def change_effect(episode_id: str, index: int, number: int, change: EffectChange) -> store.Episode:
    """Only stores the choice, so several can be changed before one new mix."""
    episode = find_idle(episode_id)
    effects = find_line(episode, index).effects
    if not 0 <= number < len(effects) or change.chosen >= len(effects[number].options):
        raise HTTPException(404, "Sound not found")
    effects[number].chosen = change.chosen
    effects[number].enabled = change.enabled
    store.save(episode)
    return episode


@app.post("/api/episodes/{episode_id}/open", status_code=202)
def open_folder(episode_id: str) -> None:
    os.startfile(find(studio.episodes, episode_id).folder)


@app.delete("/api/episodes/{episode_id}", status_code=204)
def delete_episode(episode_id: str) -> None:
    store.delete(find_idle(episode_id))
    del studio.episodes[episode_id]


@app.get("/api/episodes/{episode_id}/audio")
def episode_audio(episode_id: str) -> FileResponse:
    return audio_file(find(studio.episodes, episode_id).final)


@app.get("/api/episodes/{episode_id}/lines/{index}/audio")
def line_audio(episode_id: str, index: int) -> FileResponse:
    return audio_file(find(studio.episodes, episode_id).line_audio(index))


@app.get("/api/sounds/{sound_id}")
def sound_audio(sound_id: str) -> FileResponse:
    sound = library.get(sound_id)
    if sound is None:
        raise HTTPException(404, "Sound not found")
    return audio_file(sound.path)


if config.FRONTEND.exists():
    app.mount("/", StaticFiles(directory=config.FRONTEND, html=True))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    setup.start()
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")
