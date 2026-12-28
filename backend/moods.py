"""The moods a voice can be recorded in, and the one line that is read in all of them.

Every mood uses the same neutral line. Only the tone differs between the samples, and the app
knows the exact text, which gives a closer copy than a transcript made by speech recognition.
"""

import re
from typing import Literal

from pydantic import BaseModel

Style = Literal["main", "soft", "lively", "reverent", "calm", "tense", "mocking", "intense"]


class Mood(BaseModel):
    style: Style
    label: str
    direction: str
    """What the reader should do."""
    gain: float = 0
    """Loudness in dB compared with a normal line."""
    fallback: Style | None = None
    """Used while this mood has not been recorded."""
    words: str = ""
    """How episode sheets describe this mood, as a pattern."""


MOODS = [
    Mood(
        style="main",
        label="Warm storyteller",
        direction="Tell it to a friend over chai. Relaxed, friendly, normal volume and pace.",
        words=r"warm, inviting|storyteller|raised eyebrow",
    ),
    Mood(
        style="soft",
        label="Soft and close",
        direction="Come near the microphone and speak quietly, as if someone sleeps next door. "
        "Do not whisper.",
        gain=-1.5,
        words=r"hushed|quiet|\bsoft|gentle|low-energy|intimacy|understated|tender|whisper",
    ),
    Mood(
        style="lively",
        label="Lively and smiling",
        direction="Smile while you read. Bright voice, a little faster, like good news.",
        gain=1,
        fallback="main",
        words=r"lively|vivid|erupt|excit|cheer|joy|energetic|playful|bright",
    ),
    Mood(
        style="reverent",
        label="Respectful",
        direction="Speak as if naming someone you deeply respect. Slow, clear and dignified.",
        fallback="soft",
        words=r"reveren|respectful|dignif|sacred|heartfelt|prayer",
    ),
    Mood(
        style="calm",
        label="Calm and matter-of-fact",
        direction="Keep a straight face. Even, unhurried and flat, as if nothing is unusual.",
        fallback="main",
        words=r"\bcalm|deadpan|serene|matter-of-fact|unbothered|casual|composed",
    ),
    Mood(
        style="tense",
        label="Suspense",
        direction="Something is about to happen. Lower your voice, slow down, and hold each pause.",
        fallback="soft",
        words=r"tension|tense|suspense|anticipat|ominous|dramatic|fear|myster",
    ),
    Mood(
        style="mocking",
        label="Teasing",
        direction="Make fun of someone who thinks they are clever. Smirk and stretch some words.",
        gain=0.5,
        fallback="lively",
        words=r"smug|mock|teas|sarcas|arrogan|taunt|sneer",
    ),
    Mood(
        style="intense",
        label="Loud and outraged",
        direction="You cannot believe it. Strong, loud and fast. Step back from the microphone.",
        gain=1.5,
        fallback="lively",
        words=r"disbelief|outburst|exasperat|outrag|angry|anger|shout|furious|\bloud",
    ),
]
BY_STYLE = {mood.style: mood for mood in MOODS}

LINES = {
    "ur": "کل شام جب ہم گھر پہنچے تو دروازہ کھلا تھا، اندر سے کسی کے بولنے کی آواز آ رہی تھی، "
    "اور میز پر ایک خط رکھا ہوا تھا۔",
    "hi": "कल शाम जब हम घर पहुँचे तो दरवाज़ा खुला था, अंदर से किसी के बोलने की आवाज़ आ रही थी, "
    "और मेज़ पर एक ख़त रखा हुआ था।",
    "en": "Yesterday evening, when we reached home, the door was open, we could hear somebody "
    "talking inside, and there was a letter lying on the table.",
}
ROMAN = (
    "Kal shaam jab hum ghar pohanche to darwaza khula tha, andar se kisi ke bolne ki awaaz "
    "aa rahi thi, aur mez par ek khat rakha hua tha."
)


def find_mood(*directions: str) -> Style:
    """The mood named first in the first direction that names one."""
    for direction in directions:
        found = [
            (match.start(), mood.style)
            for mood in MOODS
            if (match := re.search(mood.words, direction, re.IGNORECASE))
        ]
        if found:
            return min(found)[1]
    return "main"


def closest_recorded(wanted: Style, recorded: set[Style]) -> Style:
    style: Style | None = wanted
    while style and style not in recorded:
        style = BY_STYLE[style].fallback
    return style or "main"
