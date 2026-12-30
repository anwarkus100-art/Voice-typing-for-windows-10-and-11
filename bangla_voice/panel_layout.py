"""Pure rules for the voice panel: where it goes, click vs drag, colours, words.

No Tk or Windows imports, so everything here is unit-tested on Linux. ``panel.py``
uses these rules on Windows.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

# Size at 100 % display scale (Windows "Scale" 100 %); panel.py multiplies by the DPI scale.
WIDTH, HEIGHT = 204, 42  # 240 × 56 until 1.6.0; smaller and thinner (owner, T1.39, ADR-026)
DRAWER_HEIGHT = 34  # the extra row that the › arrow opens (translation, settings, help; T1.16)
MIC_SIZE = 34  # the round microphone button, including room for the "hearing" ring
MIC_LEFT = 4  # gap between the bar's left edge and that picture
MARGIN = 16  # gap between the panel and the screen corner
DRAG_THRESHOLD = 4  # a press that moves less than this (pixels at 100 %) is a click, not a drag
BUTTON_DRAG_THRESHOLD = 12  # … and on a button: a finger on a touchpad slides while it presses (T1.34)
DOUBLE_CLICK_SECONDS = 0.35  # a second click on the same button this soon is a double click
LEVEL_STEPS = 6  # the "hearing" ring has this many sizes (cached images, low CPU)
PILL_RADIUS = 6  # rounded corners of "বাং ⇄ EN", like Windows 11 buttons (owner, T1.21)
PILL_HEIGHT = 24
# ✕ sits close to the right edge (owner, T1.21: the gap looked odd). Not 0: Windows 11 rounds the
# window's corners and would clip a ✕ that touches the edge.
CLOSE_RIGHT_GAP = 3  # 8 until 1.3.1
# ›, ✕, ⚙ and ? as they are drawn; a click counts in the whole height of the line (R24, T1.34).
BUTTON_WIDTH, BUTTON_HEIGHT = 24, 28
BUTTON_GAP = 2  # between two of them

TITLES = {
    "idle": "ক্লিক করে বলুন",  # session over; the panel waits until ✕ (T1.14), or hides by itself (T1.46)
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
SETTINGS_WORD = "সেটিংস"  # only a tooltip on ⚙ since 1.5.0 (owner, T1.26)
TOOLTIP_MS = 500
# Google understood nothing in clear speech: ask once more (T1.19); shorter than an error word.
UNCLEAR_WORD = "আবার বলুন"
UNCLEAR_MS = 2000
NOISY_WORD = "শব্দ বেশি"  # the room is too loud to understand or to notice the end of speech (T1.27)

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
    # Glass (owner, T1.26): light falls from above, and the rim is bright.
    top: str
    bottom: str
    rim: str


DARK = Palette("#2b2b2b", "#ffffff", "#c5c5c5", "#4a4a4a", "#5a5a5a", top="#3b3b3b", bottom="#232323", rim="#6a6a6a")
LIGHT = Palette("#f9f9f9", "#1b1b1b", "#535353", "#dcdcdc", "#e8e8e8", top="#ffffff", bottom="#ececec", rim="#ffffff")

# The whole panel lets this much of itself through (1 = solid). The owner chose the light see-through
# glass (mockup no. 2, ADR-019). Tk cannot blur, and its text gets as see-through as the rest, so this is
# the most transparent value at which every word on the glass keeps a contrast of 4.5:1 on any background,
# and the white microphone on its orange more than 3:1 (R30).
GLASS_ALPHA = 0.86


def panel_alpha(transparency_effects: bool) -> float:
    """Solid when the user switched off Windows' "Transparency effects" (Settings → Colours)."""
    return GLASS_ALPHA if transparency_effects else 1.0


def seen_over(color: str, behind: str, alpha: float) -> str:
    """The colour the eye gets for a panel colour with ``behind`` shining through."""
    return mix(color, behind, alpha)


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


def is_drag(dx: int, dy: int, on_button: bool = False, scale: float = 1.0) -> bool:
    """Did the mouse move far enough to mean "move the panel"? ``on_button``: where the press began."""
    return max(abs(dx), abs(dy)) >= (BUTTON_DRAG_THRESHOLD if on_button else DRAG_THRESHOLD) * scale


def is_second_of_double_click(last: str | None, name: str, seconds: float) -> bool:
    """A double click counts as one click, or › would open the row and close it again (T1.34)."""
    return name == last and seconds < DOUBLE_CLICK_SECONDS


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


# ---------------------------------------------------------------- hide when speaking is over (T1.46)
HIDE_AFTER_ENTER = 1.0  # seconds: the user sees that the words are in, then the panel goes


class HideWhenDone:
    """When does the panel leave the screen by itself? Only with the switch in Settings on (owner, ADR-031);
    otherwise it waits there until ✕ (T1.14). The app asks ``due`` twice a second, so this needs no timer."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._at: float | None = None  # hide at this moment; None = the panel stays

    def session_started(self) -> None:
        self._at = None

    def session_over(self, enabled: bool, ended: str, flash_left: float) -> None:
        """``ended``: "timeout" (silence), "finish" (Enter), "cancel" (Esc) or "error".
        ``flash_left``: seconds that a word like "নেট নেই" still needs to be read."""
        if not enabled:
            self._at = None
            return
        wait = {"cancel": 0.0, "finish": max(HIDE_AFTER_ENTER, flash_left)}.get(ended, flash_left)
        self._at = self._clock() + wait

    def due(self, mouse_on_panel: bool) -> bool:
        """Hide now? True once. Never under the mouse: the user may be about to click › or ⚙."""
        if self._at is None or mouse_on_panel or self._clock() < self._at:
            return False
        self._at = None
        return True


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


# ---------------------------------------------------------------- where everything is on the panel
Spot = tuple[int, int, int, int]  # left, top, width, height inside the bar or the row


def bar_spots(px: Callable[[float], int], badge_width: int = 0, close_here: bool = True) -> dict[str, Spot]:
    """The bar, one line (owner, T1.17): mic · word · (EN) · › · ✕. ``px`` scales for the display.

    ✕'s place stays empty while ✕ is up in the row, so ‹ does not move away from the mouse (R24).
    """
    height, button = px(HEIGHT), px(BUTTON_WIDTH)
    y = (height - px(BUTTON_HEIGHT)) // 2
    close_x = px(WIDTH) - px(CLOSE_RIGHT_GAP) - button
    arrow_x = close_x - px(BUTTON_GAP) - button
    spots = {
        "mic": (px(MIC_LEFT), (height - px(MIC_SIZE)) // 2, px(MIC_SIZE), px(MIC_SIZE)),
        "arrow": (arrow_x, y, button, px(BUTTON_HEIGHT)),
    }
    if close_here:
        spots["close"] = (close_x, y, button, px(BUTTON_HEIGHT))
    right = arrow_x - px(2)
    if badge_width:
        right -= badge_width
        spots["badge"] = (right, y, badge_width, px(BUTTON_HEIGHT))
        right -= px(2)
    word_x = px(MIC_LEFT) + px(MIC_SIZE) + px(4)
    spots["word"] = (word_x, y, right - word_x, px(BUTTON_HEIGHT))
    return spots


def row_spots(px: Callable[[float], int], switch_width: int, close_here: bool = True) -> dict[str, Spot]:
    """The › row: "বাং ⇄ EN" · ⚙ on the left, ? and (when the row is on top) ✕ on the right (T1.26)."""
    height, button = px(DRAWER_HEIGHT), px(BUTTON_WIDTH)
    y, pill_y = (height - px(BUTTON_HEIGHT)) // 2, (height - px(PILL_HEIGHT)) // 2
    last_x = px(WIDTH) - px(CLOSE_RIGHT_GAP) - button
    spots = {
        "switch": (px(10), pill_y, switch_width, px(PILL_HEIGHT)),
        "settings": (px(10) + switch_width + px(8), y, px(34), px(BUTTON_HEIGHT)),
        "help": (last_x - px(BUTTON_GAP) - button if close_here else last_x, y, button, px(BUTTON_HEIGHT)),
    }
    if close_here:
        spots["close"] = (last_x, y, button, px(BUTTON_HEIGHT))
    return spots


def spot_at(spots: dict[str, Spot], x: int, y: int) -> str | None:
    """Which button is at (x, y)? None = the panel itself (drag it).

    The buttons of a line stand side by side, so each one owns the line's whole height (T1.34).
    ``y`` is on the canvas; negative while the mouse is held and has left it upwards.
    """
    for name, (left, _top, width, _height) in spots.items():
        if name not in ("word", "badge") and left <= x < left + width and y >= 0:
            return name
    return None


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
