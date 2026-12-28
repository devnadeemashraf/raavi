<div align="center">

<a href="https://devnadeemashraf.github.io/raavi/"><img src="docs/social.png" alt="An Urdu sentence, half scattered into letters and half joined, above the words: Machines spell it out. You tell the story." width="720"></a>

# Raavi

**Turns a script into a finished narration in your own cloned voice, on your own computer.**<br>
Built for Urdu, Hindi, and the English words mixed into them.

[![Check](https://github.com/devnadeemashraf/raavi/actions/workflows/check.yml/badge.svg)](https://github.com/devnadeemashraf/raavi/actions/workflows/check.yml)
[![Code: MIT](https://img.shields.io/badge/code-MIT-1d1b38)](LICENSE)
[![Voice model: non-commercial](https://img.shields.io/badge/voice_model-non--commercial-c22f2f)](#licences)
![Windows 10 and 11](https://img.shields.io/badge/Windows-10_%7C_11-1d1b38)

[**Hear it**](https://devnadeemashraf.github.io/raavi/) · [Get started](#get-started) · [Write a script](#writing-a-script) · [How it works](#how-it-works) · [Contribute](CONTRIBUTING.md)

</div>

*Raavi* (راوی) is Urdu for *narrator*. Give it a script and it records every line in your voice, checks
each recording, adds sound effects and a vocal background, and hands you the mixed episode.

![An episode in Raavi: every line can be played, changed and recorded again](docs/screenshot.jpg)

## Features

- **Clones a voice from one sentence.** You read a line in the app, in up to eight moods, and hear
  an example of each mood first.
- **Handles mixed languages.** Urdu, Hindi and English can share one sentence.
- **Checks its own work.** Every line is transcribed and compared with the script by sound. Unclear
  lines are recorded again and the best take stays.
- **Finishes the audio.** Sound effects are found from their descriptions, placed, lowered under the
  speech, and mastered to -14 LUFS.
- **Uses no musical instruments.** The background is your own cloned voice, humming.
- **Stays local.** Your recordings and scripts are never uploaded.

## Get started

| | |
|---|---|
| **System** | Windows 10 or 11 |
| **Disk** | About 15 GB of free space |
| **Graphics** | NVIDIA with 4 GB of memory recommended. It runs without one, but slowly |

1. [Download the ZIP](https://github.com/devnadeemashraf/raavi/archive/refs/heads/main.zip) and unpack it, or clone the repository:

   ```powershell
   git clone https://github.com/devnadeemashraf/raavi.git
   ```

2. Double-click `start.bat`.

The first start installs [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org) if they
are missing, and downloads about 6 GB of models. The app then opens at `http://127.0.0.1:7870`.

To try it: add a voice, paste [`examples/episode.txt`](examples/episode.txt), and press
**Produce episode**.

## Writing a script

Plain text works. For full control, write an episode sheet of `CHUNK` and `BEAT` blocks:

```text
--- CHUNK_01 ---
SPOKEN_TEXT: Yesterday evening, the door was open.
VOCAL_PERSONA_AND_EMOTION: Suspense, slowly building.
TTS_SPEED_AND_SETTINGS: Speed 0.95x.
SILENCE_AFTER_CHUNK: 0.4s

--- BEAT 01 (0:00-0:04) ---
CHUNK_REF: CHUNK_01
BASE_BED_AUDIO: Vocal-only hum at -25 dB.
TRANSITION_SFX: Soft air swoosh (-17 dB).
ACTION_FOLEY: Door creaking (-15 dB).
```

Unknown fields are ignored. If a word is said wrongly, open **Pronunciations** and write how it
sounds.

## Recording somebody who lives elsewhere

Send them [`examples/moods/guide_urdu.mp3`](examples/moods/guide_urdu.mp3). It has the line in all
eight moods, with spoken Urdu titles. They record themselves copying each tone, and you upload the
files in the voice's menu under **Record moods and edit**.

## How it works

| File in `backend/` | What it does |
|---|---|
| `sheet.py`, `moods.py` | Read the script: text, speed, mood, silences and sound cues |
| `pipeline.py`, `engine.py` | Record each line with OmniVoice, check it with Whisper, keep the best take |
| `text.py`, `phonetics.py` | Prepare numbers and mixed scripts, and compare how words sound |
| `sounds.py` | Find effects by meaning in FSD50K, and refuse anything that resembles music |
| `mixer.py` | Place, balance and master everything |
| `server.py`, `store.py` | Local web API, and plain files under `data/` |

The interface in `frontend/` uses React and Mantine. Results are in
`data/projects/<id>/episodes/<id>/`: `final.wav`, `final.mp3`, `lines/` and `stems/`.

## Use it responsibly

Clone only your own voice, or the voice of somebody who agreed to it. Do not use it to impersonate
or deceive. OmniVoice's authors prohibit that too.

## Licences

The code is under the [MIT License](LICENSE). What it downloads has its own terms:

| Part | Licence |
|---|---|
| [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice) voice model | **CC BY-NC: no commercial use** |
| [Whisper large-v3-turbo](https://huggingface.co/deepdml/faster-whisper-large-v3-turbo-ct2) | MIT |
| [WavLM](https://huggingface.co/microsoft/wavlm-base-plus-sv) | See the model page |
| [CLAP](https://huggingface.co/laion/clap-htsat-unfused) | Apache 2.0 |
| [FSD50K](https://huggingface.co/datasets/Fhrozen/FSD50k) sound effects | Only its CC0 clips are used |
| [Pedalboard](https://github.com/spotify/pedalboard) audio library | GPL-3.0, which applies if you redistribute the app bundled with it |

The recordings in `examples/moods/` and `docs/audio/` are synthetic. OmniVoice made them from clips of
[Rasa](https://huggingface.co/datasets/ai4bharat/Rasa) by AI4Bharat and
[FLEURS](https://huggingface.co/datasets/google/fleurs) by Google, both under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). They are for non-commercial use and are
not covered by the MIT License. The website's fonts, Mukta and Noto Nastaliq Urdu, are under the
[SIL Open Font License](https://openfontlicense.org).

## Contributing

Bug reports and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) has the setup and the
checks, and [SECURITY.md](SECURITY.md) explains how to report a vulnerability.

If Raavi tells your story well, a star helps others find it.
