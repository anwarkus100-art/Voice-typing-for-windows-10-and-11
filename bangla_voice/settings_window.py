"""The Settings window (⚙ on the panel's › row, or the tray menu; owner, T1.15/T1.16).

At the very top, bold and orange: "শর্টকাট: [Ctrl] + [Alt]" (owner, T1.24). Then two parts:
"সাধারণ" (the same options as the tray menu, plus the update news switch, T1.22) and
"সম্পর্কে" (About: version, A&R Solution BD. with the website, a new version if one is known,
privacy, help and Donate). Every change is posted
as the same event the tray menu sends, so both always behave the same way. Unlike the
panel, this window takes keyboard focus, so the app never opens it while the user speaks.
Only the Tk thread may call this class.
"""

from __future__ import annotations

import logging
import sys
import tkinter as tk
import webbrowser
from collections.abc import Callable

from . import APP_TITLE, about, autostart, support, updates
from .settings import INSERT_MODES, LANGUAGES
from .tray import (
    AUTOSTART_LABEL,
    DIGITS_LABEL,
    HELP_LABEL,
    INSERT_MODE_LABEL,
    LANGUAGE_LABEL,
    RESET_PANEL_LABEL,
    TRANSLATE_LABEL,
)
from .welcome_window import shortcut_keys

log = logging.getLogger(__name__)
FONT = "Nirmala UI" if sys.platform == "win32" else "TkDefaultFont"
LINK_COLOR = "#0067c0"
WRAP = 380


class SettingsWindow:
    """One window at a time; opening it again brings the existing one to the front."""

    def __init__(self, root: tk.Tk, settings: dict, post: Callable[[tuple], None]) -> None:
        self.root = root
        self.settings = settings  # the app's own dict: always shows the current values
        self._post = post
        self.top: tk.Toplevel | None = None
        self._vars: dict[str, tk.Variable] = {}
        self._translate_box: tk.Checkbutton | None = None
        self.website_link: tk.Label | None = None  # the smoke test checks it sits next to the company

    def is_open(self) -> bool:
        return self.top is not None and self.top.winfo_exists()

    def show(self) -> None:
        if self.is_open():
            self.top.deiconify()
            self.top.lift()
            self.top.focus_force()
            self.refresh()
            return
        top = self.top = tk.Toplevel(self.root)
        top.title(f"{APP_TITLE}: সেটিংস")
        top.resizable(False, False)
        top.attributes("-topmost", True)
        self._vars = {
            "language": tk.StringVar(top),
            "insert_mode": tk.StringVar(top),
            "translate_en": tk.BooleanVar(top),
            "bangla_digits": tk.BooleanVar(top),
            "autostart": tk.BooleanVar(top),
            "update_check": tk.BooleanVar(top),
        }
        body = tk.Frame(top)
        body.pack(padx=20, pady=(14, 6), fill="x")
        self._shortcut(body)
        self._general(body)
        self._about(body)
        tk.Button(top, text="বন্ধ করুন", font=(FONT, 10), width=12, command=self.close).pack(pady=(4, 16))
        self.refresh()
        top.update_idletasks()
        x = (top.winfo_screenwidth() - top.winfo_width()) // 2
        y = max(0, (top.winfo_screenheight() - top.winfo_height()) // 3)
        top.geometry(f"+{x}+{y}")
        top.focus_force()

    # ------------------------------------------------------------ parts
    def _heading(self, parent: tk.Misc, text: str, first: bool = False) -> None:
        tk.Label(parent, text=text, font=(FONT, 12, "bold")).pack(anchor="w", pady=(0 if first else 14, 4))

    def _shortcut(self, parent: tk.Misc) -> None:
        """First thing in the window, bold, in the mic's orange: Ctrl + Alt is the shortcut (owner, T1.24)."""
        box = tk.Frame(parent)
        box.pack(anchor="w", fill="x")
        row = tk.Frame(box)
        row.pack(anchor="w")
        tk.Label(row, text=about.SHORTCUT_LABEL, font=(FONT, 12, "bold")).pack(side="left", padx=(0, 8))
        shortcut_keys(row, size=12).pack(side="left")
        tk.Label(box, text=about.SHORTCUT_HINT, font=(FONT, 10)).pack(anchor="w", pady=(4, 0))

    def _general(self, parent: tk.Misc) -> None:
        post, var = self._post, self._vars
        self._heading(parent, "সাধারণ")
        tk.Label(parent, text=LANGUAGE_LABEL, font=(FONT, 10)).pack(anchor="w")
        for code, label in LANGUAGES.items():
            tk.Radiobutton(
                parent,
                text=label,
                value=code,
                variable=var["language"],
                font=(FONT, 10),
                command=lambda code=code: post(("tray", "language", code)),
            ).pack(anchor="w", padx=(14, 0))
        self._translate_box = self._check(parent, TRANSLATE_LABEL, "translate_en", ("tray", "toggle", "translate_en"))
        self._check(parent, DIGITS_LABEL, "bangla_digits", ("tray", "toggle", "bangla_digits"))
        tk.Label(parent, text=INSERT_MODE_LABEL, font=(FONT, 10)).pack(anchor="w", pady=(6, 0))
        for code, label in INSERT_MODES.items():
            tk.Radiobutton(
                parent,
                text=label,
                value=code,
                variable=var["insert_mode"],
                font=(FONT, 10),
                command=lambda code=code: post(("tray", "insert_mode", code)),
            ).pack(anchor="w", padx=(14, 0))
        self._check(parent, AUTOSTART_LABEL, "autostart", ("tray", "autostart"))
        self._check(parent, updates.CHECK_LABEL, "update_check", ("tray", "toggle", "update_check"))
        tk.Button(parent, text=RESET_PANEL_LABEL, font=(FONT, 9), command=lambda: post(("tray", "reset_panel"))).pack(
            anchor="w", pady=(6, 0)
        )

    def _check(self, parent: tk.Misc, text: str, key: str, event: tuple) -> tk.Checkbutton:
        box = tk.Checkbutton(
            parent, text=text, variable=self._vars[key], font=(FONT, 10), command=lambda: self._post(event)
        )
        box.pack(anchor="w", pady=(4, 0))
        return box

    def _about(self, parent: tk.Misc) -> None:
        self._heading(parent, "সম্পর্কে (About)")
        tk.Label(parent, text=f"{about.TITLE} · {about.VERSION_LINE}", font=(FONT, 10, "bold")).pack(anchor="w")
        tk.Label(parent, text=about.TAGLINE, font=(FONT, 10)).pack(anchor="w")
        # "A&R Solution BD." in bold with the website right next to it (owner, T1.21).
        made_by = tk.Frame(parent)
        made_by.pack(anchor="w", pady=(4, 0))
        tk.Label(made_by, text=about.MADE_BY_PREFIX, font=(FONT, 10)).pack(side="left")
        tk.Label(made_by, text=about.COMPANY, font=(FONT, 10, "bold")).pack(side="left")
        if about.website_enabled():
            tk.Label(made_by, text="·", font=(FONT, 10)).pack(side="left", padx=4)
            link = tk.Label(
                made_by,
                text=about.website_label(about.WEBSITE_URL),
                font=(FONT, 10, "underline"),
                fg=LINK_COLOR,
                cursor="hand2",
            )
            link.pack(side="left")
            link.bind("<Button-1>", lambda _e: self._open_website())
            self.website_link = link
        news = updates.available(self.settings)
        if news is not None:  # the owner's website named a newer version (T1.22)
            line = tk.Label(
                parent,
                text=f"{updates.SETTINGS_LINE.format(version=news[0])} · {updates.DOWNLOAD_WORD}",
                font=(FONT, 10, "bold underline"),
                fg=LINK_COLOR,
                cursor="hand2",
            )
            line.pack(anchor="w", pady=(4, 0))
            line.bind("<Button-1>", lambda _e: self._open_update_page())
        tk.Label(parent, text=about.PRIVACY, font=(FONT, 9), fg="#5c5c5c", wraplength=WRAP, justify="left").pack(
            anchor="w", pady=(6, 0)
        )
        buttons = tk.Frame(parent)
        buttons.pack(anchor="w", pady=(8, 0))
        tk.Button(buttons, text=HELP_LABEL, font=(FONT, 9), command=lambda: self._post(("tray", "help"))).pack(
            side="left"
        )
        if support.donate_enabled():  # hidden until the owner sets the bKash number (ADR-008)
            tk.Button(
                buttons, text=support.MENU_LABEL, font=(FONT, 9), command=lambda: self._post(("tray", "donate"))
            ).pack(side="left", padx=(8, 0))

    # ------------------------------------------------------------ state
    def refresh(self) -> None:
        """Show the current settings (after a change here, in the tray menu or on the panel)."""
        if not self.is_open():
            return
        for key in ("language", "insert_mode", "translate_en", "bangla_digits", "update_check"):
            self._vars[key].set(self.settings[key])
        try:
            self._vars["autostart"].set(autostart.is_enabled())
        except OSError:
            log.exception("could not read auto-start")
        if self._translate_box is not None:  # Bangla speech only, as in the tray menu
            self._translate_box.config(state="normal" if self.settings["language"].startswith("bn") else "disabled")

    def _open_update_page(self) -> None:
        news = updates.available(self.settings)  # https and an allowed site, checked again right before opening
        if news is not None:
            webbrowser.open(news[1])  # only the page; the app never downloads anything itself

    def _open_website(self) -> None:
        if about.website_enabled():  # https only, checked again right before opening
            webbrowser.open(about.WEBSITE_URL)

    def texts(self) -> list[str]:
        """Every piece of text in the window (the smoke test checks the About section with this)."""
        found: list[str] = []

        def walk(widget: tk.Misc) -> None:
            try:
                text = widget.cget("text")
            except tk.TclError:
                text = ""
            if text:
                found.append(str(text))
            for child in widget.winfo_children():
                walk(child)

        if self.is_open():
            walk(self.top)
        return found

    def close(self) -> None:
        if self.is_open():
            self.top.destroy()
        self.top = None
