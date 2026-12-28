"""Raavi. Hugging Face libraries read these settings when they are first imported."""

import os
from pathlib import Path

os.environ["HF_HOME"] = str(Path(__file__).resolve().parent.parent / "models")
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
# Otherwise transformers downloads and runs unpinned GPU code from the internet.
os.environ["USE_HUB_KERNELS"] = "NO"
