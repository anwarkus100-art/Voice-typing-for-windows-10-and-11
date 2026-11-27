"""The small floating voice-typing panel (like Win + H), bottom centre of the screen.

It never takes keyboard focus, so the cursor stays in the app you are typing in.
"""

from __future__ import annotations

import sys
import tkinter as tk
from typing import Callable

from . import winapi

FONT = "Nirmala UI" if sys.platform == "win32" else "TkDefaultFont"
BG = "#202124"
FG = "#ffffff"
SUB = "#bdc1c6"
HINT = "#9aa0a6"
COLORS = {
    "listening": "#1a7f55",  # green: waiting for you to speak
    "hearing": "#d93025",  # red: hearing speech
    "processing": "#e37400",  # amber: finishing typing
    "error": "#5f6368",
}
TITLES = {
    "listening": "এখন বলুন…",
    "hearing": "শুনছি…",
    "processing": "লিখছি…",
}


class Panel:
    WIDTH, HEIGHT = 420, 96

    def __init__(self, root: tk.Tk, on_finish: Callable[[], None], on_cancel: Callable[[], None]) -> None:
        self.root = root
        self.scale = max(1.0, root.winfo_fpixels("1i") / 96.0)
        self.state = "listening"
        self.visible = False
        self._level = 0.0
        self._shown_level = 0.0
        self._hide_job: str | None = None
        self._hwnd = 0

        root.title("Bangla Voice Typing")
        root.configure(bg=BG)
        root.overrideredirect(True)
        root.attributes("-topmost", True)

        size = self._px(64)
        self.canvas = tk.Canvas(root, width=size, height=size, bg=BG, highlightthickness=0)
        self.canvas.grid(row=0, column=0, rowspan=3, padx=(self._px(14), self._px(10)), pady=self._px(14))
        self.title = tk.Label(root, text="", font=(FONT, 13, "bold"), fg=FG, bg=BG, anchor="w")
        self.title.grid(row=0, column=1, sticky="w", pady=(self._px(10), 0))
        self.preview = tk.Label(
            root, text="", font=(FONT, 10), fg=SUB, bg=BG, anchor="w", justify="left", wraplength=self._px(290)
        )
        self.preview.grid(row=1, column=1, sticky="w")
        self.hint = tk.Label(root, text="Enter = শেষ   ·   Esc = বাতিল", font=(FONT, 9), fg=HINT, bg=BG, anchor="w")
        self.hint.grid(row=2, column=1, sticky="w", pady=(0, self._px(8)))
        close = tk.Label(root, text="✕", font=(FONT, 11), fg=HINT, bg=BG, cursor="hand2")
        close.grid(row=0, column=2, sticky="ne", padx=self._px(10), pady=self._px(6))
        close.bind("<Button-1>", lambda _e: on_cancel())
        for widget in (self.canvas, self.title, self.preview):
            widget.bind("<Button-1>", lambda _e: on_finish())  # click panel = done
        root.columnconfigure(1, weight=1)

        self._prepare_native()
        self._animate()

    def _px(self, value: float) -> int:
        return int(round(value * self.scale))

    def _prepare_native(self) -> None:
        """Map the window once off-screen, make it a no-focus overlay, then hide it."""
        width, height = self._px(self.WIDTH), self._px(self.HEIGHT)
        self.root.geometry(f"{width}x{height}+-10000+-10000")
        if not winapi.IS_WINDOWS:
            self.root.withdraw()
            return
        self.root.update()
        try:
            self._hwnd = int(self.root.wm_frame(), 16)
        except (tk.TclError, ValueError):
            self._hwnd = 0
        winapi.make_overlay(self._hwnd)
        winapi.hide(self._hwnd)

    def _place(self) -> tuple[int, int, int, int]:
        width, height = self._px(self.WIDTH), self._px(self.HEIGHT)
        area = winapi.work_area()
        if area:
            left, _top, right, bottom = area
        else:
            left, right, bottom = 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        x = left + (right - left - width) // 2
        y = bottom - height - self._px(24)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        return x, y, width, height

    # ------------------------------------------------------------ public API
    def show(self) -> None:
        self._cancel_hide()
        self.set_state("listening")
        self.preview.config(text="")
        self.hint.grid()
        x, y, width, height = self._place()
        if self._hwnd:
            self.root.update_idletasks()
            winapi.show_no_activate(self._hwnd, x, y, width, height)
        else:
            self.root.deiconify()
        self.visible = True

    def hide(self, delay_ms: int = 0) -> None:
        self._cancel_hide()
        if delay_ms:
            self._hide_job = self.root.after(delay_ms, self.hide)
            return
        if self._hwnd:
            winapi.hide(self._hwnd)
        else:
            self.root.withdraw()
        self.visible = False

    def set_state(self, state: str) -> None:
        self.state = state
        if state in TITLES:
            self.title.config(text=TITLES[state])

    def set_level(self, level: float) -> None:
        self._level = level

    def set_preview(self, text: str) -> None:
        if len(text) > 70:
            text = "…" + text[-69:]
        self.preview.config(text=text)

    def show_error(self, message: str, hide_after_ms: int = 4000) -> None:
        if not self.visible:
            self.show()
        self.state = "error"
        first_line, _, rest = message.partition("\n")
        self.title.config(text=first_line)
        self.preview.config(text=rest.strip("()"))
        self.hint.grid_remove()
        self.hide(hide_after_ms)

    # ------------------------------------------------------------ drawing
    def _cancel_hide(self) -> None:
        if self._hide_job:
            self.root.after_cancel(self._hide_job)
            self._hide_job = None

    def _animate(self) -> None:
        if self.visible:
            target = self._level if self.state == "hearing" else 0.0
            self._shown_level += (target - self._shown_level) * 0.35
            self._draw()
        self.root.after(40, self._animate)

    def _draw(self) -> None:
        c, s = self.canvas, self.scale
        c.delete("all")
        mid = 32 * s
        color = COLORS.get(self.state, COLORS["listening"])
        ring = (22 + 9 * self._shown_level) * s
        if self.state == "hearing":
            c.create_oval(mid - ring, mid - ring, mid + ring, mid + ring, fill="", outline=color, width=2 * s)
        r = 21 * s
        c.create_oval(mid - r, mid - r, mid + r, mid + r, fill=color, outline="")

        def box(x0: float, y0: float, x1: float, y1: float) -> tuple[float, float, float, float]:
            return (x0 * s, y0 * s, x1 * s, y1 * s)

        c.create_oval(*box(27, 18, 37, 28), fill=FG, outline="")  # mic head (capsule)
        c.create_rectangle(*box(27, 23, 37, 32), fill=FG, outline="")
        c.create_oval(*box(27, 27, 37, 37), fill=FG, outline="")
        c.create_arc(*box(23, 24, 41, 41), start=180, extent=180, style="arc", outline=FG, width=2 * s)
        c.create_line(*box(32, 41, 32, 45), fill=FG, width=2 * s)
        c.create_line(*box(28, 45, 36, 45), fill=FG, width=2 * s)
