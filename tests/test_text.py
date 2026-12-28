import pytest

from backend import text
from backend.phonetics import compare, sounds


def test_detects_language_of_blended_text():
    assert text.detect_language("آپ کا account balance") == "ur"
    assert text.detect_language("मेरा laptop slow है") == "hi"
    assert text.detect_language("just English") == "en"


def test_cleans_arabic_letters_and_digits():
    assert text.clean("كيا  ۲۵") == "کیا 25"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("5 لوگ", "پانچ لوگ"), ("5%", "پانچ فیصد"), ("2.5", "دو اعشاریہ پانچ")],
)
def test_spells_urdu_numbers(raw, expected):
    assert text.spell_numbers(raw, "ur") == expected


def test_keeps_punctuation_after_numbers():
    assert text.spell_numbers("5, 5", "hi") == "पाँच, पाँच"


def test_dictionary_replaces_whole_words_only():
    entries = {"SaaS": "سیس", "کل": "کَل"}
    assert text.apply_dictionary("saas اور کلام، کل۔", entries) == "سیس اور کلام، کَل۔"


def test_prepare_leaves_tags_alone():
    assert text.prepare("[B EY1 S] 5", "ur", {}) == "[B EY1 S] پانچ"


def test_splits_sentences_but_not_decimals_or_quotes():
    script = "یہ پہلا جملہ ہے۔ کیا یہ دوسرا ہے؟ Version 2.5 is out. Done!\n\n---"
    assert text.split_sentences(script) == [
        "یہ پہلا جملہ ہے۔",
        "کیا یہ دوسرا ہے؟",
        "Version 2.5 is out.",
        "Done!",
    ]


def test_splits_long_sentences_at_commas():
    pieces = text.split_sentences("، ".join(["یہ ایک لمبا جملہ ہے"] * 20))
    assert len(pieces) > 1
    assert all(len(piece) <= 200 for piece in pieces)


@pytest.mark.parametrize(
    "words",
    [("balance", "بیلنس"), ("mobile", "موبائل"), ("team", "ٹیم"), ("video", "ویڈیو", "वीडियो")],
)
def test_same_word_sounds_alike_in_every_script(words):
    for other in words[1:]:
        assert compare(words[0], other).score >= 0.75, [sounds(word) for word in words]


def test_word_borders_do_not_matter():
    assert compare("کر رہی ہے", "کررہی ہے").score == 1.0


def test_names_the_word_that_went_wrong():
    result = compare("آپ کا دروازہ بند ہے", "آپ کا بسم بند ہے")
    assert result.score < 0.9
    assert result.weak_words == ["دروازہ"]
