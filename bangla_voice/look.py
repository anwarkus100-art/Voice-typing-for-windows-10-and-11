"""Colours of the Settings, "?" and welcome windows and how large they may get (owner, T1.26, T1.35). Pure, no Tk.

Light is a warm off-white, never pure white (owner: "সাদা ব্যাকগ্রাউন্ড না দিয়ে অফ হোয়াইট"); Dark
follows Windows. The orange of the microphone marks everything that can be clicked or is on.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .panel_layout import MIC_COLOR


@dataclass(frozen=True)
class Look:
    window: str
    card: str
    edge: str  # thin outline of a card
    line: str  # between two rows of a card
    text: str
    sub: str  # small explaining text
    orange: str  # orange *words*: darker (Light) or lighter (Dark) than the mic, to stay readable
    track: str  # behind the side-by-side buttons and the microphone test's bar
    chosen: str  # the chosen one of the side-by-side buttons
    off: str  # a switch that is off
    warm_a: str  # the Ctrl + Alt card and the Donate card: from this…
    warm_b: str  # …to this, left to right
    warm_edge: str


ON = MIC_COLOR  # a switch that is on, the keys, the "বন্ধ করুন" button
KEY_SHADE = "#8f380b"  # lower edge of a key, so it looks like one

LIGHT = Look(
    window="#f5f2ec",
    card="#fcfaf6",
    edge="#e4dfd5",
    line="#ece7dd",
    text="#1b1b1b",
    sub="#625d55",
    orange="#b0440a",
    track="#ebe6dc",
    chosen="#fcfaf6",
    off="#c9c3b8",
    warm_a="#fdeadd",
    warm_b="#fcf7f1",
    warm_edge="#f0d2be",
)
DARK = Look(
    window="#202020",
    card="#2b2b2b",
    edge="#3a3a3a",
    line="#383838",
    text="#f5f5f5",
    sub="#b9b9b9",
    orange="#ff9d66",
    track="#1f1f1f",
    chosen="#3d3d3d",
    off="#5a5a5a",
    warm_a="#43291b",
    warm_b="#2f2723",
    warm_edge="#5e3a26",
)

WIDTH = 520  # as in the accepted mockup no. 5, at 100 % display scale
HELP_WIDTH = 420  # the "?" window, as in mockup T1.35 no. 1
WELCOME_WIDTH = 420  # the first-launch window (T1.48)
SCREEN_GAP = 24  # leave at least this much of the screen free
TK_PIECE = 200  # bytes (about 70 Bangla letters): the longest line Tk draws in one go on Windows


def look(light: bool) -> Look:
    return LIGHT if light else DARK


def view_height(content: int, fixed: int, screen: int, gap: int = SCREEN_GAP) -> int:
    """Height of the scrolling part: all of it if the screen has room, else what fits.

    ``fixed`` is the part that must always be on screen (title bar, "বন্ধ করুন", "Developed by").
    On a small laptop (1366 × 768) the cards scroll instead of running off the screen.
    """
    return max(120, min(content, screen - fixed - gap))


def fit_lines(text: str, width: int, measure: Callable[[str], int]) -> str:
    """``text`` with line breaks between words: no line wider than ``width``, none longer than ``TK_PIECE``.

    Tk on Windows draws a longer line in pieces and cuts wherever 200 bytes end, also between a letter and
    its vowel sign: "সার্ভারে" lost its last sign to a dotted circle (T1.44, fix log #14). A text that
    fits in one piece stays exactly as it is; Tk wraps it.
    """
    if len(text.encode()) <= TK_PIECE:
        return text
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            longer = f"{line} {word}" if line else word
            if line and (len(longer.encode()) > TK_PIECE or measure(longer) > width):
                lines.append(line)
                longer = word
            line = longer
        lines.append(line)
    return "\n".join(lines)


def segment_at(x: int, widths: list[int]) -> int:
    """Which of the side-by-side buttons is at ``x`` (their widths in order)? Outside = the nearest one."""
    for index, width in enumerate(widths):
        if x < width:
            return index
        x -= width
    return len(widths) - 1
