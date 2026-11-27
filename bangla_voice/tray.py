"""System-tray icon and menu (pystray). Menu clicks are posted as events."""

from __future__ import annotations

import logging
from collections.abc import Callable

import pystray

from . import autostart
from .icon import make_icon
from .settings import INSERT_MODES, LANGUAGES

log = logging.getLogger(__name__)

TOOLTIP = "বাংলা ভয়েস টাইপিং — Ctrl + Alt চাপুন"


class Tray:
    def __init__(self, settings: dict, post: Callable[[tuple], None]) -> None:
        self.settings = settings  # shared dict, read for check marks
        self._post = post
        self.icon = pystray.Icon("BanglaVoiceTyping", make_icon(64), TOOLTIP, self._menu())

    def _menu(self) -> pystray.Menu:
        item, Menu = pystray.MenuItem, pystray.Menu
        post = self._post

        def language_item(code: str, label: str) -> pystray.MenuItem:
            return item(
                label,
                lambda icon, it: post(("tray", "language", code)),
                checked=lambda it: self.settings["language"] == code,
                radio=True,
            )

        def mode_item(code: str, label: str) -> pystray.MenuItem:
            return item(
                label,
                lambda icon, it: post(("tray", "insert_mode", code)),
                checked=lambda it: self.settings["insert_mode"] == code,
                radio=True,
            )

        return Menu(
            item("বলা শুরু করুন  (Ctrl + Alt)", lambda icon, it: post(("tray", "start")), default=True),
            Menu.SEPARATOR,
            item("ভাষা (Language)", Menu(*(language_item(code, label) for code, label in LANGUAGES.items()))),
            item("লেখার পদ্ধতি", Menu(*(mode_item(code, label) for code, label in INSERT_MODES.items()))),
            item(
                "সংখ্যা বাংলায় লিখুন (১২৩)",
                lambda icon, it: post(("tray", "toggle", "bangla_digits")),
                checked=lambda it: self.settings["bangla_digits"],
            ),
            item(
                "Windows চালু হলে নিজে চালু হবে",
                lambda icon, it: post(("tray", "autostart")),
                checked=lambda it: autostart.is_enabled(),
            ),
            Menu.SEPARATOR,
            item("কিভাবে ব্যবহার করবেন", lambda icon, it: post(("tray", "help"))),
            item("বন্ধ করুন (Exit)", lambda icon, it: post(("tray", "quit"))),
        )

    def start(self) -> None:
        self.icon.run_detached()

    def refresh(self) -> None:
        try:
            self.icon.update_menu()
        except Exception:
            log.exception("tray menu update failed")

    def notify(self, message: str, title: str = "বাংলা ভয়েস টাইপিং") -> None:
        try:
            self.icon.notify(message, title)
        except Exception:
            log.exception("tray notification failed")

    def stop(self) -> None:
        try:
            self.icon.stop()  # the pystray thread is not a daemon: must be stopped
        except Exception:
            log.exception("tray stop failed")
