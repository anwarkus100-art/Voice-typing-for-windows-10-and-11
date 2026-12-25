"""Teach the shortcut at once (owner, T1.24, ADR-016).

* ``shortcut_keys``: the keys [Ctrl] + [Alt], bold white on the mic's orange. Used by the
  welcome window and at the very top of the Settings window, so both look the same.
* ``WelcomeWindow``: shown once, on a new user's first launch, instead of the tray
  notification that Windows often hides (Do not disturb) or removes after a few seconds.

Only the Tk thread may call this module.
"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from PIL import ImageTk

from . import APP_TITLE, about, panel_art
from .look import KEY_SHADE, ON, fit_lines
from .panel_layout import glyph_color
from .ui_kit import FONT, texts

WRAP = 380


def shortcut_keys(parent: tk.Misc, size: int = 12) -> tk.Frame:
    """[Ctrl] + [Alt] as orange keys with white bold letters (contrast 4.5:1, like the mic)."""
    row = tk.Frame(parent)
    background = "#{:02x}{:02x}{:02x}".format(*(value // 257 for value in row.winfo_rgb(row.cget("bg"))))
    font = tkfont.Font(parent, family=FONT, size=size, weight="bold")
    height = round(font.metrics("linespace") * 1.25)
    for index, key in enumerate(about.SHORTCUT_KEYS):
        if index:
            tk.Label(row, text="+", font=font).pack(side="left", padx=round(size * 0.5))
        width = font.measure(key) + round(size * 2.2)
        cap = panel_art.key_cap(width, height, round(height * 0.2), ON, KEY_SHADE, max(2, height // 14))
        label = tk.Label(row, text=key, font=font, fg=glyph_color(ON), compound="center", bd=0, padx=0, pady=0)
        label.picture = ImageTk.PhotoImage(panel_art.on(background, cap), master=parent)  # keeps it alive
        label.config(image=label.picture)
        label.pack(side="left")
    return row


class WelcomeWindow:
    """One window; Ctrl + Alt or "বুঝেছি" closes it."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.top: tk.Toplevel | None = None

    def is_open(self) -> bool:
        return self.top is not None and self.top.winfo_exists()

    def show(self) -> None:
        if self.is_open():
            self.top.lift()
            return
        top = self.top = tk.Toplevel(self.root)
        top.title(APP_TITLE)
        top.resizable(False, False)
        top.attributes("-topmost", True)
        tk.Label(top, text=about.WELCOME_HEADING, font=(FONT, 14, "bold")).pack(padx=24, pady=(20, 12))
        shortcut_keys(top, size=20).pack(pady=(0, 14))
        measure = tkfont.Font(top, font=(FONT, 10)).measure
        for line in about.WELCOME_LINES:
            line = fit_lines(line, WRAP, measure)
            tk.Label(top, text=line, font=(FONT, 10), wraplength=WRAP, justify="left").pack(padx=24, anchor="w")
        tk.Button(top, text=about.WELCOME_OK, font=(FONT, 10), width=12, command=self.close).pack(pady=(16, 18))
        top.protocol("WM_DELETE_WINDOW", self.close)
        top.update_idletasks()
        x = (top.winfo_screenwidth() - top.winfo_width()) // 2
        y = max(0, (top.winfo_screenheight() - top.winfo_height()) // 3)
        top.geometry(f"+{x}+{y}")

    def texts(self) -> list[str]:
        """Every piece of text in the window (the smoke test checks it with this)."""
        return texts(self.top) if self.is_open() else []

    def close(self) -> None:
        if self.is_open():
            self.top.destroy()
        self.top = None
