"""Smoke test of the Windows-only parts, run by CI on GitHub's windows-latest runner.

Fatal checks: modules import, the panel window works, the keyboard hook
installs and recognises Ctrl+Alt / Enter, and a session without a usable
microphone ends cleanly instead of hanging.
Non-fatal (warning): typing Bangla into a real text box, which needs an
interactive desktop that CI runners may not fully provide.
"""

from __future__ import annotations

import queue
import sys
import time
import traceback

sys.path.insert(0, ".")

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
        return fn

    return wrap


@check("import all modules")
def _imports():
    import bangla_voice.app  # noqa: F401
    import bangla_voice.autostart  # noqa: F401
    import bangla_voice.tray  # noqa: F401


@check("struct sizes match the Win32 ABI")
def _structs():
    import ctypes

    from bangla_voice import winapi

    expected = 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28
    assert ctypes.sizeof(winapi.INPUT) == expected, ctypes.sizeof(winapi.INPUT)


@check("floating panel shows and hides without errors")
def _panel():
    import tkinter as tk

    from bangla_voice import winapi
    from bangla_voice.panel import Panel

    winapi.set_dpi_aware()
    root = tk.Tk()
    panel = Panel(root, on_finish=lambda: None, on_cancel=lambda: None)
    assert panel._hwnd, "no native window handle"
    panel.show()
    for state in ("listening", "hearing", "processing"):
        panel.set_state(state)
        panel.set_level(0.6)
        panel.set_preview("আমি বাংলায় কথা বলছি")
        for _ in range(5):
            root.update()
            time.sleep(0.03)
    panel.show_error("ইন্টারনেট সংযোগ নেই\n(test)")
    root.update()
    panel.hide()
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


def _type_into_entry(mode: str) -> str:
    import tkinter as tk

    from bangla_voice.inserter import insert_text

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
    insert_text("আমি বাংলায় লিখছি। ", mode=mode)
    for _ in range(20):
        root.update()
        time.sleep(0.05)
    value = entry.get()
    root.destroy()
    return value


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
