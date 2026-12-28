"""First start: download the models, build the sound index, and report progress."""

import logging
import threading

from backend import config
from backend.engine import model_path
from backend.sounds import SoundLibrary

log = logging.getLogger(__name__)


def _size_on_disk(repo: str) -> int:
    folder = config.MODELS / "hub" / f"models--{repo.replace('/', '--')}"
    size = 0
    for file in folder.rglob("*"):
        try:
            if file.is_file() and not file.is_symlink():
                size += file.stat().st_size
        except FileNotFoundError:
            pass  # A download was renamed while we looked.
    return size


class Setup:
    def __init__(self, library: SoundLibrary) -> None:
        self.ready = False
        self.step = ""
        self.error = ""
        self._library = library
        self._running = threading.Lock()

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        if not self._running.acquire(blocking=False):
            return
        self.error = ""
        try:
            self.step = "Downloading the voice models"
            for repo in config.DOWNLOADS:
                # The cache cannot tell a finished download from an interrupted one.
                marker = config.MODELS / f"{config.REVISIONS[repo]}.complete"
                if not marker.exists():
                    log.info("Downloading %s", repo)
                    model_path(repo, local_only=False)
                    marker.touch()
            self.step = "Preparing the sound library"
            self._library.prepare()
            self.ready = True
            log.info("Ready")
        except Exception as error:
            log.exception("Setup failed")
            self.error = str(error)
        finally:
            self._running.release()

    def progress(self) -> float:
        if self.ready:
            return 1.0
        done = sum(min(_size_on_disk(repo), size) for repo, size in config.DOWNLOADS.items())
        return min(0.99, done / sum(config.DOWNLOADS.values()))
