"""Smoke test of the Windows-only parts, run by CI on GitHub's windows-latest runner.

Fatal checks: modules import, the panel window works (small, bottom-right, can be
dragged, comes back to the corner when its saved spot is off-screen, every word fits),
the donate window opens, the keyboard hook installs and recognises Ctrl+Alt / Enter,
a session without a usable microphone ends cleanly instead of hanging, after a
session the panel stays on screen, waiting, with Enter/Esc released (T1.14), the
› row (বাং ⇄ EN, ⚙, ?) and the settings window with the About section work (T1.16, T1.18),
and the bar is one line with an orange mic, › and ✕ side by side (T1.17).
Non-fatal (warning): clipboard and typing Bangla into a real text box, which need
an interactive desktop that CI runners may not fully provide.
"""

from __future__ import annotations

import faulthandler
import gc
import queue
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


@check("struct sizes match the Win32 ABI")
def _structs():
    import ctypes

    from bangla_voice import winapi

    expected = 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28
    assert ctypes.sizeof(winapi.INPUT) == expected, ctypes.sizeof(winapi.INPUT)


class _Event:
    def __init__(self, x: int, y: int, widget) -> None:
        self.x_root, self.y_root, self.widget = x, y, widget


# Defined before the checks: @check runs each test as soon as it is defined.
def _click(panel, widget) -> None:
    """A press and release without moving: a click, the way the panel sees it."""
    panel._on_press(_Event(500, 500, widget))
    panel._on_release(_Event(500, 500, widget))


def _hex_near(rgb, color: str, tolerance: int = 10) -> bool:
    """Tk's ``image get`` gives "r g b" or (r, g, b); is it close to ``#rrggbb``?"""
    have = [int(v) for v in (rgb.split() if isinstance(rgb, str) else rgb)][:3]
    want = [int(color[i : i + 2], 16) for i in (1, 3, 5)]
    return all(abs(a - b) <= tolerance for a, b in zip(have, want, strict=True))


@check("floating panel: small, bottom-right, draggable, all states draw, words fit")
def _panel():
    import tkinter as tk
    import tkinter.font as tkfont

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
    for state in ("listening", "hearing", "processing", "idle"):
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
    errors.append(layout.UNCLEAR_WORD)  # T1.19
    for badge in (False, True):
        panel.set_badge(badge)
        root.update()
        for word in [*layout.TITLES.values(), *errors]:
            panel.flash(word)
            font = tkfont.nametofont(panel.title.cget("font"))
            width, room = font.measure(word), panel.title_room()
            print(f"      badge={badge} {word!r}: {width}px of {room}px at size {font.cget('size')}")
            assert width <= room, f"{word!r} does not fit: {width} > {room}"
    panel._end_flash()
    panel.set_badge(False)
    panel.set_state("listening")
    root.update()

    # T1.17: one line. › and ✕ side by side at the same height, ✕ on the far right, a gap between them.
    arrow_x, close_x = panel.arrow.winfo_rootx(), panel.close.winfo_rootx()
    print(
        f"      mic x={panel.mic.winfo_rootx()}, word x={panel.title.winfo_rootx()}, › x={arrow_x}, ✕ x={close_x}, "
        f"› y={panel.arrow.winfo_rooty()} h={panel.arrow.winfo_height()}, ✕ y={panel.close.winfo_rooty()}"
    )
    assert panel.mic.winfo_rootx() < panel.title.winfo_rootx() < arrow_x < close_x
    assert panel.arrow.winfo_rooty() == panel.close.winfo_rooty(), "› and ✕ are not on one line"
    assert panel.arrow.winfo_height() == panel.close.winfo_height()
    assert close_x - (arrow_x + panel.arrow.winfo_width()) >= panel._px(2), "no gap between › and ✕"
    assert panel.arrow.cget("text") == panel._glyph(panel_mod.RIGHT_GLYPH)
    # The mic is orange (owner, T1.17): look at a pixel inside the circle, above the microphone glyph.
    image, size = panel.mic.cget("image"), panel._px(layout.MIC_SIZE)
    pixel = root.tk.call(image, "get", size // 2, int(size / 2 - panel_art.CIRCLE * size * 0.8))
    print(f"      mic pixel {pixel}, want {layout.MIC_COLOR}")
    assert _hex_near(pixel, layout.MIC_COLOR), pixel

    left, top, right, bottom = winapi.window_rect(panel._hwnd)
    print(f"      panel at {left},{top} size {right - left}x{bottom - top}, scale {panel.scale}")
    assert right - left == panel._px(layout.WIDTH) and bottom - top == panel._px(layout.HEIGHT)
    area = winapi.work_area()
    assert right == area[2] - panel._px(layout.MARGIN), (right, area)  # bottom-right corner
    assert bottom == area[3] - panel._px(layout.MARGIN), (bottom, area)

    # Drag 200 px left and 150 px up: the window follows and the spot is reported for saving.
    panel._on_press(_Event(left + 10, top + 10, panel.title))
    panel._on_motion(_Event(left - 90, top - 65, panel.title))
    panel._on_motion(_Event(left - 190, top - 140, panel.title))
    panel._on_release(_Event(left - 190, top - 140, panel.title))
    root.update()
    assert calls == [("moved", left - 200, top - 150)], calls
    assert winapi.window_rect(panel._hwnd)[:2] == (left - 200, top - 150)
    assert panel.saved_pos == (left - 200, top - 150)

    # A tiny shake is a click on the mic or ✕; neither moves the panel.
    calls.clear()
    panel._on_press(_Event(500, 500, panel.mic))
    panel._on_release(_Event(502, 501, panel.mic))
    panel._on_press(_Event(500, 500, panel.close))
    panel._on_release(_Event(500, 500, panel.close))
    assert calls == ["mic", "close"], calls

    # Saved spot no longer on any screen (monitor unplugged): back to the corner.
    panel.hide()
    panel.saved_pos = (-60000, -60000)
    panel.show()
    root.update()
    assert winapi.window_rect(panel._hwnd)[2:] == (right, bottom)

    panel.flash("নেট নেই", ms=200)
    root.update()
    assert panel.title.cget("text") == "নেট নেই"
    deadline = time.monotonic() + 3
    while panel.title.cget("text") == "নেট নেই" and time.monotonic() < deadline:
        root.update()
        time.sleep(0.05)
    assert panel.title.cget("text") == layout.TITLES["listening"], "the error word never went away"

    # T1.16: the › arrow opens one row above the bar; the bar itself does not move; the arrow shows ‹.
    calls.clear()
    drawer = panel._px(layout.DRAWER_HEIGHT)
    _click(panel, panel.arrow)
    root.update()
    assert calls == [("drawer", True)] and panel.expanded, calls
    opened = winapi.window_rect(panel._hwnd)
    print(f"      row open: {opened}, bar was {(left, top, right, bottom)}")
    assert opened == (left, top - drawer, right, bottom), opened
    assert panel.arrow.cget("text") == panel._glyph(panel_mod.LEFT_GLYPH), "the open row should show ‹"
    print(f"      ⇄ font: {panel.swap.cget('font')}")
    needed = sum(w.winfo_reqwidth() for w in (panel.switch, panel.settings_box, panel.help)) + panel._px(16)
    print(f"      row needs {needed}px of {panel._px(layout.WIDTH)}px")
    assert needed <= panel._px(layout.WIDTH), "the row's buttons do not fit"
    # T1.18: "বাং ⇄ EN" is one button. Any part of it turns translation on (orange), the next click off.
    _click(panel, panel.swap)
    root.update()
    assert panel.translation_on and panel.switch.cget("bg") == layout.MIC_COLOR, panel.switch.cget("bg")
    assert all(w.cget("bg") == layout.MIC_COLOR for w in (panel.out_bn, panel.swap, panel.out_en))
    for widget in (panel.out_bn, panel.out_en, panel.switch, panel.gear, panel.settings_word, panel.help):
        _click(panel, widget)
    root.update()
    expected = [("translate", on) for on in (True, False, True, False)] + ["settings", "settings", "help"]
    assert calls[1:] == expected, calls
    assert not panel.translation_on and panel.switch.cget("bg") != layout.MIC_COLOR
    panel.set_translation(False, available=False)  # English spoken: greyed out, a click does nothing
    calls.clear()
    _click(panel, panel.swap)
    root.update()
    assert calls == [] and not panel.translation_on, calls
    _click(panel, panel.arrow)  # closes again: back to exactly the bar
    root.update()
    assert not panel.expanded and winapi.window_rect(panel._hwnd) == (left, top, right, bottom)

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
    panel.set_expanded(False)
    panel.hide()
    root.update()
    root.destroy()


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
        hook._handle(0x1B, 0x01, False)
        hook.capture_keys = False
        assert hook._handle(0x0D, 0x1C, True) is False  # Enter passes through when idle
        assert events.empty(), list(events.queue)
    finally:
        winapi.is_key_down = real_is_key_down
        hook.stop()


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
        app._start_session()
        assert app.panel.visible and app.hook.capture_keys
        print("      step: first session started")
        _run_app_until(app, lambda: app.session is None)  # no mic → error word → session over
        assert app.panel.visible, "the panel left the screen when the session ended"
        assert app.panel.state == "idle", app.panel.state
        assert not app.hook.capture_keys, "Enter/Esc still swallowed while waiting"
        print("      after the session:", repr(app.panel.title.cget("text")))

        app._dispatch(("ui", "mic"))  # click on the waiting mic = speak again
        print("      step: mic click started a session")
        assert app.session is not None and app.hook.capture_keys
        app._dispatch(("hotkey", "escape"))  # Esc drops the speech, the panel stays
        assert app.session is None and app.panel.visible and app.panel.state == "idle"

        app._dispatch(("hotkey", "chord"))  # Ctrl+Alt also speaks again
        print("      step: Ctrl+Alt started a session")
        assert app.session is not None
        # T1.19: Google understood nothing in clear speech → "আবার বলুন" on the panel, no notification.
        from bangla_voice import panel_layout

        app._dispatch(("unclear", app.session.id))
        assert app.panel.title.cget("text") == panel_layout.UNCLEAR_WORD, app.panel.title.cget("text")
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
        print("      settings shows:", [t for t in texts if "Solution" in t or "ভার্সন" in t])
        assert any(about.COMPANY in t for t in texts), "About does not name the company"
        assert sum(1 for w in app.root.winfo_children() if w.winfo_class() == "Toplevel") == 1
        app.settings_window.close()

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
    assert restored == "previous clipboard", f"clipboard not restored: {restored!r}"
    return value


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
