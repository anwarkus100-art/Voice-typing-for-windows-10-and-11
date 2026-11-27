"""Bangla Voice Typing: runs in the tray; Ctrl + Alt opens the voice panel.

Threads: Tk (this file, UI), keyboard hook, tray, capture, recognition, and
typist. Only the Tk thread touches widgets. Every other thread just puts
tuples on ``App.events``, which ``_pump`` drains.
"""

from __future__ import annotations

import logging
import logging.handlers
import queue
import sys
import time
import tkinter as tk
from tkinter import messagebox

from . import __version__, autostart, winapi
from . import settings as settings_mod
from .engine import VoiceEngine
from .inserter import ForegroundTracker, Typist
from .panel import Panel
from .text_processing import process_transcript, starts_with_closing_punctuation
from .tray import Tray
from .winhook import KeyboardHook

APP_NAME = "বাংলা ভয়েস টাইপিং"
_IMPORTED_AT = time.perf_counter()
WATCHDOG_MS = 60_000  # force-end a session this long after capture stopped (fix log #5)
log = logging.getLogger("bangla_voice")

HELP_TEXT = """কিভাবে ব্যবহার করবেন

১. যেখানে লিখতে চান সেখানে ক্লিক করুন (Word, Chrome, WhatsApp, Facebook…)।
২. Ctrl + Alt একসাথে চাপুন। স্ক্রিনের নিচে ছোট প্যানেল আসবে।
৩. বাংলায় বলুন। সাথে সাথে বা ২–৩ সেকেন্ড পরে শুরু করলেও চলবে।
৪. প্রতিবার একটু থামলে (১ সেকেন্ড) সেই অংশটা লেখা হয়ে যাবে। আপনি বলতে থাকুন।
৫. ৫ সেকেন্ড চুপ থাকলে নিজে থেকে বন্ধ হবে।
   আগে থামাতে Enter বা আবার Ctrl + Alt চাপুন, বাতিল করতে Esc।

বিরামচিহ্নের জন্য বলুন:
দাঁড়ি → ।   কমা → ,   প্রশ্নবোধক → ?   বিস্ময়সূচক → !
নতুন লাইন, নতুন অনুচ্ছেদ

ভাষা আর অন্যান্য সেটিংস: টাস্কবারের ডান কোণে মাইক আইকনে ডান-ক্লিক করুন।
ইন্টারনেট সংযোগ লাগবে (Google এর ফ্রি ভয়েস সার্ভিস)।"""

WELCOME = "চালু হয়েছে! যেকোনো জায়গায় Ctrl + Alt চাপুন, তারপর বাংলায় বলুন।"


class App:
    def __init__(self) -> None:
        self.settings = settings_mod.load()
        self.events: queue.Queue[tuple] = queue.Queue()
        self.tracker = ForegroundTracker()
        self.typist = Typist(self.tracker)
        self.engine = VoiceEngine(self.events.put)
        self.session = None
        self.trailing_space = False

        self.root = tk.Tk()
        self.root.report_callback_exception = self._log_tk_error
        self.panel = Panel(
            self.root,
            on_finish=lambda: self.events.put(("ui", "finish")),
            on_cancel=lambda: self.events.put(("ui", "cancel")),
        )
        self.hook = KeyboardHook(self.events.put)
        self.tray = Tray(self.settings, self.events.put)

    def run(self) -> None:
        if not self.hook.start():
            winapi.message_box("কীবোর্ড শর্টকাট (Ctrl + Alt) চালু করা গেল না।", APP_NAME, error=True)
        self.tray.start()
        self._first_run()
        self.root.after(30, self._pump)
        self.root.after(200, self._track_foreground)
        self.root.after(0, self._log_ready)
        self.root.mainloop()

    def _log_ready(self) -> None:
        # CI reads this line to measure start-up time.
        log.info("ready in %.0f ms (version %s)", (time.perf_counter() - _IMPORTED_AT) * 1000, __version__)

    def _first_run(self) -> None:
        try:
            autostart.refresh_path()
            if not self.settings["first_run_done"] and getattr(sys, "frozen", False):
                autostart.set_enabled(True)  # only for the .exe, not a dev checkout
        except OSError:
            log.exception("could not update auto-start")
        if self.settings["first_run_done"]:
            return
        self.settings["first_run_done"] = True
        settings_mod.save(self.settings)
        self.root.after(1500, lambda: self.tray.notify(WELCOME))

    # ------------------------------------------------------------ event loop
    def _pump(self) -> None:
        try:
            while True:
                self._dispatch(self.events.get_nowait())
        except queue.Empty:
            pass
        except Exception:
            log.exception("event handling failed")
        self.root.after(30, self._pump)

    def _track_foreground(self) -> None:
        self.tracker.poll()
        self.root.after(200, self._track_foreground)

    def _dispatch(self, event: tuple) -> None:
        kind = event[0]
        if kind == "hotkey":
            self._on_hotkey(event[1])
        elif kind == "ui":
            if event[1] == "finish":
                self._finish()
            else:
                self._cancel()
        elif kind == "tray":
            self._on_tray(*event[1:])
        elif kind == "typed":
            if self.session is not None and event[1] == self.session.id:
                self._end_session()
        else:
            self._on_engine(event)

    def _on_hotkey(self, name: str) -> None:
        if name == "chord":
            if self.session is None:
                self._start_session()
            elif self.session.capturing:
                self._finish()
        elif name == "chord_cancel":
            if self.session is not None and self.session.capturing:
                self._cancel()
        elif name == "enter":
            self._finish()
        elif name == "escape":
            self._cancel()

    def _on_engine(self, event: tuple) -> None:
        kind, sid = event[0], event[1]
        if self.session is None or sid != self.session.id:
            return  # from a cancelled session
        if kind == "state":
            if self.session.stop_mode is None:  # don't overwrite "লিখছি…" after Enter
                self.panel.set_state(event[2])
        elif kind == "level":
            self.panel.set_level(event[2])
        elif kind == "text":
            self._type(event[2], self.session)
        elif kind == "capture_end":
            if event[2] in ("timeout", "finish") and self.panel.state != "error":
                self.panel.set_state("processing")
            # Safety net: if "done" never comes (it always should), don't keep Enter/Esc
            # swallowed forever. Phrases left: at most a few × 10 s request timeout.
            self.root.after(WATCHDOG_MS, lambda: self._watchdog(sid))
        elif kind == "error":
            self.panel.show_error(event[2])
        elif kind == "done":
            # End the session only after the typist has typed everything, so an
            # Enter pressed right afterwards lands after the text.
            self.typist.after_pending(lambda: self.events.put(("typed", sid)))

    # ------------------------------------------------------------ session
    def _start_session(self) -> None:
        self.trailing_space = False
        self.session = self.engine.start(self.settings["language"], settings_mod.timing_from(self.settings))
        self.hook.capture_keys = True
        self.panel.show()

    def _finish(self) -> None:
        if self.session is not None and self.session.capturing:
            self.engine.finish()
            self.panel.set_state("processing")

    def _cancel(self) -> None:
        if self.session is not None:
            self.engine.cancel()
            self._end_session(hide_delay_ms=0)

    def _watchdog(self, sid: int) -> None:
        if self.session is not None and self.session.id == sid:
            log.error("session %s did not finish in time; ending it", sid)
            self.engine.cancel()
            self._end_session(hide_delay_ms=0)

    def _end_session(self, hide_delay_ms: int = 700) -> None:
        self.session = None
        self.hook.capture_keys = False
        if self.panel.state != "error":
            self.panel.hide(hide_delay_ms)

    def _type(self, raw: str, session) -> None:
        text = process_transcript(raw, session.language, self.settings["bangla_digits"])
        if not text:
            return
        backspace = self.trailing_space and starts_with_closing_punctuation(text)
        if not text.endswith("\n"):
            text += " "
        self.trailing_space = text.endswith(" ")
        self.typist.submit(text, self.settings["insert_mode"], backspace, is_cancelled=session.cancelled.is_set)
        self.panel.set_preview(text.strip() or "↵")

    # ------------------------------------------------------------ tray menu
    def _on_tray(self, action: str, *args) -> None:
        if action == "start":
            if self.session is None:
                self._start_session()
            return
        if action == "quit":
            self.quit()
            return
        if action == "help":
            self._show_help()
            return
        if action in ("language", "insert_mode"):
            self.settings[action] = args[0]
        elif action == "toggle":
            self.settings[args[0]] = not self.settings[args[0]]
        elif action == "autostart":
            try:
                autostart.set_enabled(not autostart.is_enabled())
            except OSError:
                log.exception("could not change auto-start")
        settings_mod.save(self.settings)
        self.tray.refresh()

    def _show_help(self) -> None:
        top = tk.Toplevel(self.root)
        top.withdraw()
        top.attributes("-topmost", True)
        messagebox.showinfo(APP_NAME, HELP_TEXT, parent=top)
        top.destroy()

    def _log_tk_error(self, exc_type, exc, tb) -> None:
        log.error("Tk callback failed", exc_info=(exc_type, exc, tb))

    def quit(self) -> None:
        self.engine.cancel()
        self.hook.stop()
        self.typist.stop()
        self.tray.stop()
        self.root.destroy()


def _setup_logging() -> str:
    folder = settings_mod.app_dir()
    path = folder / "app.log"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        handler: logging.Handler = logging.handlers.RotatingFileHandler(
            path, maxBytes=256_000, backupCount=1, encoding="utf-8"
        )
    except OSError:
        handler = logging.NullHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler])
    return str(path)


def main() -> None:
    log_path = _setup_logging()
    if sys.argv[1:2] == ["--self-test"]:
        from .selftest import run as self_test

        raise SystemExit(self_test(sys.argv[2:]))
    if not winapi.acquire_single_instance("BanglaVoiceTyping"):
        winapi.message_box(
            "বাংলা ভয়েস টাইপিং ইতিমধ্যে চালু আছে।\nCtrl + Alt চাপুন, অথবা টাস্কবারের ডান কোণে মাইক আইকনটি দেখুন।",
            APP_NAME,
        )
        return
    winapi.set_dpi_aware()
    try:
        App().run()
    except Exception as exc:
        log.exception("fatal error")
        winapi.message_box(f"একটি সমস্যা হয়েছে:\n{exc}\n\nবিস্তারিত: {log_path}", APP_NAME, error=True)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
