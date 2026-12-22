"""Insert recognised text into whichever Windows app has keyboard focus."""

from __future__ import annotations

import logging
import queue
import threading
import time
from collections.abc import Callable

import pyperclip

from . import winapi

log = logging.getLogger(__name__)

CLIPBOARD_SETTLE = 0.05  # let the clipboard change land before Ctrl+V
CLIPBOARD_RESTORE_DELAY = 0.4  # let the target app read the clipboard before we restore it


class ForegroundTracker:
    """Remember the last window the user typed in that is not ours or the taskbar.

    If our panel or the tray menu ever ends up in front, the text is still
    delivered to the app the user was working in.
    """

    def __init__(self) -> None:
        self.last_target = 0

    def poll(self) -> None:
        hwnd = winapi.foreground_window()
        if hwnd and not winapi.is_own_or_shell(hwnd):
            self.last_target = hwnd

    def ensure_target_focused(self) -> None:
        current = winapi.foreground_window()
        if current and not winapi.is_own_or_shell(current):
            return  # user is in a normal app (maybe a different one now): type there
        if winapi.is_window(self.last_target):
            winapi.set_foreground(self.last_target)
            time.sleep(0.1)


class Typist:
    """Types texts one by one on a background thread, preserving order."""

    def __init__(self, tracker: ForegroundTracker) -> None:
        self.tracker = tracker
        self._queue: queue.Queue[tuple | None] = queue.Queue()
        threading.Thread(target=self._run, name="typist", daemon=True).start()

    def submit(
        self, text: str, mode: str, backspace_first: bool = False, is_cancelled: Callable[[], bool] = lambda: False
    ) -> None:
        """Queue ``text``; it is skipped if ``is_cancelled()`` is true when its turn comes (Esc)."""
        self._queue.put(("text", text, mode, backspace_first, is_cancelled))

    def after_pending(self, callback: Callable[[], None]) -> None:
        """Run ``callback`` (on the typist thread) once everything queued so far is typed."""
        self._queue.put(("call", callback))

    def stop(self) -> None:
        self._queue.put(None)

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                return
            try:
                if item[0] == "call":
                    item[1]()
                else:
                    _, text, mode, backspace_first, is_cancelled = item
                    if not is_cancelled():  # Esc pressed after this text was queued (fix log #6)
                        insert_text(text, mode, backspace_first, tracker=self.tracker)
            except Exception:
                log.exception("typist task failed")


def must_type(mode: str, clipboard: tuple[int, bool, bool]) -> bool:
    """Whether to type instead of pasting.

    Paste mode saves and restores only the clipboard's plain text. If the clipboard
    holds anything else (Word/browser formatting, an image, files), pasting would
    destroy it, so type instead (review ক-২, fix log #7).
    """
    count, has_text, has_rich = clipboard
    return mode == "type" or (count > 0 and (has_rich or not has_text))


def insert_text(
    text: str, mode: str = "paste", backspace_first: bool = False, tracker: ForegroundTracker | None = None
) -> None:
    """Type ``text`` into the focused app.

    ``paste`` (default) puts the text on the clipboard and sends Ctrl+V: the
    most reliable way to enter Bangla conjuncts. The previous clipboard text
    is restored afterwards. Neither goes into the clipboard history (Win + V) or to
    the user's other devices: what was dictated stays private (T1.30). If the clipboard holds formatting, an image or
    files, we type instead so the user's clipboard is not destroyed.
    ``type`` sends Unicode key presses, for apps that block pasting.
    """
    if not text:
        return
    winapi.wait_modifiers_released()
    if tracker is not None:
        tracker.ensure_target_focused()
    if backspace_first:
        winapi.tap(winapi.VK_BACK)

    if must_type(mode, winapi.clipboard_state()):
        winapi.type_unicode(text)
        return

    try:
        previous = pyperclip.paste()
    except pyperclip.PyperclipException:
        previous = None
    for attempt in range(5):  # another program may briefly hold the clipboard open
        try:
            winapi.set_private_clipboard(text.replace("\n", "\r\n"))
            break
        except OSError:
            if attempt == 4:
                log.warning("clipboard busy; typing instead")
                winapi.type_unicode(text)
                return
            time.sleep(0.05)
    time.sleep(CLIPBOARD_SETTLE)
    winapi.send_ctrl_v()
    time.sleep(CLIPBOARD_RESTORE_DELAY)
    if previous:  # empty means the clipboard was empty; leave our text there
        try:
            winapi.set_private_clipboard(previous)  # it was in the history already, when the user copied it
        except OSError:
            log.warning("could not restore the clipboard")
