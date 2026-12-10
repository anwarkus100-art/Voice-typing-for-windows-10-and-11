"""Bangla speech → English text (T1.11, experimental, off by default).

Uses Google Translate's free web endpoint over HTTPS with Python's own ``urllib``
(no new package, no key). Only the recognised *text* is sent, never the voice.
Unofficial like the speech API, so every failure raises ``TranslationError`` and the
caller types the Bangla instead (risk R22).
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from collections.abc import Callable

from . import __version__
from .text_processing import apply_voice_commands, tidy_spacing

TRANSLATE_ENDPOINT = "https://translate.googleapis.com/translate_a/single"
TIMEOUT = 5.0  # seconds for one request; translation must never hold up typing for long
_USER_AGENT = f"Baklipi/{__version__}"
# Bangla digits and the danda (।) that may be left in a line that has no words to translate.
_TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯।", "0123456789.")
_END_MARKS = {"।": ".", "?": "?", "!": "!"}  # Bangla sentence end → English
_LONE_I = re.compile(r"\bi\b(?!\.\w)")  # "i" and "i'm", but not "i.e."
# Start of the line, or after ? ! or a full stop that ends a word ("rice. he"), not "i.e. page" or "U.S. army".
_SENTENCE_START = re.compile(r"(^|(?:[?!]|(?<=\w{2})\.)\s+)([a-z])")


class TranslationError(Exception):
    """The text could not be translated (network, Google refused, or an odd answer)."""


def build_url(text: str, source: str = "bn", target: str = "en") -> str:
    query = urllib.parse.urlencode({"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text})
    return f"{TRANSLATE_ENDPOINT}?{query}"


def parse_response(body: str) -> str:
    """The English text in Google's answer: ``[[["I eat rice", "আমি ভাত খাই", …], …], …]``."""
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise TranslationError("the answer is not JSON") from exc
    if not isinstance(data, list) or not data or not isinstance(data[0], list):
        raise TranslationError("unexpected answer")
    parts = [seg[0] for seg in data[0] if isinstance(seg, list) and seg and isinstance(seg[0], str)]
    text = "".join(parts).strip()
    if not text:
        raise TranslationError("empty translation")
    return text


def translate_line(text: str, timeout: float = TIMEOUT) -> str:
    """One line of Bangla → English. Raises ``TranslationError``."""
    # build_url always gives the fixed https:// endpoint, so no file: or custom scheme can be opened.
    request = urllib.request.Request(build_url(text), headers={"User-Agent": _USER_AGENT})  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            body = response.read().decode("utf-8")
    except (OSError, ValueError) as exc:  # URLError, HTTPError and timeouts are OSError
        raise TranslationError(f"{type(exc).__name__}: {exc}") from exc
    return parse_response(body)


def polish(english: str, bangla: str) -> str:
    """Fix only what Google's free endpoint sometimes leaves out; never reword.

    Seen in CI: "আমি ভাত খাই।" came back as "i eat rice". The pronoun "I" and sentence
    starts get capitals, and the Bangla sentence's end mark (। ? !) is kept.
    """
    text = _LONE_I.sub("I", english.strip())
    text = _SENTENCE_START.sub(lambda m: m.group(1) + m.group(2).upper(), text)
    end = _END_MARKS.get(bangla.rstrip()[-1:])
    if end and text and text[-1] not in ".?!":
        text += end
    return text


def needs_translation(line: str) -> bool:
    """Only lines with words go to Google; "।" or "১২৩" alone are converted here."""
    return any(ch.isalpha() for ch in line)


def translate_phrase(
    raw: str, timeout: float = TIMEOUT, translate_one: Callable[[str, float], str] = translate_line
) -> str:
    """Raw Bangla from the speech engine → English, ready for ``tidy_spacing``.

    Spoken commands ("দাঁড়ি", "নতুন লাইন") are applied in Bangla first, so they become
    punctuation and line breaks instead of being translated as words. Each line is
    translated on its own so line breaks survive.
    """
    prepared = tidy_spacing(apply_voice_commands(raw, "bn"))
    lines = []
    for line in prepared.split("\n"):
        if needs_translation(line):
            line = polish(translate_one(line, timeout), line)
        lines.append(line.translate(_TO_ASCII))
    return "\n".join(lines)
