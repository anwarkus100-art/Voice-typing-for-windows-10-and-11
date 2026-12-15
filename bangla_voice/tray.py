"""System-tray icon and menu (pystray). Menu clicks are posted as events."""

from __future__ import annotations

import logging
from collections.abc import Callable

import pystray

from . import APP_NAME, APP_NAME_EN, APP_TAGLINE, autostart, support
from .icon import make_icon
from .settings import INSERT_MODES, LANGUAGES

log = logging.getLogger(__name__)

TOOLTIP = f"{APP_NAME} ({APP_NAME_EN}) — {APP_TAGLINE}: Ctrl + Alt চাপুন"
# Shared with the settings window, so both say the same thing.
LANGUAGE_LABEL = "ভাষা (Language)"
TRANSLATE_LABEL = "বাংলা বলে ইংরেজি লিখুন (অনুবাদ, পরীক্ষামূলক)"
INSERT_MODE_LABEL = "লেখার পদ্ধতি"
DIGITS_LABEL = "সংখ্যা বাংলায় লিখুন (১২৩)"
AUTOSTART_LABEL = "Windows চালু হলে নিজে চালু হবে"
RESET_PANEL_LABEL = "প্যানেল আগের জায়গায় ফেরাও (নিচে ডান কোণে)"
SETTINGS_LABEL = "সেটিংস ও সম্পর্কে (Settings, About)"
HELP_LABEL = "কিভাবে ব্যবহার করবেন"


class Tray:
    def __init__(self, settings: dict, post: Callable[[tuple], None]) -> None:
        self.settings = settings  # shared dict, read for check marks
        self._post = post
        # "BanglaVoiceTyping" is an internal id; users see TOOLTIP and APP_NAME.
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
            item(LANGUAGE_LABEL, Menu(*(language_item(code, label) for code, label in LANGUAGES.items()))),
            item(
                TRANSLATE_LABEL,
                lambda icon, it: post(("tray", "toggle", "translate_en")),
                checked=lambda it: self.settings["translate_en"],
                enabled=lambda it: self.settings["language"].startswith("bn"),  # Bangla speech only
            ),
            item(INSERT_MODE_LABEL, Menu(*(mode_item(code, label) for code, label in INSERT_MODES.items()))),
            item(
                DIGITS_LABEL,
                lambda icon, it: post(("tray", "toggle", "bangla_digits")),
                checked=lambda it: self.settings["bangla_digits"],
            ),
            item(
                AUTOSTART_LABEL,
                lambda icon, it: post(("tray", "autostart")),
                checked=lambda it: autostart.is_enabled(),
            ),
            item(RESET_PANEL_LABEL, lambda icon, it: post(("tray", "reset_panel"))),
            Menu.SEPARATOR,
            item(SETTINGS_LABEL, lambda icon, it: post(("tray", "settings"))),
            item(HELP_LABEL, lambda icon, it: post(("tray", "help"))),
            item(
                support.MENU_LABEL,
                lambda icon, it: post(("tray", "donate")),
                visible=support.donate_enabled(),  # hidden until the owner sets BKASH_NUMBER
            ),
            item("বন্ধ করুন (Exit)", lambda icon, it: post(("tray", "quit"))),
        )

    def start(self) -> None:
        self.icon.run_detached()

    def refresh(self) -> None:
        try:
            self.icon.update_menu()
        except Exception:
            log.exception("tray menu update failed")

    def notify(self, message: str, title: str = APP_NAME) -> None:
        try:
            self.icon.notify(message, title)
        except Exception:
            log.exception("tray notification failed")

    def stop(self) -> None:
        try:
            self.icon.stop()  # the pystray thread is not a daemon: must be stopped
        except Exception:
            log.exception("tray stop failed")
