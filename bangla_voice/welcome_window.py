"""Teach the shortcut at once (owner, T1.24, ADR-016).

``WelcomeWindow`` is shown once, on a new user's first launch, instead of the tray notification that Windows
often hides (Do not disturb) or removes after a few seconds. The keys [Ctrl] + [Alt] stand large in the mic's
orange. It has the warm off-white look of Settings and the help, dark when Windows is dark (T1.48).

Only the Tk thread may call this module.
"""

from __future__ import annotations

import tkinter as tk

from . import APP_TITLE, about, panel_art, ui_kit, winapi
from .look import KEY_SHADE, ON, WELCOME_WIDTH, look
from .panel_layout import glyph_color


def shortcut_keys(kit: ui_kit.Kit, parent: tk.Misc, size: int) -> tk.Frame:
    """[Ctrl] + [Alt] as orange keys with white bold letters (contrast 4.5:1, like the mic)."""
    background, font = str(parent.cget("bg")), kit.font(size, "bold")
    row = tk.Frame(parent, bg=background)
    height = round(font.metrics("linespace") * 1.25)
    for index, name in enumerate(about.SHORTCUT_KEYS):
        if index:
            kit.label(row, "+", size, kit.look.text, "bold").pack(side="left", padx=kit.px(size * 0.5))
        width = font.measure(name) + 2 * kit.px(size)
        cap = panel_art.key_cap(width, height, kit.px(size * 0.35), ON, KEY_SHADE, max(2, height // 14))
        picture = kit.picture(("welcome", name), lambda cap=cap: panel_art.on(background, cap))
        label = tk.Label(row, text=name, font=font, fg=glyph_color(ON), bg=background, image=picture, bd=0)
        label.config(compound="center", padx=0, pady=0)
        label.pack(side="left")
    return row


class WelcomeWindow:
    """One window; Ctrl + Alt, "বুঝেছি", Enter or Esc closes it."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.top: tk.Toplevel | None = None

    def is_open(self) -> bool:
        return self.top is not None and self.top.winfo_exists()

    def show(self) -> None:
        if self.is_open():
            self.top.lift()
            return
        light = winapi.apps_use_light_theme()
        colors = look(light)
        top = self.top = tk.Toplevel(self.root, bg=colors.window)
        top.withdraw()  # shown when it is complete
        top.title(APP_TITLE)
        top.resizable(False, False)
        top.attributes("-topmost", True)
        top.protocol("WM_DELETE_WINDOW", self.close)
        kit = ui_kit.Kit(top, colors)
        margin = kit.px(18)
        inner = kit.px(WELCOME_WIDTH) - 2 * margin

        scroller = ui_kit.Scroller(kit, top, kit.px(WELCOME_WIDTH))
        scroller.pack(fill="x")
        page = scroller.content
        kit.label(page, about.WELCOME_HEADING, 15, colors.text, "bold").pack(pady=(kit.px(16), kit.px(12)))
        shortcut_keys(kit, page, 20).pack(pady=(0, kit.px(16)))
        card = ui_kit.Card(kit, page, inner)
        card.pack(padx=margin, anchor="w")
        for line in about.WELCOME_LINES:
            card.row(line, room=10)
        tray = kit.label(page, about.WELCOME_TRAY, 9, colors.sub, wrap=inner - kit.px(8))
        tray.pack(anchor="w", padx=margin + kit.px(4), pady=(kit.px(10), 0))
        footer = tk.Frame(top, bg=colors.window)
        footer.pack(fill="x")
        kit.button(footer, about.WELCOME_OK, self.close, strong=True).pack(pady=(kit.px(14), kit.px(16)))
        ui_kit.open_on_screen(kit, top, scroller, footer, kit.px(WELCOME_WIDTH), light)
        for key in ("<Escape>", "<Return>"):
            top.bind(key, lambda _e: self.close())

    def texts(self) -> list[str]:
        """Every piece of text in the window (the smoke test checks it with this)."""
        return ui_kit.texts(self.top) if self.is_open() else []

    def close(self) -> None:
        if self.is_open():
            self.top.destroy()
            ui_kit.free_pictures(self.root)
        self.top = None
