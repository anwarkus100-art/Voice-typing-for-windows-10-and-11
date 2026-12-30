"""The small "Support (Donate)" window opened from the tray menu (ADR-008)."""

from __future__ import annotations

import logging
import sys
import tkinter as tk

import pyperclip

from . import support, ui_kit

log = logging.getLogger(__name__)
FONT = "Nirmala UI" if sys.platform == "win32" else "TkDefaultFont"


class DonateWindow:
    """One window at a time; opening it again brings the existing one to the front."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.top: tk.Toplevel | None = None

    def is_open(self) -> bool:
        return self.top is not None and self.top.winfo_exists()

    def show(self, number: str) -> None:
        if self.is_open():
            self.top.deiconify()
            self.top.lift()
            self.top.focus_force()
            return
        top = self.top = tk.Toplevel(self.root)
        top.title(support.TITLE)
        ui_kit.set_window_icon(top)
        top.resizable(False, False)
        top.attributes("-topmost", True)
        pad = {"padx": 20, "pady": (0, 10)}
        tk.Label(top, text=support.MESSAGE, font=(FONT, 11), wraplength=360, justify="left").pack(
            padx=20, pady=(18, 10), anchor="w"
        )
        row = tk.Frame(top)
        row.pack(**pad, anchor="w")
        tk.Label(row, text="bKash:", font=(FONT, 12)).pack(side="left")
        tk.Label(row, text=number, font=(FONT, 16, "bold")).pack(side="left", padx=(6, 12))
        copy = tk.Button(row, text="কপি", font=(FONT, 10), width=10)
        copy.config(command=lambda: self._copy(number, copy))
        copy.pack(side="left")
        tk.Label(top, text=support.STEPS, font=(FONT, 9), wraplength=360, justify="left").pack(**pad, anchor="w")
        tk.Label(top, text=support.OPTIONAL, font=(FONT, 9), fg="#5c5c5c").pack(**pad, anchor="w")
        tk.Button(top, text="বন্ধ করুন", font=(FONT, 10), width=12, command=top.destroy).pack(pady=(4, 16))
        top.update_idletasks()
        x = (top.winfo_screenwidth() - top.winfo_width()) // 2
        y = (top.winfo_screenheight() - top.winfo_height()) // 3
        top.geometry(f"+{x}+{y}")
        top.focus_force()

    def _copy(self, number: str, button: tk.Button) -> None:
        try:
            pyperclip.copy(number)
            button.config(text="কপি হয়েছে ✓")
        except pyperclip.PyperclipException:
            log.warning("could not copy the bKash number")
            button.config(text="কপি হয়নি")

    def close(self) -> None:
        if self.is_open():
            self.top.destroy()
        self.top = None
