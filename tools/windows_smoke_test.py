"""Smoke test of the Windows-only parts, run by CI on GitHub's windows-latest runner.

Fatal checks: modules import, the panel window works (small, bottom-right, can be
dragged, comes back to the corner when its saved spot is off-screen, every word fits),
the donate window opens, the keyboard hook installs and recognises Ctrl+Alt / Enter,
a session without a usable microphone ends cleanly instead of hanging, after a
session the panel stays on screen, waiting, with Enter/Esc released (T1.14), the
› row (বাং ⇄ EN, ⚙, ?) and the settings window with the About section work (T1.16, T1.18),
the bar is one line with an orange mic, › and ✕ side by side (T1.17), "বাং ⇄ EN" is a rounded pill
and ✕ sits at the very right (at the top-right corner while the row is open) (T1.21), the panel is
see-through glass and solid without Windows' transparency effects, ⚙ has a "সেটিংস" tooltip (T1.26), the
settings window starts with the Ctrl + Alt shortcut and ends with "Developed by" and the company's name as
the link (T1.24, T1.26), its switches and side-by-side buttons ask for the right change, the microphone
test ends with a sentence (T1.27), the speech model tells noise from silence (T1.27), dictated text is
kept out of Win + V (T1.30), long texts are drawn whole (T1.44), the welcome window shows the keys and
Ctrl + Alt closes it (T1.24), a new session shows "চালু হচ্ছে…" until the microphone delivers sound (T1.25), the
panel hides by itself after speaking when the user wants that (T1.46), the windows carry our own icon, and the
panel finds its way on a second screen (T1.48).
Non-fatal (warning): clipboard and typing Bangla into a real text box, which need
an interactive desktop that CI runners may not fully provide.
"""

from __future__ import annotations

import faulthandler
import gc
import json
import pathlib
import queue
import subprocess
import sys
import threading
import time
import traceback

sys.path.insert(0, ".")
# The Windows CI console is cp1252; Bangla in an assertion message must not crash the report.
# Line buffering: if the process dies, every line printed so far is still in the CI log.
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace", line_buffering=True)
sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace", line_buffering=True)
faulthandler.enable()  # a native crash prints the Python stack of every thread

failures: list[str] = []


def check(name: str, fatal: bool = True):
    def wrap(fn):
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            print(f"{'FAIL' if fatal else 'WARN'}  {name}\n{traceback.format_exc()}")
            if fatal:
                failures.append(name)
            else:
                print(f"::warning::{name} failed (see log)")
        finally:
            # Free this check's Tk windows now, on the main thread. Left to chance, the garbage collector can run
            # in a worker thread (the microphone thread) and Tcl aborts: "async handler deleted by the wrong thread".
            gc.collect()
        return fn

    return wrap


@check("import all modules")
def _imports():
    import bangla_voice.app  # noqa: F401
    import bangla_voice.autostart  # noqa: F401
    import bangla_voice.donate  # noqa: F401
    import bangla_voice.google_speech  # noqa: F401
    import bangla_voice.settings_window  # noqa: F401
    import bangla_voice.translator  # noqa: F401
    import bangla_voice.tray  # noqa: F401
    import bangla_voice.ui_kit  # noqa: F401


@check("struct sizes match the Win32 ABI")
def _structs():
    import ctypes

    from bangla_voice import winapi

    expected = 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28
    assert ctypes.sizeof(winapi.INPUT) == expected, ctypes.sizeof(winapi.INPUT)


class _Event:
    def __init__(self, x: int, y: int, widget, inside: tuple[int, int] = (0, 0)) -> None:
        self.x_root, self.y_root, self.widget = x, y, widget
        self.x, self.y = inside  # inside the widget


# Defined before the checks: @check runs each test as soon as it is defined.
def _click(panel, name: str, on_row: bool | None = None) -> None:
    """A press and release without moving on the button ``name``: a click, the way the panel sees it."""
    if on_row is None:
        on_row = panel.expanded and name in panel._spots[panel.drawer]
    canvas = panel.drawer if on_row else panel.bar
    left, top, width, height = panel._spots[canvas][name]
    middle = (left + width // 2, top + height // 2)
    panel._last_click = (None, 0.0)  # these clicks come one after the other, not as double clicks
    panel._on_press(_Event(500, 500, canvas, middle))
    panel._on_release(_Event(500, 500, canvas, middle))


def _hex_near(rgb, color: str, tolerance: int = 10) -> bool:
    """Tk's ``image get`` gives "r g b" or (r, g, b); is it close to ``#rrggbb``?"""
    have = [int(v) for v in (rgb.split() if isinstance(rgb, str) else rgb)][:3]
    want = [int(color[i : i + 2], 16) for i in (1, 3, 5)]
    return all(abs(a - b) <= tolerance for a, b in zip(have, want, strict=True))


def _orange_in_icon(hwnd: int, large: bool) -> tuple[int, int]:
    """How many pixels of the icon that Windows keeps for this window have the microphone's orange, of how many?"""
    import ctypes
    import struct
    from ctypes import wintypes

    from bangla_voice.panel_layout import MIC_COLOR

    user32, gdi32, size = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32"), 32 if large else 16
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.SendMessageW.restype = ctypes.c_void_p
    user32.DrawIconEx.argtypes = [
        *(wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.HICON, ctypes.c_int, ctypes.c_int),
        *(wintypes.UINT, wintypes.HBRUSH, wintypes.UINT),
    ]
    gdi32.CreateCompatibleDC.argtypes, gdi32.CreateCompatibleDC.restype = [wintypes.HDC], wintypes.HDC
    gdi32.CreateDIBSection.argtypes = [
        *(wintypes.HDC, ctypes.c_char_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE),
        wintypes.DWORD,
    ]
    gdi32.CreateDIBSection.restype = wintypes.HBITMAP
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    icon = user32.SendMessageW(hwnd, 0x7F, int(large), 0)  # WM_GETICON
    assert icon, "the window has no icon at all"
    dc, bits = gdi32.CreateCompatibleDC(None), ctypes.c_void_p()
    header = struct.pack("<IiiHHIIiiII", 40, size, -size, 1, 32, 0, 0, 0, 0, 0, 0)
    gdi32.SelectObject(dc, gdi32.CreateDIBSection(dc, header, 0, ctypes.byref(bits), None, 0))
    assert user32.DrawIconEx(dc, 0, 0, icon, size, size, 0, None, 3), "the icon cannot be drawn"
    gdi32.GdiFlush()
    data = ctypes.string_at(bits, size * size * 4)  # blue, green, red, alpha
    colors = [(data[i + 2], data[i + 1], data[i]) for i in range(0, len(data), 4)]
    return sum(_hex_near(color, MIC_COLOR, 14) for color in colors), size * size


@check("floating panel: small, bottom-right, draggable, all states draw, words fit")
def _panel():
    import tkinter as tk

    from bangla_voice import panel as panel_mod
    from bangla_voice import panel_art, winapi
    from bangla_voice import panel_layout as layout
    from bangla_voice.panel import Panel

    winapi.set_dpi_aware()
    print(f"      light theme: {winapi.apps_use_light_theme()}")
    print(f"      icon font: {panel_art.icon_font_path(__import__('os').environ.get('WINDIR'))}")
    root = tk.Tk()
    calls = []
    panel = Panel(
        root,
        on_mic=lambda: calls.append("mic"),
        on_close=lambda: calls.append("close"),
        on_moved=lambda x, y: calls.append(("moved", x, y)),
        on_translate=lambda on: calls.append(("translate", on)),
        on_settings=lambda: calls.append("settings"),
        on_help=lambda: calls.append("help"),
        on_drawer=lambda expanded: calls.append(("drawer", expanded)),
    )
    assert panel._hwnd, "no native window handle"
    panel.show()
    for state in ("opening", "listening", "hearing", "processing", "idle"):
        panel.set_state(state)
        panel.set_level(0.6)
        for _ in range(5):
            root.update()
            time.sleep(0.06)
    assert panel._anim_job is None, "the waiting panel still runs the animation timer (CPU)"

    # Every word (states and error words) fits between the mic and ✕, with and without "EN" (T1.11).
    from bangla_voice import engine

    errors = [
        layout.split_error(m)[0] for m in (engine.MIC_ERROR, engine.NET_ERROR, engine.MIC_BUSY, engine.TRANSLATE_ERROR)
    ]
    errors += [layout.UNCLEAR_WORD, layout.NOISY_WORD]  # T1.19, T1.27
    for badge in (False, True):
        panel.set_badge(badge)
        root.update()
        for word in [*layout.TITLES.values(), *errors]:
            panel.flash(word)
            font = panel._title_font(word)
            width, room = font.measure(word), panel.title_room()
            print(f"      badge={badge} {word!r}: {width}px of {room}px at size {font.cget('size')}")
            assert width <= room, f"{word!r} does not fit: {width} > {room}"
    panel._end_flash()
    panel.set_badge(False)
    panel.set_state("listening")
    root.update()

    # T1.17: one line. The word ends before ›, then ✕ on the far right with a gap between them (T1.21).
    spots = panel._spots[panel.bar]
    print(f"      bar: {spots}")
    assert spots["mic"][0] < spots["word"][0] < spots["arrow"][0] < spots["close"][0]
    assert panel.bar.winfo_width() == panel._px(layout.WIDTH) and panel.bar.winfo_ismapped()
    drawn = [panel.bar.itemcget(i, "text") for i in panel.bar.find_all() if panel.bar.type(i) == "text"]
    assert drawn == ["শুনছি…", panel._glyph(panel_mod.RIGHT_GLYPH), panel._glyph(panel_mod.CLOSE_GLYPH)], drawn
    # The mic is orange (owner, T1.17): look at a pixel inside the circle, above the microphone glyph.
    image, size = str(panel.mic_picture), panel._px(layout.MIC_SIZE)
    pixel = root.tk.call(image, "get", size // 2, int(size / 2 - panel_art.CIRCLE * size * 0.8))
    print(f"      mic pixel {pixel}, want {layout.MIC_COLOR}")
    assert _hex_near(pixel, layout.MIC_COLOR), pixel
    # T1.26: see-through glass, but solid when Windows' "Transparency effects" are off.
    print(f"      transparency effects: {winapi.transparency_effects()}, alpha {winapi.window_alpha(panel._hwnd):.3f}")
    real_effects = winapi.transparency_effects
    for effects, want in ((False, 1.0), (True, layout.GLASS_ALPHA)):
        winapi.transparency_effects = lambda effects=effects: effects
        panel.show()  # read each time the panel opens
        assert abs(winapi.window_alpha(panel._hwnd) - want) < 0.01, (effects, winapi.window_alpha(panel._hwnd))
    winapi.transparency_effects = real_effects

    left, top, right, bottom = winapi.window_rect(panel._hwnd)
    print(f"      panel at {left},{top} size {right - left}x{bottom - top}, scale {panel.scale}")
    assert right - left == panel._px(layout.WIDTH) and bottom - top == panel._px(layout.HEIGHT)
    area = winapi.work_area()
    assert right == area[2] - panel._px(layout.MARGIN), (right, area)  # bottom-right corner
    assert bottom == area[3] - panel._px(layout.MARGIN), (bottom, area)

    # Drag 200 px left and 150 px up: the window follows and the spot is reported for saving.
    panel._on_press(_Event(left + 10, top + 10, panel.bar, (100, 28)))
    panel._on_motion(_Event(left - 90, top - 65, panel.bar))
    panel._on_motion(_Event(left - 190, top - 140, panel.bar))
    panel._on_release(_Event(left - 190, top - 140, panel.bar))
    root.update()
    assert calls == [("moved", left - 200, top - 150)], calls
    assert winapi.window_rect(panel._hwnd)[:2] == (left - 200, top - 150)
    assert panel.saved_pos == (left - 200, top - 150)

    # A tiny shake is a click on the mic or ✕; neither moves the panel.
    calls.clear()
    panel._on_press(_Event(500, 500, panel.bar, (panel._px(20), panel._px(28))))
    panel._on_release(_Event(502, 501, panel.bar, (panel._px(22), panel._px(29))))
    _click(panel, "close")
    panel._set_hover("close")
    panel.hide()
    assert panel._hover is None, "✕ would still be lit when the panel comes back"
    panel.show()
    panel._on_press(_Event(500, 500, panel.bar, (panel._px(100), panel._px(28))))  # on the word: nothing to click
    panel._on_release(_Event(500, 500, panel.bar, (panel._px(100), panel._px(28))))
    assert calls == ["mic", "close"], calls

    # Saved spot no longer on any screen (monitor unplugged): back to the corner.
    panel.hide()
    panel.saved_pos = (-60000, -60000)
    panel.show()
    root.update()
    assert winapi.window_rect(panel._hwnd)[2:] == (right, bottom)

    panel.flash("নেট নেই", ms=200)
    root.update()
    assert panel.title_text() == "নেট নেই"
    deadline = time.monotonic() + 3
    while panel.title_text() == "নেট নেই" and time.monotonic() < deadline:
        root.update()
        time.sleep(0.05)
    assert panel.title_text() == layout.TITLES["listening"], "the error word never went away"

    # T1.16: the › arrow opens one row above the bar; the bar itself does not move; the arrow shows ‹.
    calls.clear()
    drawer = panel._px(layout.DRAWER_HEIGHT)
    _click(panel, "arrow")
    root.update()
    assert calls == [("drawer", True)] and panel.expanded, calls
    opened = winapi.window_rect(panel._hwnd)
    print(f"      row open: {opened}, bar was {(left, top, right, bottom)}")
    assert opened == (left, top - drawer, right, bottom), opened

    def words(canvas) -> list[str]:
        return [canvas.itemcget(i, "text") for i in canvas.find_all() if canvas.type(i) == "text"]

    glyph = panel._glyph
    assert words(panel.bar)[1:] == [glyph(panel_mod.LEFT_GLYPH)], "the open row should show ‹, and no ✕ on the bar"
    # T1.26: only the ⚙ sign, not the word "সেটিংস". T1.21: ✕ at the row's top-right corner.
    in_row = [layout.OUTPUT_BANGLA, layout.SWAP, layout.OUTPUT_ENGLISH]
    in_row += [glyph(g) for g in (panel_mod.GEAR_GLYPH, panel_mod.HELP_GLYPH, panel_mod.CLOSE_GLYPH)]
    print(f"      row: {panel._spots[panel.drawer]}")
    assert words(panel.drawer) == in_row, words(panel.drawer)
    assert panel.drawer.winfo_rooty() < panel.bar.winfo_rooty(), "the row is not above the bar"
    # The empty place on the bar where ✕ was does nothing.
    left_close = layout.bar_spots(panel._px)["close"]
    panel._on_press(_Event(500, 500, panel.bar, (left_close[0] + 5, left_close[1] + 5)))
    panel._on_release(_Event(500, 500, panel.bar, (left_close[0] + 5, left_close[1] + 5)))
    assert calls == [("drawer", True)], calls

    # The mouse on ⚙ for half a second: a small "সেটিংস", which goes away again and never takes the focus.
    left_gear, top_gear, *_ = panel._spots[panel.drawer]["settings"]
    before = winapi.foreground_window()
    panel._on_hover(_Event(0, 0, panel.drawer, (left_gear + 5, top_gear + 5)))
    deadline = time.monotonic() + 3
    while panel.tooltip.top is None and time.monotonic() < deadline:
        root.update()
        time.sleep(0.05)
    from bangla_voice import ui_kit

    assert panel.tooltip.top is not None and ui_kit.texts(panel.tooltip.top) == [layout.SETTINGS_WORD]
    root.update()
    tip = winapi.window_rect(int(panel.tooltip.top.wm_frame(), 16))
    print(f"      tooltip at {tip}")
    assert tip[3] <= opened[1] + panel._px(10) and tip[0] >= opened[0] - 60, tip
    assert winapi.foreground_window() == before, "the tooltip took the keyboard focus"
    panel._on_hover(_Event(0, 0, panel.drawer, (panel._px(150), panel._px(20))))
    assert panel.tooltip.top is None, "the tooltip stayed"

    # T1.18: "বাং ⇄ EN" is one button. A click turns translation on (orange), the next click off.
    _click(panel, "switch")
    root.update()
    assert panel.translation_on and panel.switch_fill == layout.MIC_COLOR, panel.switch_fill
    # T1.21: it is a rounded pill: the corner pixel shows the panel, the middle of the top edge is orange.
    pill, pill_w = str(panel.switch_picture), panel.switch_width
    corner, middle = root.tk.call(pill, "get", 0, 0), root.tk.call(pill, "get", pill_w // 2, 1)
    print(f"      pill corner {corner}, middle {middle}, panel {panel._palette.bg}")
    assert _hex_near(middle, layout.MIC_COLOR, 16), f"the pill is not orange: {middle}"
    assert _hex_near(corner, panel._palette.bg, 20), f"the pill has square corners: {corner}"
    for name in ("switch", "switch", "switch", "settings", "help"):
        _click(panel, name)
    root.update()
    expected = [("translate", on) for on in (True, False, True, False)] + ["settings", "help"]
    assert calls[1:] == expected, calls
    assert not panel.translation_on and panel.switch_fill != layout.MIC_COLOR
    _click(panel, "close")  # ✕ at the top works like ✕ on the bar
    assert calls[-1] == "close", calls
    panel.set_translation(False, available=False)  # English spoken: greyed out, a click does nothing
    calls.clear()
    _click(panel, "switch")
    root.update()
    assert calls == [] and not panel.translation_on, calls
    _click(panel, "arrow")  # closes again: back to exactly the bar
    root.update()
    assert not panel.expanded and winapi.window_rect(panel._hwnd) == (left, top, right, bottom)
    assert "close" in panel._spots[panel.bar] and not panel.drawer.winfo_ismapped(), "✕ did not come back"

    # T1.34 (fix log #13): the finger slides a few pixels while it presses: › still opens at the first click, and the
    # panel stays where it is. A double click opens the row, too, instead of opening and closing it.
    calls.clear()
    x, y, width, height = panel._spots[panel.bar]["arrow"]
    slide = panel._px(8)
    panel._last_click = (None, 0.0)
    panel._on_press(_Event(500, 500, panel.bar, (x + width // 2, y + height // 2)))
    panel._on_motion(_Event(500 + slide, 500 - slide, panel.bar, (x + width // 2 + slide, y + height // 2 - slide)))
    panel._on_release(_Event(500 + slide, 500 - slide, panel.bar, (x + width // 2 + slide, y + height // 2 - slide)))
    root.update()
    assert calls == [("drawer", True)] and panel.expanded, calls
    assert winapi.window_rect(panel._hwnd) == opened, "the panel moved"
    panel._on_press(_Event(500, 500, panel.bar, (x + 3, 2)))  # the second half of a double click, near the bar's edge
    panel._on_release(_Event(500, 500, panel.bar, (x + 3, 2)))
    assert panel.expanded and calls == [("drawer", True)], calls
    _click(panel, "arrow")  # a new click closes it
    root.update()
    assert not panel.expanded and calls == [("drawer", True), ("drawer", False)], calls

    # Near the top of the screen the row opens below the bar instead (never off-screen).
    area = winapi.work_area()
    panel.hide()
    panel.saved_pos = (area[0] + 100, area[1] + 5)
    panel.set_expanded(True)
    panel.show()
    root.update()
    below = winapi.window_rect(panel._hwnd)
    print(f"      row open near the top: {below}")
    assert below[1] == area[1] + 5 and below[3] - below[1] == panel._px(layout.HEIGHT) + drawer, below
    # Opened below, the row's top-right corner is the bar's, so ✕ stays on the bar (owner, T1.21).
    assert "close" in panel._spots[panel.bar] and "close" not in panel._spots[panel.drawer], "✕ moved into the row"
    panel.set_expanded(False)

    # T1.48 (fix log #16): on a second screen that begins lower than the main one, the row looked at the main one and
    # opened above the edge of the glass. And a panel that waits on a screen that is gone comes back with Ctrl + Alt.
    assert winapi.work_area((area[0] + 50, area[1] + 50)) == area, "the main screen's own area is not found"
    real_area, real_on_screen = winapi.work_area, winapi.point_on_screen
    second = (area[2], area[1] + 300, area[2] + 1000, area[3] + 300)
    winapi.work_area = lambda point=None: second if point is not None and point[0] >= area[2] else area
    winapi.point_on_screen = lambda x, y: True
    panel.hide()
    panel.saved_pos = (second[0] + 100, second[1] + 5)
    panel.show()
    panel.set_expanded(True)
    assert not panel._above, "the row opened above the second screen"
    panel.set_expanded(False)
    root.update()
    winapi.work_area, winapi.point_on_screen = real_area, real_on_screen  # the second screen is unplugged
    assert panel.visible
    panel.show("opening")
    root.update()
    assert winapi.window_rect(panel._hwnd)[2:] == (right, bottom), "the panel stayed on a screen that is gone"

    # T1.46: it never hides under the mouse, so it must know where the mouse is.
    for x, y, inside in ((20, 20, True), (20, -60, False), (-60, 20, False)):
        panel.bar.event_generate("<Motion>", warp=True, x=x, y=y)
        root.update()
        time.sleep(0.05)
        assert panel.under_mouse() is inside, (x, y, root.winfo_pointerxy(), winapi.window_rect(panel._hwnd))
    panel.hide()
    assert not panel.under_mouse()
    root.update()
    root.destroy()


def _no_torn_words(shown: list[str], where: str) -> None:
    """T1.44: Tk draws a line of more than 200 bytes in pieces and may cut inside a word."""
    from bangla_voice.look import TK_PIECE

    long = [line for text in shown for line in text.split("\n") if len(line.encode()) > TK_PIECE]
    assert not long, f"{where}: Tk would tear these lines: {long}"


@check("a long text is drawn whole: no vowel sign on a dotted circle (T1.44)")
def _long_text():
    """Real pixels: the last word of a long line must look exactly like the same word alone."""
    import tkinter as tk
    import tkinter.font as tkfont

    from PIL import ImageGrab, ImageOps

    from bangla_voice import about
    from bangla_voice.look import fit_lines
    from bangla_voice.ui_kit import FONT

    root = tk.Tk()
    root.geometry("+20+60")
    root.config(bg="white")
    root.attributes("-topmost", True)
    font = tkfont.Font(root, family=FONT, size=8)
    word = "সার্ভারে"
    end = about.PRIVACY.index(word) + len(word)
    line = about.PRIVACY[:end]  # the line the owner saw broken

    def ink(text: str) -> tuple[int, bytes]:
        """The last word of the last line of ``text``: how wide its ink is, and the picture of it."""
        label = tk.Label(root, text=text, font=font, justify="left", bg="white", fg="black", bd=0, padx=0, pady=0)
        label.pack(anchor="w", padx=(0, 140))  # white next to the last word too, not the desktop
        for _ in range(10):
            root.update()
            time.sleep(0.03)
        lines = text.split("\n")
        before = lines[-1][: -len(word)]
        height = font.metrics("linespace")
        left = label.winfo_rootx() + (font.measure(before) if before else 0)
        top = label.winfo_rooty() + (len(lines) - 1) * height
        picture = ImageGrab.grab(bbox=(left, top, left + 120, top + height)).convert("L")
        label.destroy()
        box = ImageOps.invert(picture).point(lambda value: 255 if value > 60 else 0).getbbox()
        assert box, "nothing was drawn"
        return box[2] - box[0], picture.crop(box).tobytes()

    alone, torn, whole = ink(word), ink(line), ink(fit_lines(line, 5000, font.measure))
    root.destroy()
    print(f"      ink of the word: alone {alone[0]} px, one long line {torn[0]} px, our line breaks {whole[0]} px")
    print("      Tk still tears long lines here:", torn != alone)
    assert whole == alone, "the word is not drawn as it should be"


@check("donate window opens with the number and closes")
def _donate():
    import tkinter as tk

    from bangla_voice.donate import DonateWindow

    root = tk.Tk()
    root.withdraw()
    window = DonateWindow(root)
    window.show("01712345678")
    root.update()
    assert window.top is not None and window.top.winfo_exists()
    window.show("01712345678")  # second open reuses the same window
    root.update()
    window.close()
    root.update()
    root.destroy()


@check("keyboard hook installs and detects Ctrl+Alt, Enter, Esc")
def _hook():
    from bangla_voice import winapi, winhook

    events: queue.Queue = queue.Queue()
    hook = winhook.KeyboardHook(events.put)
    assert hook.start(), "SetWindowsHookExW failed"
    held: set[int] = set()
    real_is_key_down = winapi.is_key_down
    winapi.is_key_down = lambda vk: vk in held  # simulate physical key state
    try:
        held.update({0xA2, 0xA4})
        assert hook._handle(0xA2, 0x1D, True) is False
        assert hook._handle(0xA4, 0x38, True) is False
        assert events.get(timeout=1) == ("hotkey", "chord")
        hook._handle(0xA4, 0x38, False)
        hook._handle(0xA2, 0x1D, False)
        held.clear()

        hook.capture_keys = True
        assert hook._handle(0x0D, 0x1C, True) is True  # Enter swallowed
        assert hook._handle(0x0D, 0x1C, True) is True  # auto-repeat swallowed
        assert hook._handle(0x0D, 0x1C, False) is True
        assert events.get(timeout=1) == ("hotkey", "enter")
        assert hook._handle(0x1B, 0x01, True) is True
        assert events.get(timeout=1) == ("hotkey", "escape")
        hook.capture_keys = False  # Esc ended the session; the finger is still on the key (fix log #15)
        assert hook._handle(0x1B, 0x01, True) is True
        assert hook._handle(0x1B, 0x01, False) is True
        assert hook._handle(0x0D, 0x1C, True) is False  # Enter passes through when idle
        assert events.empty(), list(events.queue)
    finally:
        winapi.is_key_down = real_is_key_down
        hook.stop()


@check("the microphone library uses Windows' ordinary sound system only, never the drivers")
def _no_driver_access():
    import pyaudio

    from bangla_voice import winapi

    print("      microphones now (how many, Windows' choice):", winapi.microphones_now())
    pa = pyaudio.PyAudio()
    try:
        ways = [pa.get_host_api_info_by_index(i)["name"] for i in range(pa.get_host_api_count())]
    finally:
        pa.terminate()
    print("      PortAudio's ways to the microphone:", ways)
    assert ways in ([], ["MME"]), ways  # [] on a machine without any sound device
    subprocess.run([sys.executable, "tools/build_pyaudio.py", "--check"], check=True)  # noqa: S603


@check("the app rests while nothing happens and wakes up at once for an event")
def _rest_and_wake():
    from bangla_voice import app as app_mod

    app_mod.TICK_MS = 60_000  # without the safety net: only the waker may bring the events
    app = app_mod.App()
    app.welcome.show = lambda: None
    waits, drains = [], []
    real_dispatch, real_drain = app._dispatch, app._drain

    def dispatch(event):
        if event[0] == "ping":
            waits.append(time.perf_counter() - event[1])
        else:
            real_dispatch(event)

    def drain():
        drains.append(1)
        real_drain()

    app._dispatch, app._drain = dispatch, drain

    def work():
        time.sleep(1.5)
        drains.clear()
        time.sleep(1.5)
        resting = len(drains)  # nothing happened: nothing ran
        for _ in range(20):
            app.events.put(("ping", time.perf_counter()))
            time.sleep(0.05)
        # A window in front of the user (help) must not stop the events, as Windows' message box did.
        app.events.put(("ui", "help"))
        time.sleep(1)
        app.events.put(("ping", time.perf_counter()))
        time.sleep(0.3)
        result.append((resting, app.help.is_open()))
        app.events.put(("tray", "quit"))

    result: list[tuple] = []
    threading.Thread(target=work, daemon=True).start()
    app.waker.start()
    app.root.after(0, app._tick)
    app.root.after(20_000, app.root.destroy)  # never hang CI
    app.root.mainloop()
    print(f"      drains while resting, help open: {result}; slowest event {max(waits, default=9) * 1000:.0f} ms")
    assert result == [(0, True)], result
    assert len(waits) == 21 and max(waits) < 0.5, waits


@check("session without a usable microphone ends cleanly")
def _engine_no_mic():
    from bangla_voice.engine import MIC_ERROR, VoiceEngine
    from bangla_voice.segmenter import Timing

    events: queue.Queue = queue.Queue()
    engine = VoiceEngine(events.put)
    session = engine.start("bn-BD", Timing(initial_timeout=3.0))
    seen = []
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        try:
            event = events.get(timeout=0.5)
        except queue.Empty:
            continue
        if event[0] == "error":
            assert event[2] == MIC_ERROR, f"unexpected error text: {event[2]!r}"
        if event[0] != "level":
            seen.append(event[:3] if event[0] != "error" else ("error",))
        if event[0] == "done":
            break
    print("      events:", seen)
    assert ("done", session.id) in seen, "session never finished"


def _run_app_until(app, condition, seconds: float = 20) -> None:
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        try:
            while True:
                app._dispatch(app.events.get_nowait())
        except queue.Empty:
            pass
        app.root.update()
        time.sleep(0.05)
    assert condition(), "timed out"


@check("after a session the panel stays, waiting; mic click speaks again; only ✕ hides it")
def _panel_stays():
    from bangla_voice.app import App

    app = App()  # no tray icon or hook thread started; no microphone on CI
    try:
        from bangla_voice import panel_layout

        # T1.24: a new user's first launch shows the welcome window; trying Ctrl + Alt closes it and starts speaking.
        app.welcome.show()
        app.root.update()
        shown = app.welcome.texts()
        print("      welcome shows:", shown[:4])
        _no_torn_words(shown, "welcome")
        assert app.welcome.is_open() and "Ctrl" in shown and "Alt" in shown and "বুঝেছি" in shown, shown
        app._dispatch(("hotkey", "chord"))
        app.root.update()
        assert not app.welcome.is_open(), "Ctrl + Alt did not close the welcome window"
        assert app.session is not None and app.panel.visible and app.hook.capture_keys
        # T1.25: "চালু হচ্ছে…" (grey) until the microphone delivers sound; this CI runner has none.
        assert app.panel.state == "opening", app.panel.state
        assert app.panel.title_text() == panel_layout.TITLES["opening"], app.panel.title_text()
        print("      step: first session started (welcome closed, 'opening')")
        _run_app_until(app, lambda: app.session is None)  # no mic → error word → session over
        assert app.panel.visible, "the panel left the screen when the session ended"
        assert app.panel.state == "idle", app.panel.state
        assert not app.hook.capture_keys, "Enter/Esc still swallowed while waiting"
        print("      after the session:", repr(app.panel.title_text()))

        app._dispatch(("ui", "mic"))  # click on the waiting mic = speak again
        print("      step: mic click started a session")
        assert app.session is not None and app.hook.capture_keys
        app._dispatch(("hotkey", "escape"))  # Esc drops the speech, the panel stays
        assert app.session is None and app.panel.visible and app.panel.state == "idle"

        app._dispatch(("hotkey", "chord"))  # Ctrl+Alt also speaks again
        print("      step: Ctrl+Alt started a session")
        assert app.session is not None
        # T1.19: Google understood nothing in clear speech → "আবার বলুন" on the panel, no notification.
        app._dispatch(("unclear", app.session.id, False))
        assert app.panel.title_text() == panel_layout.UNCLEAR_WORD, app.panel.title_text()
        # T1.27: … and why, when the room is loud, or when voices all around never pause.
        for event in (("unclear", app.session.id, True), ("noisy", app.session.id)):
            app.panel._end_flash()
            app._dispatch(event)
            assert app.panel.title_text() == panel_layout.NOISY_WORD, (event, app.panel.title_text())
        print("      step: say it again")
        app._dispatch(("ui", "close"))  # ✕ cancels and hides
        print("      step: closed")
        assert app.session is None and not app.panel.visible and not app.hook.capture_keys
        app.root.update()

        # T1.16/T1.18: the panel's "বাং ⇄ EN" button changes the setting in one click (Bangla speech only).
        app._dispatch(("ui", "translate", True))
        assert app.settings["translate_en"] and app.panel.translation_on and app.panel.badge_on
        app._dispatch(("ui", "translate", False))
        assert not app.settings["translate_en"] and not app.panel.badge_on
        print("      step: translation switch")

        # ⚙ while waiting: the settings window opens at once, once, with the About section.
        from bangla_voice import about

        app._dispatch(("ui", "settings"))
        app.root.update()
        assert app.settings_window.is_open(), "settings did not open"
        app._dispatch(("ui", "settings"))  # a second click brings the same window forward
        texts = app.settings_window.texts()
        print("      settings shows:", texts[:4], [t for t in texts if "Solution" in t or "ভার্সন" in t])
        _no_torn_words(texts, "settings")
        # T1.24: the shortcut is the very first thing in Settings.
        assert texts[0] == about.SHORTCUT_LABEL and texts[1:4] == ["Ctrl", "+", "Alt"], texts[:4]
        # T1.26: the very last line is "Developed by A&R Solution BD"; the name is the link, no address written.
        assert texts[-2].strip() == about.DEVELOPED_BY and texts[-1] == about.COMPANY, texts[-2:]
        assert not any("arsolutionbd.com" in t for t in texts), "the address is written out"
        import webbrowser

        opened, real_open = [], webbrowser.open
        webbrowser.open = opened.append
        app.settings_window.website_link.event_generate("<Button-1>")
        app.root.update()
        webbrowser.open = real_open
        assert opened == [about.WEBSITE_URL], opened
        assert app.settings_window.donate_card is None, "Donate is shown without a bKash number"
        assert sum(1 for w in app.root.winfo_children() if w.winfo_class() == "Toplevel") == 1
        # The whole window is on the screen, however small it is; the bottom line is always visible.
        from bangla_voice import winapi

        window = app.settings_window
        rect, area = winapi.window_rect(int(window.top.wm_frame(), 16)), winapi.work_area()
        print(f"      settings at {rect} on {area}; cards {window.scroller.height()}px")
        assert rect[1] >= area[1] and rect[3] <= area[3], (rect, area)

        # T1.48: our microphone in the title bar and on the taskbar, not Tk's feather.
        for large in (False, True):
            orange, whole = _orange_in_icon(int(window.top.wm_frame(), 16), large)
            print(f"      the window's {'large' if large else 'small'} icon: {orange} of {whole} pixels are orange")
            assert orange > whole * 0.25, "the window does not carry our icon"

        # Switches and side-by-side buttons ask for the same changes as the tray menu, and show the result.
        import tkinter as tk

        def press(widget, x: int = 5) -> None:
            widget.event_generate("<Button-1>", x=x, y=5)
            _run_app_until(app, app.events.empty)

        digits = app.settings["bangla_digits"]
        press(window.switches["bangla_digits"])
        assert app.settings["bangla_digits"] is not digits and window.switches["bangla_digits"].is_on is not digits
        press(window.switches["bangla_digits"])
        assert app.settings["bangla_digits"] is digits
        language = window.segments["language"]
        press(language, x=language.winfo_width() - 8)
        assert app.settings["language"] == "en-US" and language.chosen == "en-US"
        assert not window.switches["translate_en"].enabled, "translation offered for English speech"
        press(window.switches["translate_en"])
        assert not app.settings["translate_en"]
        press(language, x=8)
        assert app.settings["language"] == "bn-BD" and window.switches["translate_en"].enabled
        window.switches["bangla_digits"].focus_force()  # the keyboard works too
        window.switches["bangla_digits"].event_generate("<space>")
        _run_app_until(app, app.events.empty)
        assert app.settings["bangla_digits"] is not digits
        press(window.switches["bangla_digits"])
        assert isinstance(window.top, tk.Toplevel)
        print("      step: switches and buttons")

        # T1.27: the microphone test. This runner has no microphone: it must say so and end, not hang.
        from bangla_voice import mic_test

        press(window.test_button)
        assert window.testing or window.test_words.cget("text").split() == mic_test.TEXTS[mic_test.SILENT].split()
        _run_app_until(app, lambda: not window.testing)
        said = window.test_words.cget("text")
        print("      microphone test says:", said)
        assert said.split() in [text.split() for text in mic_test.TEXTS.values()]
        for verdict in mic_test.TEXTS:
            window.test_ended(verdict)
            _no_torn_words(window.texts(), f"microphone test, {verdict}")
        app._dispatch(("mic", "choose", "Headset (USB)"))
        assert app.settings["microphone"] == "Headset (USB)" == window.mic_name.cget("text")
        app._dispatch(("mic", "choose", ""))
        assert window.mic_name.cget("text") == mic_test.WINDOWS_CHOICE
        window._toggle_test()  # closing the window during a test stops it
        _run_app_until(app, lambda: window.testing)
        window.close()
        _run_app_until(app, lambda: app.engine._test_stop.is_set())
        print("      step: microphone test")
        app.settings_window.close()

        # T1.22: news of a newer version (from the owner's website): told once in the tray, a link in Settings.
        from bangla_voice import updates

        told = []
        app.tray.notify = lambda message, title=None: told.append(message)
        news = updates.Update("99.0.0", "https://arsolutionbd.com/baklipi/", "", None)
        app._dispatch(("update", "ok", news))
        app._dispatch(("update", "ok", news))  # the next day's check finds the same version: no second note
        assert len(told) == 1 and "99.0.0" in told[0], told
        app._dispatch(("ui", "settings"))
        app.root.update()
        window = app.settings_window
        assert updates.state_text("news", "99.0.0") in window.texts(), "Settings does not show the new version"
        assert window.download_link.winfo_ismapped()

        # T1.40: "এখনই দেখুন" asks at once and says what happened; the app never installs while a window is open or the
        # user speaks, only in a quiet moment; and then it ends to make room for the new version.
        from bangla_voice import self_update

        asked, nothing_new = [], json.dumps({"version": "1.0.0", "url": updates.UPDATE_URL})
        real_fetch, updates.fetch = updates.fetch, lambda url: asked.append(url) or nothing_new
        try:
            window.update_button.event_generate("<Button-1>", x=5, y=5)
            _run_app_until(app, lambda: updates.state_text("newest") in window.texts())
            assert asked == [updates.UPDATE_URL] and not window.download_link.winfo_ismapped()
            updates.fetch = lambda url: 1 / 0
            window.update_button.event_generate("<Button-1>", x=5, y=5)
            _run_app_until(app, lambda: updates.state_text("offline") in window.texts())
        finally:
            updates.fetch = real_fetch
        app._dispatch(("update", "progress", ("99.0.0", 40)))
        assert updates.state_text("getting", "99.0.0", 40) in window.texts()
        app.quit, real_quit, ended = (lambda: ended.append(1)), app.quit, []
        ready = self_update.Ready("99.0.0", pathlib.Path("Baklipi-99.0.0.exe"), "0" * 64)
        app._last_speech = float("-inf")
        app._dispatch(("update", "ready", ready))
        app._tick()
        assert not ended, "the app ended for an update while Settings was open"
        window.close()
        app._start_session()
        app._tick()
        assert not ended, "the app ended for an update while the user spoke"
        app._cancel()
        app._tick()
        assert not ended, "the app ended for an update right after the user spoke"
        app._last_speech = float("-inf")
        app._tick()
        assert ended and app.next_version == (ready, app.panel.visible), (ended, app.next_version)
        app.quit, app.next_version = real_quit, None
        print("      step: a new version waits for a quiet moment")
        for key in ("update_version", "update_page", "update_notified", "update_failed"):  # leave no traces here
            app.settings[key] = ""
        __import__("bangla_voice.settings").settings.save(app.settings)
        print("      step: update news told once, shown in Settings")

        # T1.35: "?" opens our own window, in the colours of Settings. Ctrl + Alt works while it is open: it closes
        # and the user speaks (until 1.5.0 Windows' message box kept the shortcut dead).
        app._dispatch(("ui", "help"))
        app.root.update()
        shown = app.help.texts()
        print("      help shows:", shown[:3], "…", shown[-2:])
        _no_torn_words(shown, "help")
        assert app.help.is_open() and shown[0] == about.HELP_HEADING and about.CLOSE_WORD in shown, shown
        rect = winapi.window_rect(int(app.help.top.wm_frame(), 16))
        print(f"      help at {rect} on {area}")
        assert rect[1] >= area[1] and rect[3] <= area[3], (rect, area)
        app._dispatch(("tray", "help", None))  # from the tray: the same window
        assert sum(1 for w in app.root.winfo_children() if w.winfo_class() == "Toplevel") == 1
        app.help.top.event_generate("<Escape>")
        app.root.update()
        assert not app.help.is_open(), "Esc did not close the help window"
        app._dispatch(("ui", "help"))
        app.root.update()
        app._dispatch(("hotkey", "chord"))
        assert not app.help.is_open() and app.session is not None, "Ctrl + Alt did not work with the help open"
        _run_app_until(app, lambda: app.session is None)
        print("      step: help window")

        # ⚙ while speaking: finish first (focus stays in the user's app), open when the session ends.
        app._start_session()
        app._dispatch(("ui", "settings"))
        assert not app.settings_window.is_open() and app.pending_window == "settings"
        _run_app_until(app, lambda: app.session is None and app.settings_window.is_open())
        print("      step: settings opened after the session")
        app.settings_window.close()
        app.root.update()
    finally:
        app.quit()
        print("      step: app quit")


@check("with the switch on, the panel hides when speaking is over; Ctrl + Alt brings it back (T1.46)")
def _panel_hides():
    from bangla_voice import app as app_mod
    from bangla_voice import engine, panel_layout, settings, settings_window

    app_mod.TICK_MS, tick = 500, app_mod.TICK_MS
    app = app_mod.App()
    before = dict(app.settings)
    mouse = [False]
    app.panel.under_mouse = lambda: mouse[0]  # wherever this machine's mouse happens to be
    app.tray.notify = lambda message, title=None: None
    app.root.after(0, app._tick)
    try:
        # The switch in Settings: on, a panel that only waits goes at once; off, nothing moves.
        app.settings["hide_when_done"] = False
        app.panel.show("idle")
        app._dispatch(("ui", "settings"))
        app.root.update()
        window = app.settings_window
        assert settings_window.HIDE_TITLE in window.texts() and not window.switches["hide_when_done"].is_on
        window.switches["hide_when_done"].event_generate("<Button-1>", x=5, y=5)
        _run_app_until(app, app.events.empty)
        assert app.settings["hide_when_done"] and window.switches["hide_when_done"].is_on
        assert not app.panel.visible, "the waiting panel stayed"
        window.close()
        print("      step: switched on, the waiting panel went")

        # No microphone on this machine: "মাইক নেই" is read first, then the panel goes.
        app._dispatch(("hotkey", "chord"))
        assert app.panel.visible, "Ctrl + Alt did not bring the panel back"
        _run_app_until(app, lambda: app.session is None)
        assert app.panel.visible and app.panel.flash_left() > 0, "nobody could read the error word"
        ended = time.monotonic()
        _run_app_until(app, lambda: not app.panel.visible, seconds=6)
        print(f"      step: hidden {time.monotonic() - ended:.1f} s after the error")

        real_start = app.engine.start

        def start(language, timing, **_more):  # a session without a microphone; the test says how it goes
            app.engine.session = engine.Session(language, timing)
            return app.engine.session

        app.engine.start = start

        def speak(ended: str) -> None:
            app._dispatch(("hotkey", "chord"))
            sid = app.session.id
            assert app.panel.visible and app.panel.state == "opening"
            app._dispatch(("state", sid, "listening"))
            app._dispatch(("capture_end", sid, ended))
            app._dispatch(("done", sid))
            _run_app_until(app, lambda: app.session is None)

        speak("timeout")  # four seconds of silence: at once
        assert not app.panel.visible and not app.hook.capture_keys and app.panel._anim_job is None
        speak("finish")  # Enter: a moment later
        assert app.panel.visible
        speak("finish")  # speaking again within that moment: nothing hides
        ended = time.monotonic()
        _run_app_until(app, lambda: not app.panel.visible, seconds=4)
        waited = time.monotonic() - ended
        print(f"      step: hidden {waited:.1f} s after Enter")
        assert waited >= panel_layout.HIDE_AFTER_ENTER - 0.1
        mouse[0] = True
        speak("timeout")
        until = time.monotonic() + 1.5
        _run_app_until(app, lambda: time.monotonic() > until)
        assert app.panel.visible, "the panel hid under the mouse"
        mouse[0] = False
        _run_app_until(app, lambda: not app.panel.visible, seconds=3)
        app._dispatch(("hotkey", "chord"))
        app._dispatch(("hotkey", "escape"))  # Esc: at once
        assert app.session is None and not app.panel.visible and not app.hook.capture_keys

        app._dispatch(("tray", "toggle", "hide_when_done"))  # off again: the panel stays, as before
        speak("timeout")
        until = time.monotonic() + 1.5
        _run_app_until(app, lambda: time.monotonic() > until)
        assert app.panel.visible and app.panel.state == "idle", "the panel hid although the switch is off"
        app.engine.start = real_start
        print("      step: switched off, the panel stays")
    finally:
        app_mod.TICK_MS = tick
        app.settings.update(before)  # leave no traces here
        settings.save(app.settings)
        app.quit()


def _type_into_entry(mode: str) -> str:
    """Insert Bangla into a real text box, the way the app does: from another thread.

    The app's typist thread inserts while the target app keeps running. Calling insert_text on
    this Tk thread would freeze the text box until the clipboard was already restored.
    """
    import tkinter as tk

    import pyperclip

    from bangla_voice.inserter import insert_text

    pyperclip.copy("previous clipboard")  # must come back after a paste
    root = tk.Tk()
    root.attributes("-topmost", True)
    entry = tk.Entry(root, font=("Nirmala UI", 14), width=40)
    entry.pack(padx=20, pady=20)
    root.update()
    root.focus_force()
    entry.focus_force()
    for _ in range(10):
        root.update()
        time.sleep(0.05)
    worker = threading.Thread(target=insert_text, args=("আমি বাংলায় লিখছি। ",), kwargs={"mode": mode})
    worker.start()
    deadline = time.monotonic() + 10
    while worker.is_alive() and time.monotonic() < deadline:
        root.update()
        time.sleep(0.02)
    for _ in range(10):
        root.update()
        time.sleep(0.05)
    value = entry.get()
    root.destroy()
    restored = pyperclip.paste()
    if mode == "paste":
        from bangla_voice import winapi

        assert winapi.clipboard_is_private(), "the restored text would be added to Win + V again"
    assert restored == "previous clipboard", f"clipboard not restored: {restored!r}"
    return value


@check("dictated text goes on the clipboard without Win + V keeping it")
def _private_clipboard():
    import pyperclip

    from bangla_voice import winapi

    pyperclip.copy("an ordinary copy")
    assert not winapi.clipboard_is_private()
    text = "গোপন কথা\r\nদ্বিতীয় লাইন"
    for attempt in range(5):  # another program may hold the clipboard for a moment
        try:
            winapi.set_private_clipboard(text)
            break
        except winapi.ClipboardBusy:
            assert attempt < 4, "the clipboard stayed busy"
            time.sleep(0.2)
    assert winapi.clipboard_is_private(), "the text is not marked as private"
    assert pyperclip.paste() == text, repr(pyperclip.paste())


@check("the speech model loads on Windows and hears no voice in silence or noise")
def _speech_model():
    import random
    from array import array

    from bangla_voice.engine import _DETECTOR, warm_up

    warm_up()
    deadline = time.monotonic() + 20
    while _DETECTOR._model is None and time.monotonic() < deadline:
        time.sleep(0.05)
    assert _DETECTOR._model is not None, "the speech model did not load"
    voice, dice = _DETECTOR.listener(), random.Random(1)  # noqa: S311
    began, heard = time.perf_counter(), []
    for i in range(100):
        loud = 3000 if i % 2 else 0
        heard.append(voice(array("h", (dice.randint(-loud, loud) for _ in range(512))).tobytes()))
    print(f"      highest chance of a voice {max(heard):.3f}, {(time.perf_counter() - began) * 10:.2f} ms per chunk")
    assert max(heard) < 0.25, max(heard)


@check("clipboard formats are detected (plain text vs formatted)", fatal=False)
def _clipboard_state():
    import pyperclip

    from bangla_voice import winapi
    from bangla_voice.inserter import must_type

    pyperclip.copy("plain text")
    state = winapi.clipboard_state()
    print("      plain text clipboard:", state)
    assert state[1] and not state[2], state
    assert not must_type("paste", state)


@check("paste Bangla into a text box", fatal=False)
def _paste():
    value = _type_into_entry("paste")
    assert value == "আমি বাংলায় লিখছি। ", repr(value)


@check("type Bangla (Unicode keystrokes) into a text box", fatal=False)
def _type():
    value = _type_into_entry("type")
    assert value == "আমি বাংলায় লিখছি। ", repr(value)


if failures:
    sys.exit(f"{len(failures)} smoke test(s) failed: {failures}")
print("All fatal smoke tests passed.")
