"""Insert text into whichever Windows application has keyboard focus."""

from __future__ import annotations

import ctypes
import sys
import time

import keyboard
import pyperclip

IS_WINDOWS = sys.platform == "win32"


class ForegroundTracker:
    """Remember the last window that was in front and is not our own window.

    When the user clicks our mic button our window becomes active; before
    typing we switch back to the window they were working in.
    """

    def __init__(self) -> None:
        self.own_hwnd: int | None = None
        self.last_target: int | None = None

    def poll(self) -> None:
        if not IS_WINDOWS:
            return
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd and hwnd != self.own_hwnd:
            self.last_target = hwnd

    def ensure_target_focused(self) -> None:
        if not IS_WINDOWS or not self.last_target:
            return
        user32 = ctypes.windll.user32
        if user32.GetForegroundWindow() == self.own_hwnd and user32.IsWindow(self.last_target):
            user32.SetForegroundWindow(self.last_target)
            time.sleep(0.08)


def insert_text(text: str, mode: str = "paste", backspace_first: bool = False) -> None:
    """Type ``text`` into the focused app.

    ``paste`` (default) puts the text on the clipboard and sends Ctrl+V; it is
    the most reliable way to enter Bangla conjuncts in every app. The previous
    clipboard content is restored afterwards. ``type`` sends Unicode
    keystrokes instead, for apps that block pasting.
    """
    if not text:
        return
    if backspace_first:
        keyboard.send("backspace")

    if mode == "type":
        for part in _split_newlines(text):
            if part == "\n":
                keyboard.send("enter")
            else:
                keyboard.write(part, delay=0.005)
        return

    try:
        previous = pyperclip.paste()
    except pyperclip.PyperclipException:
        previous = None
    pyperclip.copy(text.replace("\n", "\r\n"))
    time.sleep(0.03)
    keyboard.send("ctrl+v")
    time.sleep(0.25)  # let the target app read the clipboard before restoring
    if previous is not None:
        try:
            pyperclip.copy(previous)
        except pyperclip.PyperclipException:
            pass


def _split_newlines(text: str) -> list[str]:
    parts: list[str] = []
    buf = ""
    for ch in text:
        if ch == "\n":
            if buf:
                parts.append(buf)
                buf = ""
            parts.append("\n")
        else:
            buf += ch
    if buf:
        parts.append(buf)
    return parts
