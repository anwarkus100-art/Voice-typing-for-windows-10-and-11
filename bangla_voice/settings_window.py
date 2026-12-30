"""The Settings window (⚙ on the panel's › row, or the tray menu; owner, T1.15/T1.16, new look T1.26).

Built like the accepted mockup no. 5 (``docs/mockups/T1.26-modern-look.png``, ADR-019): warm off-white,
rounded cards, orange switches. At the very top: "শর্টকাট: [Ctrl] + [Alt]" (T1.24). Then "ভাষা ও লেখা",
"মাইক্রোফোন" (which one, and a test of how well it hears; T1.27), "অ্যাপ" and "সম্পর্কে"; the Donate card
once the bKash number is set. "বন্ধ করুন" and "Developed by A&R Solution BD" (the name is the link)
always stay at the bottom; on a small screen the cards above them scroll.

Every change is posted as the same event the tray menu sends, so both always behave the same way.
Unlike the panel, this window takes keyboard focus, so the app never opens it while the user speaks.
Only the Tk thread may call this class.
"""

from __future__ import annotations

import logging
import os
import tkinter as tk
import webbrowser
from collections.abc import Callable

import pyperclip

from . import APP_NAME, APP_TITLE, __version__, about, autostart, mic_test, panel_art, support, ui_kit, updates, winapi
from .look import ON, WIDTH, look
from .panel_layout import glyph_color
from .settings import INSERT_BUTTONS, LANGUAGE_BUTTONS
from .tray import DIGITS_LABEL, HELP_LABEL, INSERT_MODE_LABEL, LANGUAGE_LABEL

log = logging.getLogger(__name__)
# The panel may leave the screen by itself after speaking (owner, T1.46, ADR-031).
HIDE_TITLE, HIDE_SUB = "কথা শেষে প্যানেল লুকাবে", "Ctrl + Alt চাপলে আবার আসবে"
SWITCHES = ("translate_en", "bangla_digits", "hide_when_done")  # settings shown as a switch


class SettingsWindow:
    """One window at a time; opening it again brings the existing one to the front."""

    def __init__(self, root: tk.Tk, settings: dict, post: Callable[[tuple], None]) -> None:
        self.root = root
        self.settings = settings  # the app's own dict: always shows the current values
        self._post = post
        self.top: tk.Toplevel | None = None
        self.kit: ui_kit.Kit | None = None
        self.switches: dict[str, ui_kit.Switch] = {}
        self.segments: dict[str, ui_kit.Segments] = {}
        self.website_link: tk.Label | None = None  # the company's name in the last line
        self.donate_card: ui_kit.WarmCard | None = None
        self.microphones: list[str] = []
        self._menu_wanted = False  # "বদলান" was clicked: open the menu when the fresh list arrives
        self.testing = False
        self._update_text = ""  # what "এখনই দেখুন" found (T1.40); "" = nothing yet
        self._offer_download = False  # the app could not install the new version itself

    def is_open(self) -> bool:
        return self.top is not None and self.top.winfo_exists()

    def show(self) -> None:
        if self.is_open():
            self.top.deiconify()
            self.top.lift()
            self.top.focus_force()
            self.refresh()
            return
        light = winapi.apps_use_light_theme()
        colors = look(light)
        top = self.top = tk.Toplevel(self.root, bg=colors.window)
        top.withdraw()  # shown when it is complete, so it does not grow before the user's eyes
        top.title(f"{APP_TITLE}: সেটিংস")
        top.resizable(False, False)
        top.attributes("-topmost", True)
        top.protocol("WM_DELETE_WINDOW", self.close)
        self.kit = kit = ui_kit.Kit(top, colors)
        self.switches, self.segments, self.testing = {}, {}, False
        self._card_width = kit.px(WIDTH) - 2 * kit.px(18)

        self.scroller = ui_kit.Scroller(kit, top, kit.px(WIDTH))
        self.scroller.pack(fill="x")
        page = self.scroller.content
        tk.Frame(page, bg=colors.window, height=kit.px(8)).pack()
        self._shortcut(page)
        self._language(page)
        self._microphone(page)
        self._app(page)
        self._about(page)
        self._donate(page)
        tk.Frame(page, bg=colors.window, height=kit.px(6)).pack()
        footer = self._footer(top)

        self.refresh()
        ui_kit.open_on_screen(kit, top, self.scroller, footer, kit.px(WIDTH), light)
        self._post(("mic", "list"))

    # ------------------------------------------------------------ parts
    def _section(self, page: tk.Misc, name: str) -> ui_kit.Card:
        kit = self.kit
        heading = kit.label(page, name, 10, kit.look.sub, "bold")
        heading.pack(anchor="w", padx=kit.px(20), pady=(kit.px(10), kit.px(3)))
        card = ui_kit.Card(kit, page, self._card_width)
        card.pack(padx=kit.px(18), anchor="w")
        return card

    def _switch(self, card: ui_kit.Card, key: str, title: str, sub: str, event: tuple) -> None:
        row = card.row(title, sub, room=50)
        self.switches[key] = self.kit.switch(row.right, lambda: self._post(event))
        self.switches[key].pack()

    def _segments(self, card: ui_kit.Card, key: str, title: str, choices: dict[str, str]) -> None:
        row = card.row(title, room=300)
        self.segments[key] = self.kit.segments(row.right, choices, lambda code: self._post(("tray", key, code)))
        self.segments[key].pack()

    def _shortcut(self, page: tk.Misc) -> None:
        """First thing in the window, in the mic's orange: Ctrl + Alt is the shortcut (owner, T1.24)."""
        card = ui_kit.WarmCard(self.kit, page, self._card_width)
        card.keys(about.SHORTCUT_LABEL, about.SHORTCUT_KEYS, 12)
        card.words(about.SHORTCUT_HINT, 9, self.kit.look.sub)
        card.finish()
        card.pack(padx=self.kit.px(18), anchor="w")

    def _language(self, page: tk.Misc) -> None:
        card = self._section(page, "ভাষা ও লেখা")
        self._segments(card, "language", LANGUAGE_LABEL, LANGUAGE_BUTTONS)
        event = ("tray", "toggle", "translate_en")
        self._switch(card, "translate_en", "বাংলা বলে ইংরেজি লিখুন", "অনুবাদ, পরীক্ষামূলক", event)
        self._switch(card, "bangla_digits", DIGITS_LABEL, "", ("tray", "toggle", "bangla_digits"))
        self._segments(card, "insert_mode", INSERT_MODE_LABEL, INSERT_BUTTONS)

    def _microphone(self, page: tk.Misc) -> None:
        """Which microphone, and "মাইক পরীক্ষা": does the app hear the voice well here? (T1.27)"""
        kit = self.kit
        card = self._section(page, "মাইক্রোফোন")
        row = card.row("কোন মাইক", mic_test.WINDOWS_CHOICE, room=80)
        self.mic_name = row.sub
        self.mic_button = kit.link(row.right, "বদলান", 9, self._choose_microphone)
        self.mic_button.pack()
        row = card.row("মাইক পরীক্ষা", mic_test.READY_TEXT, room=120)
        self.test_words = row.sub
        self.test_button = kit.button(row.right, "পরীক্ষা করুন", self._toggle_test)
        self.test_button.pack()
        self.meter = tk.Canvas(row.left, height=kit.px(6), bg=kit.look.track, bd=0, highlightthickness=0)
        self._meter_bar = self.meter.create_rectangle(0, 0, 0, kit.px(6), fill=kit.look.off, width=0)

    def _app(self, page: tk.Misc) -> None:
        card = self._section(page, "অ্যাপ")
        self._switch(card, "autostart", "Windows চালু হলে নিজে চালু হবে", "", ("tray", "autostart"))
        event = ("tray", "toggle", "hide_when_done")
        self._switch(card, "hide_when_done", HIDE_TITLE, HIDE_SUB, event)
        if not self._update_text:
            news = updates.available(self.settings)  # known from an earlier day
            self._offer_download = news is not None
            self._update_text = updates.state_text("news", news[0]) if news else updates.state_text("")
        row = card.row(updates.NOW_TITLE, self._update_text, room=100)
        self.update_words = row.sub
        self.update_button = self.kit.link(row.right, updates.NOW_WORD, 9, lambda: self._post(("look_for_update",)))
        self.update_button.pack()
        self.download_link = self.kit.link(row.right, updates.DOWNLOAD_WORD, 9, self._open_update_page)
        self.update_state(self._update_text, self._offer_download)
        row = card.row("প্যানেল আগের জায়গায় ফেরান", room=80)
        self.kit.link(row.right, "ফেরান", 9, lambda: self._post(("tray", "reset_panel"))).pack()

    def _about(self, page: tk.Misc) -> None:
        kit, colors = self.kit, self.kit.look
        card = self._section(page, "সম্পর্কে")
        row = card.row(room=0)
        size, font_path = kit.px(38), panel_art.icon_font_path(os.environ.get("WINDIR"))
        art = panel_art.logo(size, kit.px(9), ON, glyph_color(ON), font_path)
        picture = kit.picture(("logo",), lambda: panel_art.on(colors.card, art))
        tk.Label(row.left, image=picture, bg=colors.card, bd=0).pack(side="left", padx=(0, kit.px(10)))
        help_button = kit.button(row.right, HELP_LABEL, lambda: self._post(("tray", "help")))
        help_button.pack()
        words = tk.Frame(row.left, bg=colors.card)
        words.pack(side="left", anchor="w")
        name = tk.Frame(words, bg=colors.card)
        name.pack(anchor="w")
        kit.label(name, APP_NAME, 10, colors.text, "bold").pack(side="left")
        kit.label(name, f" · ভার্সন {__version__}", 10, colors.text).pack(side="left")
        wrap = self._card_width - size - help_button.winfo_reqwidth() - kit.px(60)
        kit.label(words, about.TAGLINE, 9, colors.sub, wrap=wrap).pack(anchor="w")
        row = card.row(room=0)
        kit.label(row.left, about.PRIVACY, 8, colors.sub, wrap=self._card_width - kit.px(34)).pack(anchor="w")

    def _donate(self, page: tk.Misc) -> None:
        """Just above "বন্ধ করুন", in the warm colour of the first card. Hidden until the number is set (ADR-008)."""
        self.donate_card = None
        if not support.donate_enabled():
            return
        kit, colors = self.kit, self.kit.look
        card = self.donate_card = ui_kit.WarmCard(kit, page, self._card_width)
        number = support.BKASH_NUMBER.strip()
        card.words(support.CARD_TITLE, 11, colors.text, "bold", gap=4)
        card.words(support.CARD_TEXT, 9, colors.text, gap=8)
        top = card.y
        card.words(f"bKash:  {number}", 14, colors.orange, "bold", gap=6)
        middle = (top + card.y) // 2 - kit.px(3)
        card.words(support.OPTIONAL, 9, colors.sub)
        card.finish()
        card.config(highlightthickness=0)
        holder = tk.Frame(card, bg=colors.warm_b)
        copy = kit.button(holder, support.COPY, lambda: self._copy_number(copy, number))
        copy.pack()
        card.create_window(self._card_width - card.x, middle, anchor="e", window=holder)
        card.pack(padx=kit.px(18), pady=(kit.px(14), 0), anchor="w")

    def _copy_number(self, button: tk.Label, number: str) -> None:
        try:
            pyperclip.copy(number)
            button.set_text(support.COPIED)
        except pyperclip.PyperclipException:
            log.warning("could not copy the bKash number")
            button.set_text(support.NOT_COPIED)

    def _footer(self, top: tk.Misc) -> tk.Frame:
        """ "বন্ধ করুন" and, last of all, "Developed by A&R Solution BD" with the name as the link (owner, T1.26)."""
        kit, colors = self.kit, self.kit.look
        footer = tk.Frame(top, bg=colors.window)
        footer.pack(fill="x")
        close = kit.button(footer, about.CLOSE_WORD, self.close, strong=True)
        close.pack(anchor="e", padx=kit.px(18), pady=(kit.px(6), 0))
        line = tk.Frame(footer, bg=colors.window)
        line.pack(pady=(kit.px(2), kit.px(10)))
        kit.label(line, about.DEVELOPED_BY + " ", 9, colors.sub).pack(side="left")
        if about.website_enabled():
            self.website_link = kit.link(line, about.COMPANY, 9, self._open_website)
        else:
            self.website_link = kit.label(line, about.COMPANY, 9, colors.sub, "bold")
        self.website_link.pack(side="left")
        return footer

    # ------------------------------------------------------------ state
    def refresh(self) -> None:
        """Show the current settings (after a change here, in the tray menu or on the panel)."""
        if not self.is_open():
            return
        for key, segments in self.segments.items():
            segments.set(self.settings[key])
        for key in SWITCHES:
            # Translation is for Bangla speech only, as in the tray menu.
            enabled = key != "translate_en" or self.settings["language"].startswith("bn")
            self.switches[key].set(self.settings[key], enabled)
        try:
            self.switches["autostart"].set(autostart.is_enabled())
        except OSError:
            log.exception("could not read auto-start")
        self.mic_name.config(text=self.settings["microphone"] or mic_test.WINDOWS_CHOICE)

    # ------------------------------------------------------------ the microphone (T1.27)
    def set_microphones(self, names: list[str] | None) -> None:
        """The list from Windows arrived; None = the microphone is in use, so the known list stays."""
        if names is not None:
            self.microphones = names
        if self._menu_wanted and self.is_open():
            self.top.after_idle(self._microphone_menu)  # not from inside the app's event handling: a menu waits
        self._menu_wanted = False

    def _choose_microphone(self) -> None:
        """ "বদলান": look for microphones afresh (a headset plugged in just now), then show the menu."""
        self._menu_wanted = True
        self._post(("mic", "refresh"))

    def _microphone_menu(self) -> None:
        """A plain Windows menu under "বদলান"."""
        if not self.is_open():
            return
        menu = tk.Menu(self.top, tearoff=False)
        chosen = tk.StringVar(menu, self.settings["microphone"])
        for name in ["", *mic_test.choices(self.microphones, self.settings["microphone"])]:
            menu.add_radiobutton(
                label=name or f"{mic_test.WINDOWS_CHOICE} (প্রস্তাবিত)",
                value=name,
                variable=chosen,
                command=lambda name=name: self._post(("mic", "choose", name)),
            )
        menu.tk_popup(self.mic_button.winfo_rootx(), self.mic_button.winfo_rooty() + self.mic_button.winfo_height())

    def _toggle_test(self) -> None:
        self._post(("mic", "stop_test" if self.testing else "test"))

    def test_started(self) -> None:
        if not self.is_open():
            return
        self.testing = True
        self.test_button.set_text("থামান")
        self.kit.write(self.test_words, mic_test.START_TEXT)
        self.meter.pack(fill="x", pady=(self.kit.px(5), self.kit.px(2)))
        self.test_level(0.0, False)

    def test_level(self, level: float, hearing: bool) -> None:
        """The bar follows the sound; orange while the app hears a voice, grey for other sounds."""
        if self.is_open() and self.testing:
            width = round(self.meter.winfo_width() * level)
            self.meter.coords(self._meter_bar, 0, 0, width, self.kit.px(6))
            self.meter.itemconfig(self._meter_bar, fill=ON if hearing else self.kit.look.off)

    def test_ended(self, verdict: str | None) -> None:
        """Say in one sentence what the test found; None = it was stopped."""
        if not self.is_open():
            return
        self.testing = False
        self.test_button.set_text("পরীক্ষা করুন")
        self.meter.pack_forget()
        self.kit.write(self.test_words, mic_test.TEXTS.get(verdict, mic_test.READY_TEXT))

    # ------------------------------------------------------------ a new version (T1.40)
    def update_state(self, text: str, offer: bool = False) -> None:
        """What is happening right now, next to "এখনই দেখুন". ``offer``: a download link, when the app can't do it."""
        self._update_text, self._offer_download = text, offer
        if not self.is_open():
            return
        self.kit.write(self.update_words, text)
        if offer:
            self.download_link.pack(anchor="e")
        else:
            self.download_link.pack_forget()

    # ------------------------------------------------------------ links
    def _open_update_page(self) -> None:
        news = updates.available(self.settings)  # https and an allowed site, checked again right before opening
        if news is not None:
            webbrowser.open(news[1])  # the page in the browser, for when the app could not install it itself

    def _open_website(self) -> None:
        if about.website_enabled():  # https only, checked again right before opening
            webbrowser.open(about.WEBSITE_URL)

    def texts(self) -> list[str]:
        """Every piece of text in the window, from top to bottom (the smoke test checks it)."""
        return ui_kit.texts(self.top) if self.is_open() else []

    def close(self) -> None:
        if self.testing:
            self.testing = False
            self._post(("mic", "stop_test"))  # never keep the microphone open behind a closed window
        self._menu_wanted = False
        if self.is_open():
            self.top.destroy()
            ui_kit.free_pictures(self.root)
        self.top = self.kit = None
        self.switches, self.segments = {}, {}
