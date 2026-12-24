"""The "?" window: how to use the app, at a glance (owner, T1.35).

Built like option 1 of ``docs/mockups/T1.35-help.png``: three step cards, the signs one can say, how to
end, one tip. Very little text (owner: "এত লেখাপড়ার সময় করে মানুষের"); the words are in ``about.py``.
Same warm off-white look as Settings, dark when Windows is dark. Until 1.5.0 this was Windows' own
message box, which is always white and kept Ctrl + Alt from working while it was open.

Only the Tk thread may call this class.
"""

from __future__ import annotations

import os
import tkinter as tk

from PIL import Image

from . import about, panel_art, ui_kit, winapi
from .look import HELP_WIDTH, KEY_SHADE, ON, look
from .panel_layout import glyph_color


class HelpWindow:
    """One window at a time; Esc, "বন্ধ করুন" or trying Ctrl + Alt closes it."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.top: tk.Toplevel | None = None
        self.kit: ui_kit.Kit | None = None

    def is_open(self) -> bool:
        return self.top is not None and self.top.winfo_exists()

    def show(self) -> None:
        if self.is_open():
            self.top.deiconify()
            self.top.lift()
            self.top.focus_force()
            return
        light = winapi.apps_use_light_theme()
        colors = look(light)
        top = self.top = tk.Toplevel(self.root, bg=colors.window)
        top.withdraw()  # shown when it is complete
        top.title(about.HELP_TITLE)
        top.resizable(False, False)
        top.attributes("-topmost", True)
        top.protocol("WM_DELETE_WINDOW", self.close)
        self.kit = kit = ui_kit.Kit(top, colors)
        self._margin = kit.px(18)
        self._inner = kit.px(HELP_WIDTH) - 2 * self._margin

        scroller = ui_kit.Scroller(kit, top, kit.px(HELP_WIDTH))
        scroller.pack(fill="x")
        page = scroller.content
        heading = kit.label(page, about.HELP_HEADING, 15, colors.text, "bold")
        heading.pack(anchor="w", padx=self._margin, pady=(kit.px(10), kit.px(12)))
        self._steps(page)
        self._signs(page)
        self._ending(page)
        self._tip(page)
        footer = self._footer(top)
        ui_kit.open_on_screen(kit, top, scroller, footer, kit.px(HELP_WIDTH), light)
        top.bind("<Escape>", lambda _e: self.close())

    # ------------------------------------------------------------ parts
    def _tiles(self, page: tk.Misc, count: int, gap: int, height: int) -> list[ui_kit.Tile]:
        """``count`` small cards side by side over the whole width."""
        kit = self.kit
        row = tk.Frame(page, bg=kit.look.window)
        row.pack(anchor="w", padx=self._margin, pady=(0, gap))
        width = (self._inner - gap * (count - 1)) // count
        tiles = [ui_kit.Tile(kit, row, width, height) for _ in range(count)]
        for index, tile in enumerate(tiles):
            tile.pack(side="left", padx=(gap if index else 0, 0))
        return tiles

    def _heading(self, page: tk.Misc, words: str) -> None:
        label = self.kit.label(page, words, 9, self.kit.look.sub, "bold")
        label.pack(anchor="w", padx=self._margin + self.kit.px(2), pady=(self.kit.px(8), self.kit.px(6)))

    def _steps(self, page: tk.Misc) -> None:
        """১ click, ২ Ctrl + Alt, ৩ speak: a picture and two or three words each."""
        kit, colors = self.kit, self.kit.look
        lines = kit.font(10, "bold").metrics("linespace") * 2
        picture_middle = kit.px(38)
        words_middle = kit.px(68) + lines // 2
        tiles = self._tiles(page, 3, kit.px(9), kit.px(68) + lines + kit.px(12))
        for number, tile, words in zip("১২৩", tiles, about.HELP_STEPS, strict=True):
            tile.create_text(
                kit.px(9), kit.px(6), text=number, font=kit.font(9, "bold"), fill=colors.orange, anchor="nw"
            )
            tile.words(words, tile.wide // 2, words_middle, kit.font(10, "bold"), colors.text)
        click, keys, speak = tiles
        self._put(click, ("pointer",), panel_art.pointer(kit.px(36), ON), picture_middle)
        self._keys(keys, picture_middle)
        font_path = panel_art.icon_font_path(os.environ.get("WINDIR"))
        size = kit.px(56)  # the circle itself is 42, as on the panel
        mic = panel_art.mic_button(size, colors.card, ON, glyph_color(ON), font_path=font_path)
        self._put(speak, ("mic",), mic, picture_middle)

    def _put(self, tile: ui_kit.Tile, key: tuple, art: Image.Image, middle: int) -> None:
        """A picture in the middle of a tile."""
        flat = art if art.mode == "RGB" else panel_art.on(self.kit.look.card, art)
        tile.create_image(tile.wide // 2, middle, image=self.kit.picture(("help", *key), lambda: flat))

    def _keys(self, tile: ui_kit.Tile, middle: int) -> None:
        """[Ctrl] + [Alt] in the mic's orange, in the largest letters that fit."""
        kit = self.kit
        for size in (10, 9, 8, 7):
            bold = kit.font(size, "bold")
            pad, gap = kit.px(size * 0.7), kit.px(3)
            widths = [bold.measure(name) + 2 * pad for name in about.SHORTCUT_KEYS]
            whole = sum(widths) + 2 * gap + bold.measure("+")
            if whole <= tile.wide - kit.px(12):
                break
        height, x = bold.metrics("linespace") + kit.px(6), (tile.wide - whole) // 2
        for index, (name, width) in enumerate(zip(about.SHORTCUT_KEYS, widths, strict=True)):
            if index:
                tile.words("+", x + gap + bold.measure("+") // 2, middle, bold, kit.look.sub)
                x += 2 * gap + bold.measure("+")
            cap = panel_art.key_cap(width, height, kit.px(5), ON, KEY_SHADE, kit.px(2))
            flat = panel_art.on(kit.look.card, cap)
            tile.create_image(x, middle, anchor="w", image=kit.picture(("help", name), lambda flat=flat: flat))
            tile.words(name, x + width // 2, middle - kit.px(1), bold, glyph_color(ON))
            x += width

    def _signs(self, page: tk.Misc) -> None:
        """What to say for ।  ,  ?  !  and a new line: three in a row."""
        kit, colors = self.kit, self.kit.look
        self._heading(page, about.HELP_SIGNS_LABEL)
        gap, height = kit.px(7), kit.font(10).metrics("linespace") + kit.px(12)
        for start in range(0, len(about.HELP_SIGNS), 3):
            signs = about.HELP_SIGNS[start : start + 3]
            for tile, (spoken, sign) in zip(self._tiles(page, 3, gap, height), signs, strict=True):
                tile.words(spoken, kit.px(9), height // 2, kit.font(9), colors.text, "w")
                tile.words(sign, tile.wide - kit.px(16), height // 2, kit.font(12, "bold"), colors.orange)

    def _ending(self, page: tk.Misc) -> None:
        kit, colors = self.kit, self.kit.look
        self._heading(page, about.HELP_END_LABEL)
        card = ui_kit.Card(kit, page, self._inner)
        card.pack(padx=self._margin, anchor="w")
        for words, how in about.HELP_END:
            row = card.row(words, room=90)
            if how.isascii():  # a key
                kit.key(row.right, how).pack()
            else:
                kit.label(row.right, how, 9, colors.sub).pack()

    def _tip(self, page: tk.Misc) -> None:
        kit = self.kit
        card = ui_kit.WarmCard(kit, page, self._inner)
        card.words(about.HELP_TIP, 10, kit.look.text)
        card.finish()
        card.pack(padx=self._margin, pady=(kit.px(14), kit.px(4)), anchor="w")

    def _footer(self, top: tk.Misc) -> tk.Frame:
        kit, colors = self.kit, self.kit.look
        footer = tk.Frame(top, bg=colors.window)
        footer.pack(fill="x")
        line = tk.Frame(footer, bg=colors.window)
        line.pack(fill="x", padx=self._margin, pady=(kit.px(8), kit.px(14)))
        kit.label(line, about.HELP_NET, 9, colors.sub).pack(side="left")
        self.close_button = kit.button(line, about.CLOSE_WORD, self.close, strong=True)
        self.close_button.pack(side="right")
        return footer

    # ------------------------------------------------------------ state
    def texts(self) -> list[str]:
        """Every piece of text in the window (the smoke test checks it)."""
        return ui_kit.texts(self.top) if self.is_open() else []

    def close(self) -> None:
        if self.is_open():
            self.top.destroy()
            ui_kit.free_pictures(self.root)
        self.top = self.kit = self.close_button = None
