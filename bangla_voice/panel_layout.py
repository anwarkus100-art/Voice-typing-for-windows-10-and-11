"""Pure rules for the voice panel: where it goes, click vs drag, colours, words.

No Tk or Windows imports, so everything here is unit-tested on Linux. ``panel.py``
uses these rules on Windows.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

# Size at 100 % display scale (Windows "Scale" 100 %); panel.py multiplies by the DPI scale.
WIDTH, HEIGHT = 240, 56  # 216 until 1.3.0; › and ✕ side by side need one more button (owner, T1.17)
DRAWER_HEIGHT = 40  # the extra row that the › arrow opens (translation, settings, help; T1.16)
MIC_SIZE = 44  # the round microphone button, including room for the "hearing" ring
MARGIN = 16  # gap between the panel and the screen corner
DRAG_THRESHOLD = 4  # a press that moves less than this (pixels) is a click, not a drag
LEVEL_STEPS = 6  # the "hearing" ring has this many sizes (cached images, low CPU)
PILL_RADIUS = 6  # rounded corners of "বাং ⇄ EN", like Windows 11 buttons (owner, T1.21)
PILL_HEIGHT = 26
# ✕ sits close to the right edge (owner, T1.21: the gap looked odd). Not 0: Windows 11 rounds the
# window's corners and would clip a ✕ that touches the edge.
CLOSE_RIGHT_GAP = 3  # 8 until 1.3.1

TITLES = {
    "idle": "ক্লিক করে বলুন",  # session over; the panel waits until ✕ (T1.14)
    # T1.25 (owner, ADR-017): after Ctrl + Alt the microphone needs a moment. Never invite speech
    # before the app can hear it: grey "চালু হচ্ছে…" first, "শুনছি…" once the first sound arrives.
    "opening": "চালু হচ্ছে…",
    "listening": "শুনছি…",
    "hearing": "শুনছি…",
    "processing": "লিখছি…",
}
# The › row (T1.16): the "বাং ⇄ EN" translation button (T1.18), settings, help.
OUTPUT_BANGLA, OUTPUT_ENGLISH = "বাং", "EN"
SWAP = "\u21c4"  # ⇄: one arrow বাং → EN on top, one EN → বাং below (owner, T1.18)
SETTINGS_WORD = "সেটিংস"
# Google understood nothing in clear speech: ask once more (T1.19); shorter than an error word.
UNCLEAR_WORD = "আবার বলুন"
UNCLEAR_MS = 2000

MIC_COLOR = "#ca5010"  # orange (owner, T1.17); Windows' own orange, a white mic on it keeps 4.5:1 contrast
PROCESSING = "#0067c0"  # blue: typing what was said (amber until 1.3.0, too close to the orange mic)
IDLE = "#8a8a8a"  # grey: not listening; click the mic to speak again
ANIMATED_STATES = ("listening", "hearing")  # only these redraw every 50 ms; idle costs no CPU

Area = tuple[int, int, int, int]  # left, top, right, bottom


@dataclass(frozen=True)
class Palette:
    bg: str
    fg: str
    sub: str  # the ✕ glyph
    hover: str  # ✕ background under the mouse
    border: str  # thin window border (Windows 11)


DARK = Palette(bg="#2b2b2b", fg="#ffffff", sub="#c5c5c5", hover="#3d3d3d", border="#454545")
LIGHT = Palette(bg="#f9f9f9", fg="#1b1b1b", sub="#5c5c5c", hover="#e5e5e5", border="#d1d1d1")


def palette(light: bool) -> Palette:
    return LIGHT if light else DARK


# ---------------------------------------------------------------- position
def default_position(area: Area, width: int, height: int, margin: int) -> tuple[int, int]:
    """Bottom-right corner of the work area (the screen without the taskbar)."""
    left, top, right, bottom = area
    return max(left, right - width - margin), max(top, bottom - height - margin)


def resolve_position(
    saved: tuple[int, int] | None,
    area: Area,
    width: int,
    height: int,
    margin: int,
    on_screen: Callable[[int, int], bool],
) -> tuple[int, int]:
    """Where to show the panel: where the user left it, if that is still on a screen.

    If the saved spot is gone (for example an external monitor was unplugged), the
    panel comes back to the default corner instead of opening where nobody sees it.
    """
    if saved is not None:
        x, y = saved
        if on_screen(x + width // 2, y + height // 2):
            return x, y
    return default_position(area, width, height, margin)


def is_drag(dx: int, dy: int, threshold: int = DRAG_THRESHOLD) -> bool:
    return max(abs(dx), abs(dy)) >= threshold


def mic_click_action(session_active: bool, capturing: bool) -> str | None:
    """What a click on the panel's microphone does (owner: Ctrl+Alt *and* the mic both start speaking).

    Waiting (no session) → "start"; listening → "finish" (like Enter); while the last
    words are being typed → nothing.
    """
    if not session_active:
        return "start"
    if capturing:
        return "finish"
    return None


def window_click_action(session_active: bool) -> str:
    """⚙ Settings or ? Help on the panel (T1.16). Those windows take keyboard focus.

    While the user speaks, focus must stay in their app, or the words would be typed
    into our window: the session is finished first and the window opens when it ends.
    """
    return "after_session" if session_active else "open"


# ---------------------------------------------------------------- the › drawer (T1.16)
# The panel keeps its size (owner: "মেনুটা এতটুকুই থাকবে যতটুকু আছে"). The › arrow under ✕ opens
# one extra row. ``saved_pos`` is always where the bar itself is; the window grows around it.
def drawer_opens_above(bar_y: int, drawer_height: int, area_top: int) -> bool:
    """Above the bar if there is room on the screen (the default bottom-right spot), else below."""
    return bar_y - drawer_height >= area_top


def window_box(
    bar: tuple[int, int], width: int, bar_height: int, drawer_height: int, expanded: bool, above: bool
) -> tuple[int, int, int, int]:
    """The whole window (x, y, width, height) for a bar at ``bar``: the bar never moves on screen."""
    x, y = bar
    if not expanded:
        return x, y, width, bar_height
    return x, y - drawer_height if above else y, width, bar_height + drawer_height


def bar_origin(window: tuple[int, int], drawer_height: int, expanded: bool, above: bool) -> tuple[int, int]:
    """Where the bar is, from where the window is (after a drag)."""
    x, y = window
    return (x, y + drawer_height) if expanded and above else (x, y)


def arrow_points_right(expanded: bool) -> bool:
    """The arrow next to ✕ points sideways: › while the row is closed, ‹ while it is open (owner, T1.17)."""
    return not expanded


def close_in_row(expanded: bool, above: bool) -> bool:
    """While the › row is open above the bar, ✕ moves to the top-right corner, into the row.

    Owner (T1.21): "ক্রস চিহ্ন যেন উপরের ডান কর্নারে চলে যায়", and then no ✕ on the bar. When
    the row opens below the bar (panel near the top of the screen) the bar is on top, so ✕
    stays on the bar: that already is the top-right corner.
    """
    return expanded and above


def translate_click(on: bool, available: bool) -> bool | None:
    """A click anywhere on "বাং ⇄ EN" (T1.18): translation on ↔ off, or nothing while English is spoken."""
    if not available:
        return None
    return not on


def level_step(level: float, steps: int = LEVEL_STEPS) -> int:
    """Microphone level 0–1 → one of ``steps + 1`` ring sizes."""
    return round(min(max(level, 0.0), 1.0) * steps)


# ---------------------------------------------------------------- colours
def state_color(state: str) -> str:
    if state == "processing":
        return PROCESSING
    if state in ("idle", "opening"):
        return IDLE  # grey: not hearing yet (T1.25) or not listening at all
    return MIC_COLOR  # listening, hearing


def contrast(color_a: str, color_b: str) -> float:
    """WCAG contrast ratio between two colours (1 to 21)."""
    light, dark = sorted((_luminance(color_a), _luminance(color_b)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def _luminance(color: str) -> float:
    channels = []
    for i in (1, 3, 5):
        c = int(color[i : i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def glyph_color(fill: str) -> str:
    """White or near-black microphone, whichever is easier to see on ``fill`` (WCAG contrast)."""
    lum = _luminance(fill)
    white_contrast = 1.05 / (lum + 0.05)
    dark_contrast = (lum + 0.05) / (_luminance("#1b1b1b") + 0.05)
    return "#ffffff" if white_contrast >= dark_contrast else "#1b1b1b"


def mix(color_a: str, color_b: str, amount: float) -> str:
    """``amount`` of ``color_a`` blended over ``color_b``."""
    out = []
    for i in (1, 3, 5):
        a, b = int(color_a[i : i + 2], 16), int(color_b[i : i + 2], 16)
        out.append(round(a * amount + b * (1 - amount)))
    return "#{:02x}{:02x}{:02x}".format(*out)


# ---------------------------------------------------------------- words
def split_error(message: str) -> tuple[str, str]:
    """Engine errors are "short word\\ndetail": the word goes on the panel, the detail in a notification."""
    short, _, detail = message.partition("\n")
    return short.strip(), detail.strip() or short.strip()
