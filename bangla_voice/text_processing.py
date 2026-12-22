"""Turn raw speech-recognition output into text ready to type.

Pure functions only (no Windows / audio dependencies) so they can be tested
anywhere.
"""

from __future__ import annotations

import re
import unicodedata

# Spoken command -> text to insert. Longer phrases must win over shorter ones
# that they contain (e.g. "সেমিকোলন" vs "কোলন"); the regex below sorts by length.
BANGLA_COMMANDS: dict[str, str] = {
    "নতুন অনুচ্ছেদ": "\n\n",
    "নতুন প্যারা": "\n\n",
    "নতুন লাইন": "\n",
    "দাঁড়ি": "।",
    "দাড়ি": "।",
    "দারি": "।",
    "পূর্ণচ্ছেদ": "।",
    "কমা": ",",
    "প্রশ্নবোধক চিহ্ন": "?",
    "প্রশ্নবোধক": "?",
    "প্রশ্ন চিহ্ন": "?",
    "বিস্ময়সূচক চিহ্ন": "!",
    "বিস্ময়সূচক": "!",
    "আশ্চর্যবোধক চিহ্ন": "!",
    "সেমিকোলন": ";",
    "কোলন": ":",
    "হাইফেন": "-",
    "ড্যাশ": "-",
}

ENGLISH_COMMANDS: dict[str, str] = {
    "new paragraph": "\n\n",
    "new line": "\n",
    "full stop": ".",
    "period": ".",
    "comma": ",",
    "question mark": "?",
    "exclamation mark": "!",
    "semicolon": ";",
    "colon": ":",
    "hyphen": "-",
    "dash": "-",
}

# Three commands are also ordinary words: দাড়ি (a beard), কমা (to go down) and কোলন (the bowel).
# The words around them decide (T1.29). Only clear cases are listed, so anything else stays
# punctuation as before: "বইটা আমার দাড়ি" must become "বইটা আমার।", never a beard. Every entry is the
# beginning of a word ("রেখে" covers রেখেছে, রেখেছেন…). "দাঁড়ি" is always the full stop.
_BEARD_BEFORE = ("মুখে", "মুখভর্তি", "গালে", "গোঁফ")
_BEARD_AFTER = ("আছে", "নেই", "ছিল", "কাট", "কেটে", "কামা", "রাখ", "রেখে", "গোঁফ", "টুপি", "গজা", "উঠে", "ওয়ালা")
_GOES_DOWN = (
    *("দাম", "মূল্য", "ভাড়া", "খরচ", "বেতন", "সুদ", "রেট", "জ্বর", "ব্যথা", "ব্যাথা", "ওজন", "চাপ", "প্রেশার", "সুগার"),
    *("তাপমাত্রা", "গরম", "শীত", "বৃষ্টি", "পানি", "গতি", "শব্দ", "আওয়াজ", "সংখ্যা", "রোগ"),
)
_AFTER_GOING_DOWN = (
    *("দরকার", "উচিত", "প্রয়োজন", "সম্ভব", "শুরু", "পর্যন্ত"),
    *("ছাড়া", "নিয়ে", "মানে", "জরুরি", "ভালো"),
)
_UP_AND_DOWN = ("বাড়া", "ওঠা")
_BOWEL_AFTER = ("ক্যান্সার", "ক্যানসার", "অপারেশন", "ইনফেকশন", "সার্জারি")
_LABELS = ("বিষয়", "নাম", "রোগ", "ঠিকানা", "তারিখ")  # "বিষয় কোলন…" always means the sign

# Punctuation that attaches to the previous word (no space before it).
CLOSING_PUNCTUATION = "।,.?!:;"

_BANGLA_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def _command_pattern(commands: dict[str, str]) -> re.Pattern[str]:
    keys = sorted((_nfc(k) for k in commands), key=len, reverse=True)
    alternation = "|".join(re.escape(k) for k in keys)
    # Bangla vowel signs are not \w in Python, so \b is unreliable: use
    # "not preceded/followed by a non-space" as the word boundary instead.
    return re.compile(rf"(?<!\S)(?:{alternation})(?!\S)", re.IGNORECASE)


_PATTERNS = {
    "bn": (_command_pattern(BANGLA_COMMANDS), {_nfc(k): v for k, v in BANGLA_COMMANDS.items()}),
    "en": (_command_pattern(ENGLISH_COMMANDS), {k.lower(): v for k, v in ENGLISH_COMMANDS.items()}),
}


def _starts(word: str, beginnings: tuple[str, ...]) -> bool:
    return bool(word) and word.startswith(tuple(_nfc(b) for b in beginnings))


def _is_ordinary_word(word: str, before: str, after: str) -> bool:
    """Is this spoken "command" really the ordinary word, judging by its neighbours? (T1.29)"""
    if word in (_nfc("দাড়ি"), _nfc("দারি")):
        return bool(after) and (_starts(before, _BEARD_BEFORE) or _starts(after, _BEARD_AFTER))
    if word == _nfc("কমা"):
        if _starts(before, _UP_AND_DOWN) or _starts(after, _UP_AND_DOWN):
            return True
        return _starts(before, _GOES_DOWN) and _starts(after, _AFTER_GOING_DOWN)
    if word == _nfc("কোলন"):
        return _starts(after, _BOWEL_AFTER) and not _starts(before, _LABELS)
    return False


def apply_voice_commands(text: str, language: str) -> str:
    """Replace spoken punctuation commands ("দাঁড়ি", "new line", ...) with symbols."""
    key = "bn" if language.lower().startswith("bn") else "en"
    pattern, table = _PATTERNS[key]
    text = _nfc(text)

    def replace(match: re.Match[str]) -> str:
        said = match.group(0)
        if key == "en":
            return table[said.lower()]
        before, after = text[: match.start()].split(), text[match.end() :].split()
        if _is_ordinary_word(said, before[-1] if before else "", after[0] if after else ""):
            return said
        return table[said]

    return pattern.sub(replace, text)


def tidy_spacing(text: str) -> str:
    """Remove spaces before punctuation and around line breaks."""
    text = re.sub(rf"[ \t]+([{re.escape(CLOSING_PUNCTUATION)}])", r"\1", text)
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip(" \t")


def to_bangla_digits(text: str) -> str:
    return text.translate(_BANGLA_DIGITS)


def process_transcript(text: str, language: str, bangla_digits: bool = True) -> str:
    """Full pipeline: commands -> spacing -> (optional) Bangla digits."""
    text = tidy_spacing(apply_voice_commands(text, language))
    if bangla_digits and language.lower().startswith("bn"):
        text = to_bangla_digits(text)
    return text


def starts_with_closing_punctuation(text: str) -> bool:
    return bool(text) and text[0] in CLOSING_PUNCTUATION
