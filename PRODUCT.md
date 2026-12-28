# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack
Application: Python (FastAPI) and React with Mantine. Landing page: plain static HTML, CSS and JavaScript on GitHub Pages ("static site on github pages"; the rest was delegated).

## Users
First: people who narrate stories, reels or lessons in Urdu, Hindi, or a mix of either with English. They work alone, at home, on a Windows computer. Second: developers looking for open-source speech tools.

## Product Purpose
Turns a script into a finished narration in the user's own cloned voice, with sound effects and a vocal background, on their own computer. Success on the landing page is a visitor who sets it up. A GitHub star is the second action.

## Positioning
Raavi listens to every line it records, compares it with the script by sound across Urdu, Hindi and Latin letters, and records unclear lines again. It then places the sound effects and mixes the episode. The background is the narrator's own cloned voice, humming. No musical instruments are used.

## Operating Context
Script in, episode out. A script is plain text, or a sheet with a mood, speed, silences and sound cues for each line. One sentence is read in up to eight moods to give the voice its range.

## Capabilities and Constraints
- Windows 10 or 11, about 15 GB of free space. An NVIDIA card with 4 GB is recommended; without one it is slow.
- The first start downloads about 6 GB. After that, voices and scripts stay on the computer.
- The code is MIT. The OmniVoice voice model is CC BY-NC: no commercial use. This must be stated near any setup call.
- Raavi did not train its models. It is not affiliated with ElevenLabs or any other voice service.

## Brand Commitments
Name: Raavi (راوی), Urdu for "narrator". Halal audio: no musical instruments in anything Raavi plays, the site included.

## Evidence on Hand
- `examples/episode.txt`: the example story, and its produced 41-second episode with automatic clarity scores.
- `examples/moods/*.mp3`: one line in eight moods, AI-generated from Rasa and FLEURS (CC BY 4.0).
- `docs/screenshot.jpg`: the real app.
- There are no users, testimonials, press or listener studies. Never invent them.

## Product Principles
1. Let people hear it before asking them to install it.
2. Mixed Urdu, Hindi and English is the normal case, not an edge case.
3. Say what it needs and what it may not be used for before the download.
4. Clone only a voice whose owner agreed.

## Accessibility & Inclusion
Urdu runs right to left in Nastaliq, which needs generous line height. Audio never starts by itself, and every clip has its text on the page.
