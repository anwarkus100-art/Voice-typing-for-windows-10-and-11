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


def apply_voice_commands(text: str, language: str) -> str:
    """Replace spoken punctuation commands ("দাঁড়ি", "new line", ...) with symbols."""
    key = "bn" if language.lower().startswith("bn") else "en"
    pattern, table = _PATTERNS[key]
    text = _nfc(text)
    return pattern.sub(lambda m: table[m.group(0).lower() if key == "en" else m.group(0)], text)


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
