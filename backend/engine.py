"""The models: OmniVoice speaks, Whisper listens, WavLM compares voices."""

import gc
import logging
import threading
from pathlib import Path

import numpy as np
import torch
from av.error import InvalidDataError
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
from huggingface_hub import snapshot_download
from omnivoice import OmniVoice, VoiceClonePrompt
from transformers import AutoFeatureExtractor, WavLMForXVector

from backend import config

log = logging.getLogger(__name__)


def model_path(repo: str, local_only: bool = True) -> Path:
    return Path(
        snapshot_download(
            repo,
            revision=config.REVISIONS[repo],
            ignore_patterns=config.IGNORED_FILES,
            local_files_only=local_only,
        )
    )


def resample(audio: np.ndarray, source: int, target: int) -> np.ndarray:
    import torchaudio

    return torchaudio.functional.resample(torch.from_numpy(audio), source, target).numpy()


class Engine:
    """Holds the models. A 4 GB card fits one at a time, so the other waits in normal memory."""

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._tts: OmniVoice | None = None
        self._asr: WhisperModel | None = None
        self._speaker: tuple[AutoFeatureExtractor, WavLMForXVector] | None = None

    def _load_tts(self) -> OmniVoice:
        self._rest_asr()
        if self._tts is None:
            dtype = torch.float16 if self.device == "cuda" else torch.float32
            path = str(model_path(config.TTS_REPO))
            self._tts = OmniVoice.from_pretrained(path, device_map=self.device, dtype=dtype)
        return self._tts.to(self.device)

    def _load_asr(self) -> WhisperModel:
        if self._asr is None:
            path = str(model_path(config.ASR_REPO))
            compute = "int8_float16" if self.device == "cuda" else "int8"
            self._rest_tts()
            self._asr = WhisperModel(path, device=self.device, compute_type=compute)
        elif self.device == "cuda" and not self._asr.model.model_is_loaded:
            self._rest_tts()
            self._asr.model.load_model()
        return self._asr

    def _rest_tts(self) -> None:
        if self._tts is not None and self.device == "cuda":
            self._tts.to("cpu")
            gc.collect()
            torch.cuda.empty_cache()

    def _rest_asr(self) -> None:
        if self._asr is not None and self.device == "cuda" and self._asr.model.model_is_loaded:
            self._asr.model.unload_model(to_cpu=True)

    def make_prompt(self, audio: np.ndarray, transcript: str) -> VoiceClonePrompt:
        with self.lock:
            tts = self._load_tts()
            sample = torch.from_numpy(audio), config.SAMPLE_RATE
            # Encoding needs 2 GB more than speaking, which a 4 GB card does not have.
            tts.audio_tokenizer.to("cpu")
            try:
                return tts.create_voice_clone_prompt(sample, transcript)
            finally:
                tts.audio_tokenizer.to(self.device)

    def speak(
        self,
        text: str,
        prompt: VoiceClonePrompt,
        *,
        language: str,
        steps: int,
        speed: float,
        seed: int,
    ) -> np.ndarray:
        with self.lock:
            tts = self._load_tts()
            torch.manual_seed(seed)
            with torch.inference_mode():
                audio = tts.generate(
                    text=text,
                    language=language,
                    voice_clone_prompt=prompt,
                    num_step=steps,
                    speed=speed,
                )[0]
            return np.asarray(audio, dtype=np.float32)

    def listen(self, audio: np.ndarray, rate: int, language: str) -> list:
        """Transcribe and return words with .word, .start, .end and .probability."""
        with self.lock:
            segments, _ = self._load_asr().transcribe(
                resample(audio, rate, config.ASR_RATE),
                language=language,
                beam_size=5,
                word_timestamps=True,
                condition_on_previous_text=False,
            )
            return [word for segment in segments for word in segment.words or []]

    def voiceprint(self, audio: np.ndarray, rate: int) -> np.ndarray:
        """A unit vector per voice. Runs on the CPU to leave the GPU to the other models."""
        with self.lock:
            if self._speaker is None:
                path = model_path(config.SPEAKER_REPO)
                self._speaker = (
                    AutoFeatureExtractor.from_pretrained(path),
                    WavLMForXVector.from_pretrained(path).eval(),
                )
            extractor, model = self._speaker
            samples = resample(audio, rate, config.ASR_RATE)
            inputs = extractor(samples, sampling_rate=config.ASR_RATE, return_tensors="pt")
            with torch.inference_mode():
                vector = model(**inputs).embeddings[0].numpy()
            return vector / np.linalg.norm(vector)


def read_audio(path: Path, rate: int = config.SAMPLE_RATE) -> np.ndarray:
    """Read any common audio or video file as mono."""
    try:
        return decode_audio(str(path), sampling_rate=rate)
    except (InvalidDataError, IndexError) as error:  # IndexError: a video without sound.
        raise ValueError("This file has no audio that can be read.") from error
