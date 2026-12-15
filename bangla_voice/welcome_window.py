"""Teach the shortcut at once (owner, T1.24, ADR-016).

* ``shortcut_keys``: the keys [Ctrl] + [Alt], bold white on the mic's orange. Used by the
  welcome window and at the very top of the Settings window, so both look the same.
* ``WelcomeWindow``: shown once, on a new user's first launch, instead of the tray
  notification that Windows often hides (Do not disturb) or removes after a few seconds.

Only the Tk thread may call this module.
"""

from __future__ import annotations

import sys
import tkinter as tk

from . import APP_TITLE, about
from .panel_layout import MIC_COLOR, glyph_color

FONT = "Nirmala UI" if sys.platform == "win32" else "TkDefaultFont"
WRAP = 380


def shortcut_keys(parent: tk.Misc, size: int = 12) -> tk.Frame:
    """[Ctrl] + [Alt] as orange keys with white bold letters (contrast 4.5:1, like the mic)."""
    row = tk.Frame(parent)
    for index, key in enumerate(about.SHORTCUT_KEYS):
        if index:
            tk.Label(row, text="+", font=(FONT, size, "bold")).pack(side="left", padx=round(size * 0.5))
        tk.Label(
            row,
            text=key,
            font=(FONT, size, "bold"),
            bg=MIC_COLOR,
            fg=glyph_color(MIC_COLOR),
            padx=round(size * 0.8),
            pady=round(size * 0.2),
            bd=0,
        ).pack(side="left")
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
        for line in about.WELCOME_LINES:
            tk.Label(top, text=line, font=(FONT, 10), wraplength=WRAP, justify="left").pack(padx=24, anchor="w")
        tk.Button(top, text=about.WELCOME_OK, font=(FONT, 10), width=12, command=self.close).pack(pady=(16, 18))
        top.protocol("WM_DELETE_WINDOW", self.close)
        top.update_idletasks()
        x = (top.winfo_screenwidth() - top.winfo_width()) // 2
        y = max(0, (top.winfo_screenheight() - top.winfo_height()) // 3)
        top.geometry(f"+{x}+{y}")

    def texts(self) -> list[str]:
        """Every piece of text in the window (the smoke test checks it with this)."""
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
