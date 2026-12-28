"""Compare a script with a transcript by sound, whichever script each word is written in.

Speech recognition may write "balance" as "balance", "بیلنس" or "बैलेंस". All three are reduced
to one rough sound string, so only real pronunciation differences count.
"""

import re
import unicodedata
from dataclasses import dataclass

from backend.text import TAG, WORD

URDU = {
    **dict.fromkeys("اآأٱ", "a"),
    **dict.fromkeys("یےئۓ", "i"),
    **dict.fromkeys("وؤ", "u"),
    **dict.fromkeys("ہحۂةھۃ", "h"),
    **dict.fromkeys("تٹط", "t"),
    **dict.fromkeys("ثسص", "s"),
    **dict.fromkeys("ذزضظژ", "z"),
    **dict.fromkeys("دڈ", "d"),
    **dict.fromkeys("رڑ", "r"),
    **dict.fromkeys("قکخ", "k"),
    **dict.fromkeys("گغ", "g"),
    **dict.fromkeys("نں", "n"),
    "ب": "b",
    "پ": "p",
    "ج": "j",
    "چ": "c",
    "ش": "x",
    "ف": "f",
    "ل": "l",
    "م": "m",
    "ع": "a",
}
HINDI = {
    **dict.fromkeys("अआाऑॉ", "a"),
    **dict.fromkeys("इईिीएऐेैयऍॅ", "i"),
    **dict.fromkeys("उऊुूओऔोौव", "u"),
    **dict.fromkeys("कखक़ख़", "k"),
    **dict.fromkeys("गघग़", "g"),
    **dict.fromkeys("चछ", "c"),
    **dict.fromkeys("जझ", "j"),
    **dict.fromkeys("टठतथ", "t"),
    **dict.fromkeys("डढदध", "d"),
    **dict.fromkeys("ङञणनंँ", "n"),
    **dict.fromkeys("शष", "x"),
    "प": "p",
    "फ": "f",
    "ब": "b",
    "भ": "b",
    "म": "m",
    "र": "r",
    "ऋ": "r",
    "ृ": "r",
    "ल": "l",
    "स": "s",
    "ह": "h",
    "ः": "h",
}
NUKTA = {"ज\u093c": "z", "झ\u093c": "z", "फ\u093c": "f", "ड\u093c": "r", "ढ\u093c": "r"}
LATIN_RULES = [
    (r"tion|sion", "xan"),
    (r"sch|sh", "x"),
    (r"tch|ch", "C"),
    (r"ph", "f"),
    (r"^kn", "n"),
    (r"^wr", "r"),
    (r"igh", "i"),
    (r"ck|q", "k"),
    (r"c(?=[eiy])", "s"),
    (r"g(?=e$)", "j"),
    (r"c", "k"),
    (r"(?<!^)e$", ""),
    (r"(?<!x)x(?=.)|(?<=[aeiou])x$", "ks"),
    (r"C", "c"),
    (r"[eiy]", "i"),
    (r"[ouwv]", "u"),
]
WEAK = set("aiuh")
WEAK_COST = 0.25
CLOSE = {"sz", "fu", "td", "kg", "cj", "pb", "pf", "bu"}
"""Pairs that speech recognition itself confuses, above all in English words."""


@dataclass
class Match:
    score: float
    """1.0 means every sound of the script was heard."""
    weak_words: list[str]
    """Words of the script that were not heard clearly."""


def _collapse(text: str) -> str:
    return re.sub(r"(.)\1+", r"\1", text)


def _latin_sounds(word: str) -> str:
    word = unicodedata.normalize("NFD", word.lower())
    word = re.sub(r"[^a-z]", "", word).replace("x", "ks")
    for pattern, sound in LATIN_RULES[:-4]:
        word = re.sub(pattern, sound, word)
    for pattern, sound in LATIN_RULES[-3:]:
        word = re.sub(pattern, sound, word)
    return word


def sounds(word: str) -> str:
    """Reduce one word to rough sounds. Repeated sounds collapse."""
    if re.search(r"[A-Za-z]", word):
        result = _latin_sounds(word)
    else:
        word = unicodedata.normalize("NFD", word)
        for letter, sound in NUKTA.items():
            word = word.replace(letter, sound)
        result = "".join(
            char if char in "zfr" else URDU.get(char) or HINDI.get(char) or "" for char in word
        )
    return _collapse(result)


def _change_cost(a: str, b: str) -> float:
    if a == b:
        return 0.0
    if a in WEAK and b in WEAK:
        return WEAK_COST
    return 0.5 if a + b in CLOSE or b + a in CLOSE else 1.0


def _drop_cost(sound: str) -> float:
    return WEAK_COST if sound in WEAK else 1.0


def compare(script: str, transcript: str, word_threshold: float = 0.6) -> Match:
    """Align both texts sound by sound. Word borders do not matter: they differ between writers."""
    words = [(word, sounds(word)) for word in WORD.findall(TAG.sub(" ", script))]
    # A sound repeated across a word border counts once, as "کر رہی" is also written "کررہی".
    expected: list[tuple[str, int]] = []
    for index, (_, text) in enumerate(words):
        for sound in text:
            if not expected or expected[-1][0] != sound:
                expected.append((sound, index))
    heard = _collapse("".join(sounds(word) for word in WORD.findall(transcript)))
    if not expected:
        return Match(1.0, [])

    rows, columns = len(expected) + 1, len(heard) + 1
    cost = [[0.0] * columns for _ in range(rows)]
    for i in range(1, rows):
        cost[i][0] = cost[i - 1][0] + _drop_cost(expected[i - 1][0])
    for j in range(1, columns):
        cost[0][j] = cost[0][j - 1] + _drop_cost(heard[j - 1])
    for i in range(1, rows):
        sound = expected[i - 1][0]
        for j in range(1, columns):
            cost[i][j] = min(
                cost[i - 1][j - 1] + _change_cost(sound, heard[j - 1]),
                cost[i - 1][j] + _drop_cost(sound),
                cost[i][j - 1] + _drop_cost(heard[j - 1]),
            )

    errors = [0.0] * len(words)
    i, j = rows - 1, columns - 1
    while i:
        sound, owner = expected[i - 1]
        if j and cost[i][j] == cost[i - 1][j - 1] + _change_cost(sound, heard[j - 1]):
            errors[owner] += _change_cost(sound, heard[j - 1])
            i, j = i - 1, j - 1
        elif cost[i][j] == cost[i - 1][j] + _drop_cost(sound):
            errors[owner] += _drop_cost(sound)
            i -= 1
        else:
            errors[owner] += _drop_cost(heard[j - 1])
            j -= 1

    def weight(text: str) -> float:
        return sum(_drop_cost(sound) for sound in text)

    weak = [
        word
        for (word, text), error in zip(words, errors, strict=True)
        if weight(text) >= 1 and 1 - error / weight(text) < word_threshold
    ]
    total = weight("".join(sound for sound, _ in expected))
    return Match(max(0.0, 1 - cost[-1][-1] / total), weak)
