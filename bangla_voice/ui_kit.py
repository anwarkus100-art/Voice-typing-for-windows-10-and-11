"""Small building blocks for the app's windows: rounded cards, phone-style switches, side-by-side
buttons, orange buttons and links, a slim scroll bar and a tooltip (owner, T1.26).

Tk's own widgets cannot have rounded corners, so the shapes are pictures from ``panel_art``. Everything
that can be clicked also works from the keyboard (Tab, then Space or Enter). Only the Tk thread may use this.
"""

from __future__ import annotations

import gc
import sys
import tkinter as tk
import tkinter.font as tkfont
from collections.abc import Callable

from PIL import Image, ImageTk

from . import panel_art, winapi
from .icon import make_icon
from .look import KEY_SHADE, ON, Look, fit_lines, segment_at, view_height
from .panel_layout import Palette, glyph_color, mix

FONT = "Nirmala UI" if sys.platform == "win32" else "TkDefaultFont"


def texts(widget: tk.Misc) -> list[str]:
    """Every piece of text in ``widget`` and inside it, in order (the smoke test reads windows with this)."""
    found: list[str] = []
    if isinstance(widget, tk.Canvas):
        items = [i for i in widget.find_all() if widget.type(i) == "text"]
        found += [str(widget.itemcget(i, "text")) for i in items]
    else:
        try:
            found.append(str(widget.cget("text")))
        except tk.TclError:
            pass
    for child in widget.winfo_children():
        found += texts(child)
    return [text for text in found if text]


def set_window_icon(top: tk.Toplevel) -> None:
    """Our microphone in the window's title bar and on the taskbar, instead of Tk's feather (T1.48).

    For each window by itself: Tk's "default for all windows" goes to the wrong window class on Windows when a Tk
    window existed before. 16 and 32 pixels are the two sizes that Tk hands to Windows.
    """
    top.iconphoto(False, *(ImageTk.PhotoImage(make_icon(size), master=top) for size in (16, 32)))


def free_pictures(root: tk.Misc) -> None:
    """After a window closed: let Python throw its pictures away now, on this (Tk) thread. Otherwise that
    happens at any time in any thread, also in the keyboard hook, which must never wait for Tk (T1.38)."""
    root.after_idle(gc.collect)


class Tooltip:
    """A small word next to the mouse after a moment (⚙ → "সেটিংস"). It never takes keyboard focus."""

    def __init__(self, root: tk.Tk, delay_ms: int) -> None:
        self.root, self.delay_ms = root, delay_ms
        self._job: str | None = None
        self.top: tk.Toplevel | None = None

    def later(self, text: str, x: int, y: int, colors: Palette) -> None:
        """Show ``text`` centred above (x, y), unless ``hide`` is called first."""
        self.hide()
        self._job = self.root.after(self.delay_ms, lambda: self.show(text, x, y, colors))

    def show(self, text: str, x: int, y: int, colors: Palette) -> None:
        self.hide()
        top = self.top = tk.Toplevel(self.root, bg=colors.sub)
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        tk.Label(top, text=text, font=(FONT, 9), bg=colors.bg, fg=colors.fg, padx=7, pady=2).pack(padx=1, pady=1)
        top.update_idletasks()
        width, height = top.winfo_reqwidth(), top.winfo_reqheight()
        left, above = x - width // 2, y - height - 4
        if above < 0:
            above = y + 40
        if not winapi.IS_WINDOWS:
            top.geometry(f"+{left}+{above}")
            return
        # Like the panel: mapped off-screen first, so it can be told never to take the keyboard focus.
        top.geometry(f"{width}x{height}+-10000+-10000")
        top.update_idletasks()
        hwnd = int(top.wm_frame(), 16)
        winapi.make_overlay(hwnd)
        winapi.show_no_activate(hwnd, left, above, width, height)

    def hide(self) -> None:
        if self._job is not None:
            self.root.after_cancel(self._job)
            self._job = None
        if self.top is not None:
            self.top.destroy()
            self.top = None


class Kit:
    """One window's colours, scale, fonts and pictures."""

    def __init__(self, top: tk.Misc, look: Look) -> None:
        self.top, self.look = top, look
        self.scale = max(1.0, top.winfo_fpixels("1i") / 96.0)
        self._pictures: dict[tuple, ImageTk.PhotoImage] = {}
        self._fonts: dict[tuple, tkfont.Font] = {}

    def px(self, value: float) -> int:
        return int(round(value * self.scale))

    def font(self, size: int, *style: str) -> tkfont.Font:
        key = (size, *style)
        if key not in self._fonts:
            self._fonts[key] = tkfont.Font(
                self.top,
                family=FONT,
                size=size,
                weight="bold" if "bold" in style else "normal",
                underline="underline" in style,
            )
        return self._fonts[key]

    def picture(self, key: tuple, make: Callable[[], Image.Image]) -> ImageTk.PhotoImage:
        if key not in self._pictures:
            self._pictures[key] = ImageTk.PhotoImage(make(), master=self.top)
        return self._pictures[key]

    def label(self, parent: tk.Misc, text: str, size: int, color: str, *style: str, wrap: int = 0) -> tk.Label:
        return tk.Label(
            parent,
            text=fit_lines(text, wrap, self.font(size, *style).measure) if wrap else text,
            font=self.font(size, *style),
            fg=color,
            bg=str(parent.cget("bg")),
            bd=0,
            padx=0,
            pady=0,
            justify="left",
            anchor="w",
            wraplength=wrap,
        )

    def write(self, label: tk.Label, text: str) -> None:
        """New words in a wrapping ``label``."""
        font = tkfont.Font(self.top, name=str(label.cget("font")), exists=True)
        label.config(text=fit_lines(text, int(str(label.cget("wraplength"))), font.measure))

    def clickable(self, widget: tk.Widget, action: Callable[[], None]) -> None:
        """Mouse and keyboard both work; the orange ring shows where the keyboard is."""
        background = str(widget.master.cget("bg"))
        widget.config(
            cursor="hand2",
            takefocus=1,
            highlightthickness=self.px(1),
            highlightbackground=background,
            highlightcolor=self.look.orange,
        )
        widget.bind("<Button-1>", lambda _e: action())
        widget.bind("<space>", lambda _e: action())
        widget.bind("<Return>", lambda _e: action())

    def link(self, parent: tk.Misc, text: str, size: int, action: Callable[[], None]) -> tk.Label:
        """Orange bold words; underlined under the mouse."""
        label = self.label(parent, text, size, self.look.orange, "bold")
        self.clickable(label, action)
        label.bind("<Enter>", lambda _e: label.config(font=self.font(size, "bold", "underline")))
        label.bind("<Leave>", lambda _e: label.config(font=self.font(size, "bold")))
        return label

    def button(self, parent: tk.Misc, text: str, action: Callable[[], None], strong: bool = False) -> tk.Label:
        """A rounded button; ``strong`` is the orange one."""
        look, background = self.look, str(parent.cget("bg"))
        font = self.font(10, "bold") if strong else self.font(9)
        height = self.px(32 if strong else 28)
        fill, words = (ON, glyph_color(ON)) if strong else (look.card, look.text)
        edge = None if strong else mix(look.text, look.card, 0.22)

        def make(color: str, width: int) -> Callable[[], Image.Image]:
            art = panel_art.rounded(width, height, self.px(6), color, edge)
            return lambda: panel_art.on(background, art)

        label = tk.Label(parent, font=font, fg=words, bg=background, bd=0, compound="center", padx=0, pady=0)
        bright = mix("#ffffff" if strong else look.text, fill, 0.12 if strong else 0.06)

        def paint(words_now: str, color: str) -> None:
            width = font.measure(words_now) + 2 * self.px(16 if strong else 12)
            key = ("button", width, height, color, background)
            label.config(text=words_now, image=self.picture(key, make(color, width)))

        label.set_text = lambda words_now: paint(words_now, fill)  # type: ignore[attr-defined]
        paint(text, fill)
        self.clickable(label, action)
        label.bind("<Enter>", lambda _e: paint(str(label.cget("text")), bright))
        label.bind("<Leave>", lambda _e: paint(str(label.cget("text")), fill))
        return label

    def key(self, parent: tk.Misc, name: str) -> tk.Label:
        """A light keyboard key with ``name`` on it, e.g. [Enter]."""
        look, font, background = self.look, self.font(9, "bold"), str(parent.cget("bg"))
        width, height = font.measure(name) + 2 * self.px(9), font.metrics("linespace") + self.px(6)

        def make() -> Image.Image:
            cap = panel_art.key_cap(width, height, self.px(5), look.chosen, look.off, self.px(2), rim=self.px(1))
            return panel_art.on(background, cap)

        picture = self.picture(("light key", name, background), make)
        return tk.Label(
            parent, text=name, font=font, fg=look.text, bg=background, image=picture, compound="center", bd=0
        )

    def switch(self, parent: tk.Misc, action: Callable[[], None]) -> Switch:
        return Switch(self, parent, action)

    def segments(self, parent: tk.Misc, choices: dict[str, str], action: Callable[[str], None]) -> Segments:
        return Segments(self, parent, choices, action)


class Switch(tk.Label):
    """On (orange, knob right) or off, like on a phone. ``set`` shows the setting; a click only asks for a change."""

    def __init__(self, kit: Kit, parent: tk.Misc, action: Callable[[], None]) -> None:
        super().__init__(parent, bg=str(parent.cget("bg")), bd=0)
        self.kit, self.is_on, self.enabled = kit, False, True
        self._action = action
        kit.clickable(self, self._clicked)
        self.set(False)

    def _clicked(self) -> None:
        if self.enabled:
            self._action()

    def set(self, is_on: bool, enabled: bool = True) -> None:
        self.is_on, self.enabled = is_on, enabled
        kit, look, background = self.kit, self.kit.look, str(self.cget("bg"))
        fill = ON if is_on else look.off
        if not enabled:
            fill = mix(fill, background, 0.4)
        key = ("switch", is_on, enabled, background)
        width, height = kit.px(40), kit.px(20)
        art = lambda: panel_art.on(background, panel_art.toggle(width, height, is_on, fill, "#fffdf9"))  # noqa: E731
        self.config(image=kit.picture(key, art), cursor="hand2" if enabled else "")


class Segments(tk.Canvas):
    """A few choices side by side; the chosen one is raised, bold and orange."""

    def __init__(self, kit: Kit, parent: tk.Misc, choices: dict[str, str], action: Callable[[str], None]) -> None:
        self.kit, self.choices, self.chosen = kit, choices, next(iter(choices))
        self._action = action
        px, bold = kit.px, kit.font(9, "bold")
        self._widths = [bold.measure(text) + 2 * px(10) for text in choices.values()]
        self._pad = px(3)
        self._size = (sum(self._widths) + 2 * self._pad, px(30))
        super().__init__(parent, width=self._size[0], height=self._size[1], bg=str(parent.cget("bg")), bd=0)
        kit.clickable(self, lambda: None)
        self.bind("<Button-1>", self._clicked)
        self.bind("<Left>", lambda _e: self._step(-1))
        self.bind("<Right>", lambda _e: self._step(1))
        self.set(self.chosen)

    def _clicked(self, event: tk.Event) -> None:
        index = segment_at(event.x - self._pad - int(self.cget("highlightthickness")), self._widths)
        code = list(self.choices)[index]
        if code != self.chosen:
            self._action(code)

    def _step(self, by: int) -> None:
        codes = list(self.choices)
        new = codes[min(max(codes.index(self.chosen) + by, 0), len(codes) - 1)]
        if new != self.chosen:
            self._action(new)

    def set(self, chosen: str) -> None:
        self.chosen = chosen
        kit, look, (width, height) = self.kit, self.kit.look, self._size
        background, edge = str(self.cget("bg")), int(self.cget("highlightthickness"))
        self.delete("all")

        def art() -> Image.Image:
            img = panel_art.rounded(width, height, kit.px(7), look.track)
            x = self._pad
            for code, w in zip(self.choices, self._widths, strict=True):
                if code == chosen:
                    plate = panel_art.rounded(w, height - 2 * self._pad, kit.px(5), look.chosen, look.edge)
                    img.alpha_composite(plate, (x, self._pad))
                x += w
            return panel_art.on(background, img)

        key = ("segments", tuple(self.choices), chosen, background)
        self.create_image(edge, edge, anchor="nw", image=kit.picture(key, art))
        x = self._pad + edge
        for (code, text), w in zip(self.choices.items(), self._widths, strict=True):
            on = code == chosen
            font = kit.font(9, "bold") if on else kit.font(9)
            color = look.orange if on else look.text
            self.create_text(x + w // 2, height // 2 + edge, text=text, font=font, fill=color)
            x += w


class Card(tk.Canvas):
    """A rounded card. Rows go into ``self.inner``; the card grows with them."""

    def __init__(self, kit: Kit, parent: tk.Misc, width: int) -> None:
        super().__init__(parent, width=width, height=10, bg=str(parent.cget("bg")), bd=0, highlightthickness=0)
        self.kit, self.card_width = kit, width
        inset = self._inset = kit.px(4)  # enough for the rounded corners to stay visible
        self.inner = tk.Frame(self, bg=kit.look.card, bd=0)
        self._shape = self.create_image(0, 0, anchor="nw")
        self.create_window(inset, inset, anchor="nw", window=self.inner, width=width - 2 * inset)
        self.inner.bind("<Configure>", lambda _e: self.fit())
        self._height = 0
        self.rows = 0

    def fit(self) -> None:
        height = self.inner.winfo_reqheight() + 2 * self._inset
        if height == self._height:
            return
        self._height = height
        look, background, width = self.kit.look, str(self.cget("bg")), self.card_width
        art = panel_art.on(background, panel_art.rounded(width, height, self.kit.px(10), look.card, look.edge))
        self._image = ImageTk.PhotoImage(art, master=self)  # not cached: the microphone test changes the height
        self.itemconfig(self._shape, image=self._image)
        self.config(height=height)

    def row(self, title: str = "", sub: str = "", room: int = 170) -> Row:
        """A row: ``title`` (and small ``sub``) on the left, ``Row.right`` for the control. ``room`` = its width."""
        px, look = self.kit.px, self.kit.look
        if self.rows:
            tk.Frame(self.inner, bg=look.line, height=1, bd=0).pack(fill="x")
        self.rows += 1
        return Row(self.kit, self.inner, title, sub, self.card_width - 2 * self._inset - 2 * px(11) - px(room))


class Row(tk.Frame):
    def __init__(self, kit: Kit, parent: tk.Misc, title: str, sub: str, wrap: int) -> None:
        super().__init__(parent, bg=str(parent.cget("bg")), bd=0)
        self.pack(fill="x", padx=kit.px(11), pady=kit.px(7))
        self.right = tk.Frame(self, bg=str(self.cget("bg")), bd=0)
        self.right.pack(side="right", padx=(kit.px(8), 0))
        self.left = tk.Frame(self, bg=str(self.cget("bg")), bd=0)
        self.left.pack(side="left", fill="x", expand=True)
        self.title = self.sub = None
        if title:
            self.title = kit.label(self.left, title, 10, kit.look.text, wrap=wrap)
            self.title.pack(anchor="w")
        if sub:
            self.sub = kit.label(self.left, sub, 9, kit.look.sub, wrap=wrap)
            self.sub.pack(anchor="w")


class Tile(tk.Canvas):
    """A small rounded card of a fixed size; words and pictures are drawn on it."""

    def __init__(self, kit: Kit, parent: tk.Misc, width: int, height: int) -> None:
        super().__init__(parent, width=width, height=height, bg=str(parent.cget("bg")), bd=0, highlightthickness=0)
        self.wide = width
        look = kit.look
        shape = panel_art.rounded(width, height, kit.px(9), look.card, look.edge)
        picture = kit.picture(("tile", width, height), lambda: panel_art.on(str(self.cget("bg")), shape))
        self.create_image(0, 0, anchor="nw", image=picture)

    def words(self, text: str, x: int, y: int, font: tkfont.Font, color: str, anchor: str = "center") -> None:
        self.create_text(x, y, text=text, font=font, fill=color, anchor=anchor, justify="center")


class WarmCard(tk.Canvas):
    """The warm, orange-tinted card (Ctrl + Alt at the top; Donate). Everything is drawn on it, line by line."""

    def __init__(self, kit: Kit, parent: tk.Misc, width: int) -> None:
        super().__init__(parent, width=width, height=10, bg=str(parent.cget("bg")), bd=0, highlightthickness=0)
        self.kit, self.card_width = kit, width
        self.x, self.y = kit.px(16), kit.px(12)

    def words(self, text: str, size: int, color: str, *style: str, gap: int = 2) -> None:
        """A paragraph under what is there already."""
        wrap, font = self.card_width - 2 * self.x, self.kit.font(size, *style)
        text = fit_lines(text, wrap, font.measure)
        item = self.create_text(self.x, self.y, text=text, font=font, fill=color, anchor="nw", width=wrap)
        self.y = self.bbox(item)[3] + self.kit.px(gap)

    def keys(self, label: str, names: tuple[str, ...], size: int) -> None:
        """``label`` and the keys, e.g. "শর্টকাট: [Ctrl] + [Alt]"."""
        kit, bold = self.kit, self.kit.font(size, "bold")
        height, x = kit.px(30), self.x
        middle = self.y + height // 2

        def write(text: str, color: str, at: int, up: int = 0) -> int:
            self.create_text(at, middle - up, text=text, font=bold, fill=color, anchor="w")
            return at + bold.measure(text)

        x = write(label, kit.look.text, x) + kit.px(10)
        for index, name in enumerate(names):
            if index:
                x = write("+", kit.look.text, x + kit.px(7)) + kit.px(7)
            width = bold.measure(name) + 2 * kit.px(11)
            cap = panel_art.key_cap(width, height, kit.px(6), ON, KEY_SHADE, kit.px(2))
            self.create_image(x, self.y, anchor="nw", image=kit.picture(("key", name, size), lambda cap=cap: cap))
            write(name, glyph_color(ON), x + kit.px(11), up=kit.px(1))
            x += width
        self.y += height + kit.px(5)

    def finish(self) -> None:
        """Draw the card itself behind the words, now that the height is known."""
        kit, look = self.kit, self.kit.look
        height = self.y + kit.px(8)
        self.config(height=height)
        shape = panel_art.rounded(self.card_width, height, kit.px(10), look.warm_a, look.warm_edge, look.warm_b)
        picture = kit.picture(("warm", height), lambda: panel_art.on(str(self.cget("bg")), shape))
        self.tag_lower(self.create_image(0, 0, anchor="nw", image=picture))


class Scroller(tk.Frame):
    """A part of a window that scrolls (mouse wheel, slim bar at the right) when it is taller than the screen."""

    def __init__(self, kit: Kit, parent: tk.Misc, width: int) -> None:
        super().__init__(parent, bg=kit.look.window, bd=0)
        self.kit = kit
        self.view = tk.Canvas(self, width=width, height=10, bg=kit.look.window, bd=0, highlightthickness=0)
        self.view.pack(side="left")
        self.content = tk.Frame(self.view, bg=kit.look.window, bd=0)
        self.view.create_window(0, 0, anchor="nw", window=self.content, width=width)
        # Drawn over the empty right margin of the content, so the cards do not shift when it appears.
        self.bar = tk.Canvas(self, width=kit.px(6), bg=kit.look.window, bd=0, highlightthickness=0, cursor="hand2")
        self.view.config(yscrollcommand=self._moved, yscrollincrement=kit.px(20))
        self.content.bind("<Configure>", lambda _e: self.view.config(scrollregion=(0, 0, width, self.height())))
        self.bar.bind("<Button-1>", self._drag)
        self.bar.bind("<B1-Motion>", self._drag)

    def height(self) -> int:
        return self.content.winfo_reqheight()

    def set_height(self, height: int) -> None:
        self.view.config(height=height)

    def _moved(self, first: str, last: str) -> None:
        top, bottom, height = float(first), float(last), self.view.winfo_height()
        self.bar.delete("all")
        if bottom - top >= 0.999:
            self.bar.place_forget()
            return
        self.bar.place(relx=1.0, rely=0, relheight=1.0, x=-self.kit.px(8), anchor="nw")
        width = self.kit.px(6)
        self.bar.create_line(
            *(width // 2, round(top * height) + width, width // 2, round(bottom * height) - width),
            width=self.kit.px(4),
            fill=self.kit.look.off,
            capstyle="round",
        )

    def _drag(self, event: tk.Event) -> None:
        first, last = self.view.yview()
        self.view.yview_moveto(event.y / max(1, self.view.winfo_height()) - (last - first) / 2)

    def wheel(self, event: tk.Event) -> None:
        first, last = self.view.yview()
        if last - first < 0.999:
            self.view.yview_scroll(round(-event.delta / 40), "units")

    def reveal(self, event: tk.Event) -> None:
        """Tab moved the keyboard to a control that is scrolled away: bring it into view."""
        widget = event.widget
        if not str(widget).startswith(str(self.content)):
            return
        top = widget.winfo_rooty() - self.content.winfo_rooty()
        height, seen = max(1, self.height()), self.view.winfo_height()
        start = self.view.canvasy(0)
        if top < start or top + widget.winfo_height() > start + seen:
            self.view.yview_moveto(max(0, top - seen // 2) / height)


def open_on_screen(kit: Kit, top: tk.Toplevel, scroller: Scroller, footer: tk.Frame, width: int, light: bool) -> None:
    """Show a finished window in the middle of the screen. If it is too tall, the part above ``footer`` scrolls."""
    set_window_icon(top)
    top.update_idletasks()
    area = winapi.work_area() or (0, 0, top.winfo_screenwidth(), top.winfo_screenheight())
    fixed = footer.winfo_reqheight() + kit.px(40)  # and the title bar
    height = view_height(scroller.height(), fixed, area[3] - area[1])
    scroller.set_height(height)
    x = area[0] + (area[2] - area[0] - width) // 2
    y = area[1] + max(0, (area[3] - area[1] - height - fixed) // 3)
    top.geometry(f"+{x}+{y}")
    top.bind("<MouseWheel>", scroller.wheel)
    top.bind("<FocusIn>", scroller.reveal)
    top.deiconify()
    if winapi.IS_WINDOWS:
        top.update_idletasks()
        winapi.style_title_bar(int(top.wm_frame(), 16), not light, kit.look.window)
    top.focus_force()
