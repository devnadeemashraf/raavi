# Raavi

Turns a script into a finished narration in your own cloned voice, on your own computer. Built for
Urdu, Hindi, and the English words mixed into them.

*Raavi* (راوی) is Urdu for *narrator*. **[Hear it](https://devnadeemashraf.github.io/raavi/)** before you install it.

![An episode in Raavi: every line can be played, changed and recorded again](docs/screenshot.jpg)

- **Clones a voice from one sentence.** You read a line in the app, in up to eight moods, and hear
  an example of each mood first.
- **Checks its own work.** Every line is transcribed and compared with the script. Unclear lines
  are recorded again and the best take stays.
- **Finishes the audio.** Sound effects are found from their descriptions, placed, lowered under the
  speech, and mastered to -14 LUFS.
- **Uses no musical instruments.** The background is your own cloned voice, humming.
- **Stays local.** After the first download, voices and scripts never leave your computer.

## Start

You need Windows 10 or 11, about 15 GB of free space, and preferably an NVIDIA graphics card with
4 GB of memory. It runs without one, but slowly.

1. Download or clone this repository.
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

See [CONTRIBUTING.md](CONTRIBUTING.md).
