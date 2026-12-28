"""From sheet to finished episode: record, listen back, find the sounds, mix."""

import logging
import queue
import random
import threading
from dataclasses import dataclass

import numpy as np
import soundfile as sf

from backend import config, mixer, store
from backend.engine import Engine, read_audio, resample
from backend.phonetics import Match, compare
from backend.sheet import read_sheet
from backend.sounds import SoundLibrary
from backend.text import detect_language, prepare

log = logging.getLogger(__name__)

GOOD_PRONUNCIATION = 0.95
GOOD_SIMILARITY = 0.9
SIMILARITY_WEIGHT = 0.5
HUM = "اووووووووووووو"
HUM_TAKES = 8


class Cancelled(Exception):
    pass


@dataclass
class Take:
    audio: np.ndarray
    match: Match
    similarity: float
    heard: str

    @property
    def rank(self) -> float:
        return self.match.score + SIMILARITY_WEIGHT * self.similarity

    @property
    def is_good(self) -> bool:
        clear = self.match.score >= GOOD_PRONUNCIATION and not self.match.weak_words
        return clear and self.similarity >= GOOD_SIMILARITY


def create_episode(project: store.Project, source: str) -> store.Episode:
    sheet = read_sheet(source)
    if not sheet.chunks:
        raise ValueError("The script has no words to speak.")
    lines = [
        store.Line(
            **chunk.model_dump(exclude={"cues"}),
            effects=[store.Effect(**cue.model_dump()) for cue in chunk.cues],
        )
        for chunk in sheet.chunks
    ]
    language = detect_language(" ".join(line.text for line in lines))
    return store.Episode(project_id=project.id, title=sheet.title, language=language, lines=lines)


class Studio:
    """Holds all projects and runs one job at a time on a background thread."""

    def __init__(self, engine: Engine, library: SoundLibrary) -> None:
        self.engine = engine
        self.library = library
        self.voices = store.load_voices()
        self.projects = store.load_projects()
        self.episodes = store.load_episodes()
        self._jobs: queue.Queue[tuple[str, list[int]]] = queue.Queue()
        self._cancelled: set[str] = set()
        for episode in self.episodes.values():
            if episode.busy:
                episode.status, episode.error = "failed", "The app was closed during this job."
                store.save(episode)
        threading.Thread(target=self._work, daemon=True).start()

    def submit(self, episode: store.Episode, lines: list[int]) -> None:
        """Record these lines, then mix again. No lines means only a new mix."""
        self._cancelled.discard(episode.id)
        self.episodes[episode.id] = episode
        episode.status, episode.stage, episode.progress, episode.error = "queued", "", 0, ""
        for index in lines:
            episode.lines[index].status = "queued"
        store.save(episode)
        self._jobs.put((episode.id, lines))

    def cancel(self, episode_id: str) -> None:
        self._cancelled.add(episode_id)

    def _work(self) -> None:
        while True:
            episode_id, lines = self._jobs.get()
            episode = self.episodes.get(episode_id)
            if episode is None:
                continue
            episode.status = "running"
            try:
                self._fetch_sounds(episode)
                self._record(episode, lines)
                self._find_sounds(episode)
                self._mix(episode)
                episode.status = "done"
            except Cancelled:
                episode.status = "cancelled"
            except Exception as error:
                log.exception("Episode %s failed", episode_id)
                episode.status, episode.error = "failed", str(error)
            for line in episode.lines:
                if line.status in ("queued", "running"):
                    line.status = "done" if line.version else "cancelled"
            if episode_id in self.episodes:
                store.save(episode)

    def _step(self, episode: store.Episode, stage: store.Stage, done: int, total: int) -> None:
        if episode.id in self._cancelled:
            raise Cancelled
        episode.stage, episode.progress = stage, done / max(total, 1)

    def _record(self, episode: store.Episode, wanted: list[int]) -> None:
        """Speak every line first and listen afterwards: swapping models costs seconds."""
        if not wanted:
            return
        project = self.projects[episode.project_id]
        voice = self.voices.get(project.voice_id)
        if voice is None:
            raise ValueError("Choose a voice for this project first.")
        self._step(episode, "voice", 0, 1)
        styles = {voice.best_style(episode.lines[index].style) for index in wanted}
        prompts, prints = {}, {}
        for style in styles:
            clip, _ = sf.read(voice.audio(style), dtype="float32")
            prints[style] = self.engine.voiceprint(clip, config.SAMPLE_RATE)
            prompts[style] = self.engine.make_prompt(clip, voice.clips[style].transcript)

        quality = config.QUALITIES[project.quality]
        best: dict[int, Take] = {}
        waiting = wanted
        for number in range(1, quality.takes + 1):
            spoken: dict[int, tuple[str, np.ndarray]] = {}
            for index in waiting:
                self._step(episode, "voice", len(wanted) - len(waiting) + len(spoken), len(wanted))
                line = episode.lines[index]
                line.status, line.takes = "running", number
                text = prepare(line.text, episode.language, project.pronunciations)
                audio = self.engine.speak(
                    text,
                    prompts[voice.best_style(line.style)],
                    language=config.LANGUAGE_NAMES[episode.language],
                    steps=quality.steps,
                    speed=line.speed * project.speed,
                    seed=random.getrandbits(31),
                )
                spoken[index] = text, audio
            for index, (text, audio) in spoken.items():
                self._step(episode, "voice", len(wanted) - len(waiting), len(wanted))
                style = voice.best_style(episode.lines[index].style)
                take = self._judge(text, audio, episode.language, prints[style])
                if index not in best or take.rank > best[index].rank:
                    best[index] = take
                    self._keep(episode, index, take)
            waiting = [index for index in waiting if not best[index].is_good]
            store.save(episode)
            if not waiting:
                break

    def _judge(self, text: str, audio: np.ndarray, language: str, voiceprint: np.ndarray) -> Take:
        words = self.engine.listen(audio, config.SAMPLE_RATE, language)
        heard = "".join(word.word for word in words).strip()
        similarity = float(self.engine.voiceprint(audio, config.SAMPLE_RATE) @ voiceprint)
        return Take(audio, compare(text, heard), similarity, heard)

    def _keep(self, episode: store.Episode, index: int, take: Take) -> None:
        path = episode.line_audio(index)
        path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(path, take.audio, config.SAMPLE_RATE)
        line = episode.lines[index]
        line.pronunciation = take.match.score
        line.similarity = take.similarity
        line.weak_words = take.match.weak_words
        line.heard = take.heard
        line.version += 1
        line.status = "done"

    def _fetch_sounds(self, episode: store.Episode) -> None:
        """Download sounds while the voice is recorded. Any problem shows up in _find_sounds."""
        effects = [effect for line in episode.lines for effect in line.effects]
        wanted = [effect.description for effect in effects if not effect.options]
        threading.Thread(target=self.library.fetch, args=[wanted], daemon=True).start()

    def _find_sounds(self, episode: store.Episode) -> None:
        effects = [effect for line in episode.lines for effect in line.effects]
        missing = [effect for effect in effects if effect.enabled and not effect.options]
        used = {effect.options[effect.chosen] for effect in effects if effect.options}
        for done, effect in enumerate(missing):
            self._step(episode, "sounds", done, len(missing))
            sounds = self.library.find(effect.description)
            # Prefer a sound this episode has not used yet.
            sounds.sort(key=lambda sound: sound.id in used)
            effect.options = [sound.id for sound in sounds]
            effect.titles = [sound.title for sound in sounds]
            effect.chosen = 0
            effect.enabled = bool(sounds)
            used.update(effect.options[:1])

    def _mix(self, episode: store.Episode) -> None:
        self._step(episode, "mix", 0, 1)
        project = self.projects[episode.project_id]
        segments = []
        for index, line in enumerate(episode.lines):
            if not line.version:
                continue
            effects = [
                mixer.Placed(sound.path, effect.kind, effect.level)
                for effect in line.effects
                if effect.enabled and effect.options
                if (sound := self.library.get(effect.options[effect.chosen]))
            ]
            segments.append(
                mixer.Segment(
                    voice=read_audio(episode.line_audio(index), mixer.RATE),
                    style=line.style,
                    pause=line.pause,
                    dead_silence=line.dead_silence,
                    bed=line.bed,
                    effects=effects,
                )
            )
        result = mixer.mix(segments, self._bed(project))
        episode.seconds = mixer.save(result, episode.folder)
        episode.version += 1
        episode.progress = 1

    def _bed(self, project: store.Project) -> np.ndarray | None:
        if project.bed == "none":
            return None
        if project.bed == "file":
            if not project.bed_file.exists():
                raise ValueError("Choose an audio file for the background first.")
            return read_audio(project.bed_file, mixer.RATE)
        voice = self.voices.get(project.voice_id)
        if voice is None:
            raise ValueError("Choose a voice for this project first.")
        if not voice.hum.exists():
            clip, _ = sf.read(voice.audio("main"), dtype="float32")
            prompt = self.engine.make_prompt(clip, voice.clips["main"].transcript)
            takes = [
                self.engine.speak(HUM, prompt, language="Urdu", steps=32, speed=0.5, seed=seed)
                for seed in range(HUM_TAKES)
            ]
            loop = mixer.hum_loop(
                [resample(take, config.SAMPLE_RATE, mixer.RATE) for take in takes]
            )
            sf.write(voice.hum, loop.T, mixer.RATE)
        return sf.read(voice.hum, dtype="float32")[0].T
