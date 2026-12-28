"""Script preparation: clean-up, numbers, pronunciation dictionary and sentence splitting."""

import re
import unicodedata

from indic_numtowords import num2words

# Python's \w leaves out Devanagari vowel signs, so words are matched with an explicit class.
WORD_CHARS = r"0-9A-Za-z\u00C0-\u024F\u0610-\u061A\u0620-\u0669\u066E-\u06D3\u06D5-\u06FF\u0900-\u0963\u0966-\u097F"
WORD = re.compile(rf"[{WORD_CHARS}]+(?:['’][A-Za-z]+)?")
TAG = re.compile(r"(\[[^\]]*\])")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
SENTENCE_END = re.compile(r"(?<=[۔؟।!?…])\s+|(?<=[^\d\s]\.)\s+|\n+")
SOFT_BREAK = re.compile(r"(?<=[،,;؛:—–])\s+")

ARABIC_TO_URDU = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ه": "ہ", "ـ": None})
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹०१२३४५६७८९", "0123456789" * 3)
INVISIBLE = re.compile("[\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
POINT = {"ur": "اعشاریہ", "hi": "दशमलव", "en": "point"}
PERCENT = {"ur": "فیصد", "hi": "प्रतिशत", "en": "percent"}
MAX_NUMBER = 10**9


def count_scripts(text: str) -> dict[str, int]:
    return {
        "ur": len(re.findall(r"[\u0600-\u06FF]", text)),
        "hi": len(re.findall(r"[\u0900-\u097F]", text)),
        "en": len(re.findall(r"[A-Za-z]", text)),
    }


def detect_language(text: str) -> str:
    """Urdu or Hindi script wins as soon as it is present; English words are the blend."""
    counts = count_scripts(text)
    if counts["ur"] or counts["hi"]:
        return "ur" if counts["ur"] >= counts["hi"] else "hi"
    return "en"


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = INVISIBLE.sub("", text).translate(ARABIC_TO_URDU).translate(DIGITS)
    return re.sub(r"[^\S\n]+", " ", text).strip()


def _spell_number(raw: str, language: str) -> str:
    whole, _, fraction = raw.replace(",", "").partition(".")
    # Phone numbers, codes and very large values are read digit by digit.
    if len(whole) > 1 and whole.startswith("0") or int(whole) >= MAX_NUMBER:
        spoken = " ".join(num2words(int(digit), lang=language) for digit in whole)
    else:
        spoken = num2words(int(whole), lang=language)
    if fraction:
        digits = " ".join(num2words(int(digit), lang=language) for digit in fraction)
        spoken = f"{spoken} {POINT[language]} {digits}"
    # The library writes a nasal ں inside words, where Urdu spells a full ن.
    return re.sub(r"ں(?=\w)", "ن", spoken)


def spell_numbers(text: str, language: str) -> str:
    def replace(match: re.Match[str]) -> str:
        raw = match.group().rstrip(",")
        return _spell_number(raw, language) + match.group()[len(raw) :]

    text = re.sub(r"(?<=\d)\s*%", f" {PERCENT[language]}", text)
    return NUMBER.sub(replace, text)


def apply_dictionary(text: str, entries: dict[str, str]) -> str:
    """Replace whole words or phrases by the spelling that is spoken correctly."""
    if not entries:
        return text
    lookup = {clean(word).casefold(): spoken for word, spoken in entries.items()}
    words = "|".join(re.escape(word) for word in sorted(lookup, key=len, reverse=True))
    pattern = re.compile(rf"(?<![{WORD_CHARS}])(?:{words})(?![{WORD_CHARS}])", re.IGNORECASE)
    return pattern.sub(lambda match: lookup[match.group().casefold()], text)


def prepare(text: str, language: str, entries: dict[str, str]) -> str:
    """Turn a written sentence into the text the model reads. [tags] stay untouched."""
    parts = TAG.split(apply_dictionary(clean(text), entries))
    return "".join(part if TAG.fullmatch(part) else spell_numbers(part, language) for part in parts)


def split_sentences(text: str, max_chars: int = 180) -> list[str]:
    """Split a script into pieces short enough to be checked and re-recorded one by one."""
    pieces: list[str] = []
    for sentence in SENTENCE_END.split(clean(text)):
        current = ""
        for clause in SOFT_BREAK.split(sentence):
            if current and len(current) + len(clause) > max_chars:
                pieces.append(current)
                current = clause
            else:
                current = f"{current} {clause}".strip()
        pieces.append(current)
    return [piece for piece in pieces if WORD.search(piece)]
