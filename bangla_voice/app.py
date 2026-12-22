"""Baklipi (বাক্‌লিপি), Bangla voice typing: runs in the tray; Ctrl + Alt opens the voice panel.

Threads: Tk (this file, UI), keyboard hook, tray, capture, recognition, and
typist. Only the Tk thread touches widgets. Every other thread just puts
tuples on ``App.events``, which ``_pump`` drains.
"""

from __future__ import annotations

import logging
import logging.handlers
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox

from . import APP_NAME, APP_NAME_EN, APP_TITLE, __version__, autostart, support, updates, winapi
from . import settings as settings_mod
from .donate import DonateWindow
from .engine import VoiceEngine, warm_up
from .inserter import ForegroundTracker, Typist
from .panel import Panel
from .panel_layout import NOISY_WORD, UNCLEAR_MS, UNCLEAR_WORD, mic_click_action, split_error, window_click_action
from .settings_window import SettingsWindow
from .text_processing import process_transcript, starts_with_closing_punctuation, tidy_spacing
from .tray import Tray
from .welcome_window import WelcomeWindow
from .winhook import KeyboardHook

_IMPORTED_AT = time.perf_counter()
WATCHDOG_MS = 60_000  # force-end a session this long after capture stopped (fix log #5)
WARM_UP_MS = 1500  # start the sound system after start-up is measured, before the first Ctrl + Alt (T1.25)
log = logging.getLogger("bangla_voice")

HELP_TEXT = f"""{APP_TITLE} ({APP_NAME_EN}): কিভাবে ব্যবহার করবেন

১. যেখানে লিখতে চান সেখানে ক্লিক করুন (Word, Chrome, WhatsApp, Facebook…)।
২. Ctrl + Alt একসাথে চাপুন। স্ক্রিনের নিচে ডান কোণে ছোট প্যানেল আসবে।
   প্যানেলটা মাউসে ধরে যেকোনো জায়গায় টেনে রাখা যায়; পরের বার সেখানেই আসবে।
৩. প্যানেলে "শুনছি…" (কমলা মাইক) এলে বাংলায় বলুন। ধূসর মাইকে "চালু হচ্ছে…" মানে মাইক এখনো চালু হচ্ছে।
   সাথে সাথে বা ২–৩ সেকেন্ড পরে শুরু করলেও চলবে।
৪. প্রতিবার একটু থামলে (১ সেকেন্ড) সেই অংশটা লেখা হয়ে যাবে। আপনি বলতে থাকুন।
৫. ৪ সেকেন্ড চুপ থাকলে শোনা থামবে। আগে থামাতে Enter, Ctrl + Alt বা প্যানেলের মাইকে ক্লিক।
   চলতি কথা বাতিল করতে Esc।
৬. প্যানেল স্ক্রিনে থেকে যায় ("ক্লিক করে বলুন")। আবার বলতে মাইকে ক্লিক করুন বা Ctrl + Alt চাপুন।
   প্যানেল সরাতে ✕ চাপুন।

বিরামচিহ্নের জন্য বলুন:
দাঁড়ি → ।   কমা → ,   প্রশ্নবোধক → ?   বিস্ময়সূচক → !
নতুন লাইন, নতুন অনুচ্ছেদ

একটা শব্দ ঠিক করতে: ভুল শব্দটা মুছে Ctrl + Alt চাপুন, তারপর শব্দটা স্পষ্ট করে বলুন।
প্যানেলে "আবার বলুন" দেখালে Google কথাটা বুঝতে পারেনি; আরেকবার একটু ধীরে বলুন।
"শব্দ বেশি" দেখালে চারপাশে শব্দ বেশি: মাইকের কাছে এসে বলুন। শব্দের জায়গায় হেডসেট সবচেয়ে ভালো।
   পাশে টিভি বা অন্যের কথা চললে শোনা নিজে না-ও থামতে পারে; কথা শেষে Enter চাপুন।

প্যানেলের ✕ এর পাশের তীরে (›) ক্লিক করলে আরেকটা সারি খোলে (খোলা থাকলে তীর ‹):
   বাং ⇄ EN: এক ক্লিকে অনুবাদ চালু, বোতাম কমলা হয়: বাংলায় বললে ইংরেজি লেখা হয় (পরীক্ষামূলক)।
   আবার ক্লিক করলে বন্ধ, বাংলাই লেখা হয়। শুধু বাংলা থেকে ইংরেজি, উল্টোটা নয়।
   চালু থাকলে প্যানেলে "EN" দেখায়। পাঠানোর আগে অনুবাদটা পড়ে নিন।
   ⚙ সেটিংস: ভাষা, লেখার পদ্ধতি, কোন মাইক, মাইক পরীক্ষা ইত্যাদি।

সেটিংস টাস্কবারের ডান কোণের মাইক আইকনে ডান-ক্লিক করেও পাওয়া যায়।
ইন্টারনেট সংযোগ লাগবে (Google এর ফ্রি ভয়েস সার্ভিস)।"""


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
            on_mic=lambda: self.events.put(("ui", "mic")),
            on_close=lambda: self.events.put(("ui", "close")),
            on_moved=self._panel_moved,
            on_translate=lambda on: self.events.put(("ui", "translate", on)),
            on_settings=lambda: self.events.put(("ui", "settings")),
            on_help=lambda: self.events.put(("ui", "help")),
            on_drawer=self._panel_drawer,
        )
        if self.settings["panel_x"] is not None:
            self.panel.saved_pos = (self.settings["panel_x"], self.settings["panel_y"])
        self.panel.set_expanded(self.settings["panel_expanded"])
        self._show_translation()
        self.donate = DonateWindow(self.root)
        self.settings_window = SettingsWindow(self.root, self.settings, self.events.put)
        self.welcome = WelcomeWindow(self.root)  # first launch only (T1.24)
        self._update_running = False  # an update check is on its way (T1.22)
        self._update_note: str | None = None  # news held back while the user speaks
        self.pending_window: str | None = None  # "settings"/"help" asked for while speaking (T1.16)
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
        self.root.after(WARM_UP_MS, warm_up)
        self.root.after(updates.FIRST_CHECK_MS, self._check_updates)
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
        if not settings_mod.welcome_due(self.settings):
            return
        self.settings["first_run_done"] = True
        settings_mod.save(self.settings)
        # A window, not a tray notification: Windows often hides those (owner, T1.24, ADR-016).
        self.root.after(1500, self.welcome.show)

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
            self._on_panel(*event[1:])
        elif kind == "tray":
            self._on_tray(*event[1:])
        elif kind == "typed":
            if self.session is not None and event[1] == self.session.id:
                self._end_session()
        elif kind == "update":
            self._on_update(*event[1:])
        elif kind == "mic":
            self._on_microphone(*event[1:])
        elif kind == "mics":
            self.settings_window.set_microphones(event[1])
        elif kind == "mic_test":
            if event[1] == "level":
                self.settings_window.test_level(event[2], event[3])
            else:
                self.settings_window.test_ended(event[2])
        else:
            self._on_engine(event)

    def _on_hotkey(self, name: str) -> None:
        if name == "chord":
            if self.welcome.is_open():  # the user tries the shortcut at once: the window has done its job
                self.welcome.close()  # (closed first, so nothing is typed into it; R28)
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
        elif kind == "translated":
            self._type(event[2], self.session, translated=True)
        elif kind == "unclear":  # clear speech Google could not understand: ask once more (T1.19)
            self.panel.flash(NOISY_WORD if event[2] else UNCLEAR_WORD, ms=UNCLEAR_MS)  # or say why (T1.27)
        elif kind == "noisy":  # voices all around, no breath for a minute: the session was ended (T1.27)
            self.panel.flash(NOISY_WORD)
        elif kind == "capture_end":
            if event[2] in ("timeout", "finish"):
                self.panel.set_state("processing")
            # Safety net: if "done" never comes (it always should), don't keep Enter/Esc
            # swallowed forever. Phrases left: at most a few × 10 s request timeout.
            self.root.after(WATCHDOG_MS, lambda: self._watchdog(sid))
        elif kind == "error":
            short, detail = split_error(event[2])
            self.panel.flash(short)
            self.tray.notify(detail, f"{APP_NAME}: {short}")
        elif kind == "done":
            # End the session only after the typist has typed everything, so an
            # Enter pressed right afterwards lands after the text.
            self.typist.after_pending(lambda: self.events.put(("typed", sid)))

    # ------------------------------------------------------------ session
    def _start_session(self) -> None:
        self.trailing_space = False
        translate = settings_mod.translation_active(self.settings)
        self.session = self.engine.start(
            self.settings["language"],
            settings_mod.timing_from(self.settings),
            translate=translate,
            microphone=self.settings["microphone"],
        )
        self.hook.capture_keys = True
        self.panel.set_badge(translate)
        self.panel.show("opening")  # "শুনছি…" comes with the microphone's first sound (T1.25)

    def _on_panel(self, action: str, *args) -> None:
        """Clicks on the panel: mic, ✕, and the › row's বাং ⇄ EN, ⚙ and ? (T1.16, T1.18)."""
        if action == "mic":
            self._on_mic()
        elif action == "close":
            self._close_panel()
        elif action == "translate":
            self._set_translation(args[0])
        elif action in ("settings", "help"):
            self._open_window(action)

    def _set_translation(self, on: bool) -> None:
        """The panel's "বাং ⇄ EN" button: one click instead of the tray menu (owner, T1.16, T1.18)."""
        if settings_mod.set_translation(self.settings, on):
            settings_mod.save(self.settings)
            self.tray.refresh()
            self.settings_window.refresh()
        self._show_translation()

    def _show_translation(self) -> None:
        """The switch shows the setting at once; "EN" on the bar shows what this session does."""
        self.panel.set_translation(self.settings["translate_en"], self.settings["language"].startswith("bn"))
        if self.session is None:  # a running session keeps the choice it started with
            self.panel.set_badge(settings_mod.translation_active(self.settings))

    def _open_window(self, name: str) -> None:
        """Settings and help take keyboard focus: while the user speaks, finish first (T1.16)."""
        if window_click_action(self.session is not None) == "after_session":
            self.pending_window = name
            self._finish()
        else:
            self._show_window(name)

    def _show_window(self, name: str) -> None:
        if name == "settings":
            self.settings_window.show()
        else:
            self._show_help()

    def _on_mic(self) -> None:
        """Click on the panel's microphone: speak again when waiting, finish when listening."""
        action = mic_click_action(self.session is not None, self.session is not None and self.session.capturing)
        if action == "start":
            self._start_session()
        elif action == "finish":
            self._finish()

    def _finish(self) -> None:
        if self.session is not None and self.session.capturing:
            self.engine.finish()
            self.panel.set_state("processing")

    def _cancel(self) -> None:
        """Esc: drop what was not typed yet; the panel stays, waiting (owner, ADR-011)."""
        if self.session is not None:
            self.engine.cancel()
            self._end_session()

    def _close_panel(self) -> None:
        """✕: the only way the panel leaves the screen (T1.14). A running session is cancelled."""
        self.pending_window = None
        self._cancel()
        self.panel.hide()

    def _watchdog(self, sid: int) -> None:
        if self.session is not None and self.session.id == sid:
            log.error("session %s did not finish in time; ending it", sid)
            self._cancel()

    def _end_session(self) -> None:
        # Enter/Esc go back to the user's app and the microphone is already closed: waiting
        # on screen costs nothing (owner's priorities 2 and 3). The panel stays until ✕.
        self.session = None
        self.hook.capture_keys = False
        self.panel.set_state("idle")
        self._show_translation()  # a switch flipped while speaking now shows on the bar too
        if self.pending_window is not None:  # ⚙ or ? was clicked while speaking
            name, self.pending_window = self.pending_window, None
            self.root.after(0, lambda: self._show_window(name))
        if self._update_note is not None:  # update news that came while the user spoke
            note, self._update_note = self._update_note, None
            self.tray.notify(note)

    def _type(self, raw: str, session, translated: bool = False) -> None:
        if translated:  # English from the translator: voice commands were applied before translating
            text = tidy_spacing(raw)
        else:
            text = process_transcript(raw, session.language, self.settings["bangla_digits"])
        if not text:
            return
        backspace = self.trailing_space and starts_with_closing_punctuation(text)
        if not text.endswith("\n"):
            text += " "
        self.trailing_space = text.endswith(" ")
        # The text only appears in the user's app; the panel never shows it (owner, 2026-12-09).
        self.typist.submit(text, self.settings["insert_mode"], backspace, is_cancelled=session.cancelled.is_set)

    def _panel_drawer(self, expanded: bool) -> None:
        """The › row was opened or closed: keep it that way next time."""
        self.settings["panel_expanded"] = expanded
        settings_mod.save(self.settings)

    def _panel_moved(self, x: int, y: int) -> None:
        """The user dragged the panel: open it there next time."""
        self.settings["panel_x"], self.settings["panel_y"] = x, y
        settings_mod.save(self.settings)

    # ------------------------------------------------------------ tray menu
    def _on_tray(self, action: str, *args) -> None:
        if action == "start":
            if self.session is None:
                self._start_session()
            return
        if action == "quit":
            self.quit()
            return
        if action in ("settings", "help"):
            self._open_window(action)
            return
        if action == "donate":
            if support.donate_enabled():
                self.donate.show(support.BKASH_NUMBER.strip())
            return
        if action in ("language", "insert_mode"):
            self.settings[action] = args[0]
        elif action == "reset_panel":
            self.settings["panel_x"] = self.settings["panel_y"] = None
            self.panel.reset_position()
        elif action == "toggle":
            self.settings[args[0]] = not self.settings[args[0]]
        elif action == "autostart":
            try:
                autostart.set_enabled(not autostart.is_enabled())
            except OSError:
                log.exception("could not change auto-start")
        settings_mod.save(self.settings)
        self._show_translation()
        self.tray.refresh()
        self.settings_window.refresh()

    # ------------------------------------------------------------ Settings: the microphone (T1.27)
    def _on_microphone(self, action: str, name: str = "") -> None:
        if action == "list":
            self.engine.list_microphones()
        elif action == "choose":
            self.settings["microphone"] = name
            settings_mod.save(self.settings)
            self.settings_window.refresh()
        elif action == "stop_test":
            self.engine.stop_test()
        elif action == "test" and self.session is None:  # never two users of the microphone at once
            self.settings_window.test_started()
            self.engine.test_microphone(self.settings["microphone"])

    # ------------------------------------------------------------ update news (T1.22)
    def _check_updates(self) -> None:
        """Every 6 hours: if 7 days have passed, read update.json from the owner's website in the background."""
        self.root.after(updates.RETRY_MS, self._check_updates)  # the app runs for days in the tray
        if not self.settings["update_check"] or self._update_running:
            return
        if not updates.is_due(self.settings["update_last_check"], time.time()):
            return
        url = updates.check_address(self.settings)
        self._update_running = True

        def run() -> None:
            try:
                self.events.put(("update", "ok", updates.parse(updates.fetch(url))))
            except Exception as exc:  # offline, file not there yet, a strange answer: try again later
                log.info("update check failed: %s: %s", type(exc).__name__, exc)
                self.events.put(("update", "failed", None))

        threading.Thread(target=run, name="update-check", daemon=True).start()

    def _on_update(self, outcome: str, update: updates.Update | None) -> None:
        self._update_running = False
        if outcome != "ok":
            return
        self.settings["update_last_check"] = int(time.time())
        if update is not None:
            updates.remember(self.settings, update)
            if updates.should_notify(update, self.settings["update_notified"]):
                self.settings["update_notified"] = update.version  # told once per version
                note = updates.notification(update)
                log.info("new version %s announced", update.version)
                if self.session is None:
                    self.tray.notify(note)
                else:  # never while the user speaks
                    self._update_note = note
        settings_mod.save(self.settings)

    def _show_help(self) -> None:
        top = tk.Toplevel(self.root)
        top.withdraw()
        top.attributes("-topmost", True)
        text = HELP_TEXT
        if support.donate_enabled():
            text += f"\n\nভালো লাগলে সাপোর্ট করতে পারেন: মাইক আইকনে ডান-ক্লিক → {support.MENU_LABEL}"
        messagebox.showinfo(APP_TITLE, text, parent=top)
        top.destroy()

    def _log_tk_error(self, exc_type, exc, tb) -> None:
        log.error("Tk callback failed", exc_info=(exc_type, exc, tb))

    def quit(self) -> None:
        self.welcome.close()
        self.settings_window.close()
        self.donate.close()
        self.engine.stop_test()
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
    # The mutex keeps its old name, so an old BanglaVoiceTyping.exe and the new Baklipi.exe never run together.
    if not winapi.acquire_single_instance("BanglaVoiceTyping"):
        winapi.message_box(
            f"{APP_NAME} ইতিমধ্যে চালু আছে।\nCtrl + Alt চাপুন, অথবা টাস্কবারের ডান কোণে মাইক আইকনটি দেখুন।",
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
