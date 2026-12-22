import unicodedata

import pytest

from bangla_voice.text_processing import (
    apply_voice_commands,
    process_transcript,
    starts_with_closing_punctuation,
    tidy_spacing,
)


def test_bangla_full_stop_and_comma():
    assert process_transcript("আমি ভাত খাই দাঁড়ি", "bn-BD") == "আমি ভাত খাই।"
    assert process_transcript("হ্যালো কমা কেমন আছো প্রশ্নবোধক", "bn-BD") == "হ্যালো, কেমন আছো?"


def test_decomposed_rra_still_matches():
    # ড় written as ড + nukta must match the same command.
    decomposed = "দাঁড" + "়" + "ি"
    assert process_transcript(f"ঠিক আছে {decomposed}", "bn-BD") == "ঠিক আছে।"
    precomposed = "দাঁড়ি"
    assert process_transcript(f"ঠিক আছে {precomposed}", "bn-BD") == "ঠিক আছে।"


def test_longest_command_wins():
    assert apply_voice_commands("এক সেমিকোলন দুই", "bn-BD") == "এক ; দুই"
    assert process_transcript("প্রথম লাইন নতুন লাইন দ্বিতীয়", "bn-BD") == "প্রথম লাইন\nদ্বিতীয়"


def test_command_inside_word_not_replaced():
    # "কমা" inside "কমানো" must stay untouched.
    assert process_transcript("দাম কমানো হবে", "bn-BD") == "দাম কমানো হবে"


def test_bangla_digits():
    assert process_transcript("আমার বয়স 25", "bn-BD") == "আমার বয়স ২৫"
    assert process_transcript("আমার বয়স 25", "bn-BD", bangla_digits=False) == "আমার বয়স 25"


def test_english_commands():
    assert process_transcript("Hello comma how are you question mark", "en-US") == "Hello, how are you?"
    assert process_transcript("one New Line two", "en-US") == "one\ntwo"
    assert process_transcript("I have 2 cats", "en-US") == "I have 2 cats"


def test_tidy_spacing():
    assert tidy_spacing("a  ,  b ।") == "a, b।"


def test_output_is_nfc():
    out = process_transcript("দাঁড়ি", "bn-BD")
    assert out == "।"
    assert unicodedata.is_normalized("NFC", process_transcript("বাংলা", "bn-BD"))


def test_starts_with_punctuation():
    assert starts_with_closing_punctuation("।")
    assert not starts_with_closing_punctuation("আমি")
    assert not starts_with_closing_punctuation("")


# ---------- T1.29: "দাড়ি", "কমা" and "কোলন" are also ordinary words (fix log #11) ----------
ORDINARY_WORDS = [
    "তার মুখে লম্বা দাড়ি আছে",
    "আমার দাড়ি কাটতে হবে",
    "উনি দাড়ি রেখেছেন",
    "তার দাড়ি ছিল না",
    "মুখে দাড়ি নিয়ে সে এল",
    "গোঁফ দাড়ি কামানো দরকার",
    "দাম কমা দরকার",
    "দাম কমা শুরু হয়েছে",
    "জ্বর কমা পর্যন্ত অপেক্ষা",
    "জিনিসের দাম বাড়া কমা চলছে",
    "কোলন ক্যান্সার",
    "তার কোলন অপারেশন হয়েছে",
]
STILL_PUNCTUATION = [
    ("আমি ভাত খাই দাড়ি তুমি কেমন আছো", "আমি ভাত খাই। তুমি কেমন আছো"),
    ("আমি ভাত খাই দাড়ি", "আমি ভাত খাই।"),
    ("দাড়ি", "।"),
    ("বইটা আমার দাড়ি", "বইটা আমার।"),
    ("কলমটা তার দাঁড়ি", "কলমটা তার।"),
    ("বাড়িটা অনেক বড় দাড়ি আমি কিনব", "বাড়িটা অনেক বড়। আমি কিনব"),
    ("ছেলেটা লম্বা দাড়ি", "ছেলেটা লম্বা।"),
    ("কথাটা শুধু মুখে মুখে দাড়ি", "কথাটা শুধু মুখে মুখে।"),  # the last word said: a full stop
    ("মুখে দাঁড়ি আছে", "মুখে। আছে"),  # with chandrabindu it is always the full stop
    ("চাল কমা ডাল কমা তেল", "চাল, ডাল, তেল"),
    ("চালের দাম কমা ডালের দাম", "চালের দাম, ডালের দাম"),
    ("হ্যালো কমা শুরু করা যাক", "হ্যালো, শুরু করা যাক"),
    ("হ্যাঁ কমা সম্ভব হলে আসব", "হ্যাঁ, সম্ভব হলে আসব"),
    ("দাম কমা", "দাম,"),
    ("বিষয় কোলন ছুটির আবেদন", "বিষয়: ছুটির আবেদন"),
    ("বিষয় কোলন অপারেশন সংক্রান্ত", "বিষয়: অপারেশন সংক্রান্ত"),
]


@pytest.mark.parametrize("sentence", ORDINARY_WORDS)
def test_an_ordinary_word_stays_a_word(sentence):
    assert process_transcript(sentence, "bn-BD") == unicodedata.normalize("NFC", sentence)


@pytest.mark.parametrize("said, typed", STILL_PUNCTUATION)
def test_the_spoken_command_is_still_punctuation(said, typed):
    assert process_transcript(said, "bn-BD") == unicodedata.normalize("NFC", typed)
