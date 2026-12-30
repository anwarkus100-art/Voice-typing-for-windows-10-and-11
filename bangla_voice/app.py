"""Baklipi (বাক্‌লিপি), Bangla voice typing: runs in the tray; Ctrl + Alt opens the voice panel.

Threads: Tk (this file, UI), keyboard hook, tray, capture, recognition, and
typist. Only the Tk thread touches widgets. Every other thread just puts
tuples on ``App.events``; the ``Waker`` thread then wakes the Tk thread, whose ``_drain`` handles
them. While nothing happens the app rests: only ``_tick`` runs, twice a second (T1.38).
"""

from __future__ import annotations

import logging
import logging.handlers
import os
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path

from . import APP_NAME, __version__, autostart, self_update, support, ui_kit, updates, winapi
from . import settings as settings_mod
from .donate import DonateWindow
from .engine import VoiceEngine, warm_up
from .help_window import HelpWindow
from .inserter import ForegroundTracker, Typist
from .panel import Panel
from .panel_layout import (
    NOISY_WORD,
    UNCLEAR_MS,
    UNCLEAR_WORD,
    HideWhenDone,
    mic_click_action,
    split_error,
    window_click_action,
)
from .segmenter import Timing
from .settings_window import SettingsWindow
from .text_processing import process_transcript, starts_with_closing_punctuation, tidy_spacing
from .tray import Tray
from .wake import Events, Waker
from .welcome_window import WelcomeWindow
from .winhook import KeyboardHook

_IMPORTED_AT = time.perf_counter()
WATCHDOG_MS = 60_000  # force-end a session this long after Enter or after capture stopped (fix log #5, #12)
# … and this long after Ctrl + Alt, whatever happens: by the clock, not by the sound that arrived (T1.36).
SESSION_WATCHDOG_MS = round(Timing().session_limit * 1000) + WATCHDOG_MS
TICK_MS = 500  # the only thing that runs while the app waits: which app is the user typing in? (T1.38)
TOLD_MS = 1500  # after an update: when the tray icon is there
WARM_UP_MS = 1500  # start the sound system after start-up is measured, before the first Ctrl + Alt (T1.25)
log = logging.getLogger("bangla_voice")

WAKE = "<<BaklipiWake>>"


class App:
    def __init__(self, start: self_update.Start | None = None) -> None:
        self.start = start or self_update.Start()  # what the version before this one said (T1.40)
        self.settings = settings_mod.load()
        self.events = Events()
        self.tracker = ForegroundTracker()
        self.typist = Typist(self.tracker)
        self.engine = VoiceEngine(self.events.put)
        self.session = None
        self.trailing_space = False
        self._watchdogs: list[str] = []  # Tk timers of the running session
        self._ended = "timeout"  # how the running session ended (the engine's reason)
        self._hiding = HideWhenDone()  # "কথা শেষে প্যানেল লুকাবে" in Settings (T1.46)

        self.root = tk.Tk()
        ui_kit.set_window_icon(self.root)
        self.root.bind(WAKE, lambda _e: self._drain())
        self.waker = Waker(self.events, lambda: self.root.event_generate(WAKE, when="tail"))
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
        self.help = HelpWindow(self.root)  # "?" (T1.35)
        self._update_running = False  # looking for a new version, or fetching it (T1.22, T1.40)
        self._update_asked = False  # the user clicked "এখনই দেখুন" and waits for the answer
        self._update_ready: self_update.Ready | None = None  # waits for a quiet moment
        self._last_speech = float("-inf")  # when the user last spoke (time.monotonic)
        self.next_version: tuple[self_update.Ready, bool] | None = None  # main() installs it after run()
        self._update_note: str | None = None  # news held back while the user speaks
        self.pending_window: str | None = None  # "settings"/"help" asked for while speaking (T1.16)
        self.hook = KeyboardHook(self.events.put)
        self.tray = Tray(self.settings, self.events.put)

    def run(self) -> None:
        if not self.hook.start():
            winapi.message_box("কীবোর্ড শর্টকাট (Ctrl + Alt) চালু করা গেল না।", APP_NAME, error=True)
        self.tray.start()
        self._first_run()
        self.waker.start()
        self.root.after(0, self._tick)
        self.root.after(0, self._log_ready)
        self.root.after(WARM_UP_MS, warm_up)
        self.root.after(updates.FIRST_CHECK_MS, self._first_check)
        self.root.mainloop()

    def _log_ready(self) -> None:
        # CI reads this line to measure start-up time.
        log.info("ready in %.0f ms (version %s)", (time.perf_counter() - _IMPORTED_AT) * 1000, __version__)
        self_update.confirm_start()
        self.root.after(TOLD_MS, self._after_update)

    def _after_update(self) -> None:
        """This version was just installed, or a newer one failed and we are back: say so once (T1.40)."""
        if self.start.show_panel and not self.panel.visible and not self.settings["hide_when_done"]:
            self.panel.show("idle")
        if self.start.updated == __version__:
            self.settings["update_failed"] = ""
            self.tray.notify(updates.DONE_NOTE.format(version=__version__))
        elif self.start.failed:
            self.settings["update_failed"] = self.start.failed
            self._show_update("failed", self.start.failed)
            self._tell_news()
        else:
            return
        settings_mod.save(self.settings)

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
    def _drain(self) -> None:
        """Handle everything that arrived. May run inside itself while Windows shows a menu or a message."""
        while True:
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                return
            try:
                self._dispatch(event)
            except Exception:
                log.exception("event handling failed")

    def _tick(self) -> None:
        self.root.after(TICK_MS, self._tick)
        self.tracker.poll()
        self._drain()  # normally nothing left to do; a safety net should the waker ever fail
        self._hide_if_due()
        if self._update_ready is not None and self._quiet():
            self._install()  # ends the app: nothing may follow here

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
        elif kind == "look_for_update":
            self._on_update_click()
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
            for window in (self.welcome, self.help):  # the user tries the shortcut: the window has done its job
                if window.is_open():
                    window.close()  # (closed first, so nothing is typed into it; R28)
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
            self._ended = event[2]
            if event[2] in ("timeout", "finish"):
                self.panel.set_state("processing")
            # Safety net: if "done" never comes (it always should), don't keep Enter/Esc
            # swallowed forever. Phrases left: at most a few × 10 s request timeout.
            self._watch(sid, WATCHDOG_MS)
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
        self._hiding.session_started()  # speaking again: the panel stays
        self._ended = "timeout"
        self.trailing_space = False
        translate = settings_mod.translation_active(self.settings)
        self.session = self.engine.start(
            self.settings["language"],
            settings_mod.timing_from(self.settings),
            translate=translate,
            microphone=self.settings["microphone"],
        )
        self.hook.capture_keys = True
        self._watch(self.session.id, SESSION_WATCHDOG_MS)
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
            self.help.show()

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
            self._watch(self.session.id, WATCHDOG_MS)

    def _cancel(self) -> None:
        """Esc: drop what was not typed yet; the panel stays, waiting (owner, ADR-011), or hides (ADR-031)."""
        if self.session is not None:
            self._ended = "cancel"
            self.engine.cancel()
            self._end_session()

    def _close_panel(self) -> None:
        """✕: the panel leaves the screen (T1.14). A running session is cancelled."""
        self.pending_window = None
        self._cancel()
        self.panel.hide()

    def _watch(self, sid: int, after_ms: int) -> None:
        """Make sure that session ``sid`` is over in ``after_ms``, so Enter and Esc always come back to the user."""
        self._watchdogs.append(self.root.after(after_ms, lambda: self._watchdog(sid)))

    def _watchdog(self, sid: int) -> None:
        if self.session is not None and self.session.id == sid:
            log.error("session %s did not finish in time; ending it", sid)
            self._cancel()

    def _end_session(self) -> None:
        # Enter/Esc go back to the user's app and the microphone is already closed: waiting
        # on screen costs nothing (owner's priorities 2 and 3). The panel stays until ✕, unless the user
        # wants it to hide by itself (T1.46).
        self.session = None
        self._last_speech = time.monotonic()
        self.hook.capture_keys = False
        for job in self._watchdogs:
            self.root.after_cancel(job)
        self._watchdogs.clear()
        self.panel.set_state("idle")
        self._show_translation()  # a switch flipped while speaking now shows on the bar too
        if self.pending_window is not None:  # ⚙ or ? was clicked while speaking
            name, self.pending_window = self.pending_window, None
            self.root.after(0, lambda: self._show_window(name))
        if self._update_note is not None:  # update news that came while the user spoke
            note, self._update_note = self._update_note, None
            self.tray.notify(note)
        self._plan_hiding(self._ended)

    def _plan_hiding(self, ended: str) -> None:
        """Speaking is over: with the switch on, the panel leaves the screen, at once or in a moment (T1.46)."""
        self._hiding.session_over(self.settings["hide_when_done"], ended, self.panel.flash_left())
        self._hide_if_due()

    def _hide_if_due(self) -> None:
        if self._hiding.due(self.panel.under_mouse()):
            self.panel.hide()  # like ✕: microphone closed, keys released, no timer; Ctrl + Alt brings it back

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
            if args[0] == "hide_when_done" and self.session is None:  # a panel that only waits goes at once
                self._plan_hiding("cancel")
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
        if action in ("list", "refresh"):
            self.engine.list_microphones(fresh=action == "refresh")
        elif action == "choose":
            self.settings["microphone"] = name
            settings_mod.save(self.settings)
            self.settings_window.refresh()
        elif action == "stop_test":
            self.engine.stop_test()
        elif action == "test" and self.session is None:  # never two users of the microphone at once
            self.settings_window.test_started()
            self.engine.test_microphone(self.settings["microphone"])

    # ------------------------------------------------------------ a new version (T1.22, T1.40)
    def _first_check(self) -> None:
        self_update.clean_up(Path(sys.executable), failed=self.settings["update_failed"])
        self._check_updates()

    def _check_updates(self) -> None:
        """Every hour: if a day has passed, look for a new version in the background."""
        self.root.after(updates.RETRY_MS, self._check_updates)  # the app runs for days in the tray
        if updates.is_due(self.settings["update_last_check"], time.time()):
            self._look_for_update()

    def _on_update_click(self) -> None:
        """ "এখনই দেখুন" in Settings."""
        self._update_asked = True
        if self._update_ready is not None:
            self._install()
        else:
            self._look_for_update()

    def _look_for_update(self) -> None:
        if self._update_running or self._update_ready is not None:
            return
        url = updates.check_address(self.settings)
        self._update_running = True
        self._show_update("looking")

        def run() -> None:
            try:
                self.events.put(("update", "ok", updates.parse(updates.fetch(url))))
            except Exception as exc:  # offline, file not there yet, a strange answer: try again later
                log.info("update check failed: %s: %s", type(exc).__name__, exc)
                self.events.put(("update", "failed", None))

        threading.Thread(target=run, name="update-check", daemon=True).start()

    def _on_update(self, outcome: str, detail=None) -> None:
        if outcome == "ok":
            self._on_update_file(detail)
        elif outcome == "failed":  # offline, or the website did not answer
            self._update_over("offline")
        elif outcome == "progress":
            self._show_update("getting", *detail)
        elif outcome == "ready":
            self._update_running, self._update_ready = False, detail
            self._show_update("ready", detail.version)
            if self._update_asked and self.session is None:  # the user waits for it: now, not in a quiet moment
                self._install()
        elif outcome == "not_ready":
            version, works = detail
            if not works:
                self.settings["update_failed"] = version
            self._update_over("failed", version)
            self._tell_news()
            settings_mod.save(self.settings)

    def _on_update_file(self, update: updates.Update | None) -> None:
        self.settings["update_last_check"] = int(time.time())
        if update is None:
            self._update_over("offline")
        elif not updates.is_newer(update.version):
            self._update_over("newest")
        else:
            updates.remember(self.settings, update)
            if self_update.wanted(update, self.settings, self._update_asked) and self_update.can_install():
                self._get_update(update)
            else:
                self._update_over("news", update.version)
                self._tell_news(update)
        settings_mod.save(self.settings)

    def _update_over(self, state: str, version: str = "") -> None:
        self._update_running = self._update_asked = False
        self._show_update(state, version)

    def _show_update(self, state: str, version: str = "", percent: int = 0) -> None:
        self.settings_window.update_state(
            updates.state_text(state, version, percent), offer=state in ("news", "failed")
        )

    def _get_update(self, update: updates.Update) -> None:
        """Download, verify and try the new version while the app goes on working."""
        self._update_running = True
        log.info("getting version %s", update.version)
        self._show_update("getting", update.version)

        def run() -> None:
            try:
                ready = self_update.prepare(
                    update, lambda percent: self.events.put(("update", "progress", (update.version, percent)))
                )
                self.events.put(("update", "ready", ready))
            except Exception as exc:
                log.warning("version %s is not installed: %s: %s", update.version, type(exc).__name__, exc)
                works = not isinstance(exc, self_update.DoesNotWorkHere)
                self.events.put(("update", "not_ready", (update.version, works)))

        threading.Thread(target=run, name="update-download", daemon=True).start()

    def _quiet(self) -> bool:
        windows = (self.settings_window, self.help, self.welcome, self.donate)
        since = time.monotonic() - self._last_speech
        return self_update.may_install(self.session is not None, any(w.is_open() for w in windows), since)

    def _install(self) -> None:
        """End the app; ``main`` then puts the new version in place and starts it."""
        self.next_version, self._update_ready = (self._update_ready, self.panel.visible), None
        self.quit()

    def _tell_news(self, update: updates.Update | None = None) -> None:
        """A newer version that the app cannot install itself: one tray note per version, a link in Settings."""
        known = updates.available(self.settings)
        if known is None:
            return
        update = update or updates.Update(*known, "", None)
        if not updates.should_notify(update, self.settings["update_notified"]):
            return
        self.settings["update_notified"] = update.version
        note = updates.notification(update)
        log.info("new version %s announced", update.version)
        if self.session is None:
            self.tray.notify(note)
        else:  # never while the user speaks
            self._update_note = note

    def _log_tk_error(self, exc_type, exc, tb) -> None:
        log.error("Tk callback failed", exc_info=(exc_type, exc, tb))

    def quit(self) -> None:
        self._update_ready = None  # "Exit" means exit
        self.waker.stop()
        self.welcome.close()
        self.help.close()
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


def _install(ready: self_update.Ready, show_panel: bool) -> None:
    """The last thing this version does: put the next one in its place (T1.40)."""
    winapi.release_single_instance()
    self_update.hand_over(ready, Path(sys.executable), show_panel)
    logging.shutdown()
    os._exit(0)  # our exe has another name now: Python must not load anything more from it


def main() -> None:
    if sys.argv[1:2] == [self_update.START_CHECK] and len(sys.argv) > 2:  # the version before this one tries us
        os._exit(self_update.start_check(sys.argv[2]))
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
        app = App(self_update.read_start(sys.argv[1:]))
        app.run()
        if app.next_version is not None:
            _install(*app.next_version)
    except Exception as exc:
        log.exception("fatal error")
        winapi.message_box(f"একটি সমস্যা হয়েছে:\n{exc}\n\nবিস্তারিত: {log_path}", APP_NAME, error=True)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
