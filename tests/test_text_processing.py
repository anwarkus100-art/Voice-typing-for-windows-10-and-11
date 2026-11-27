import unicodedata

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
