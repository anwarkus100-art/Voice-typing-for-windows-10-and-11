"""The small floating voice panel, styled like Windows' own voice typing (Win + H).

* A rounded, slightly see-through pane of glass (owner, T1.26) that follows the Windows Light/Dark
  app theme; solid when Windows' "Transparency effects" are off.
* One line (owner, T1.17): a smooth round orange microphone (``panel_art``), one short word
  ("চালু হচ্ছে…" while the microphone starts, "শুনছি…", "লিখছি…", or an error word), then a
  sideways › and ✕ at the right.
* After a session it stays on screen, waiting ("ক্লিক করে বলুন", grey mic): a click on
  the mic speaks again. ✕ hides it (owner, T1.14); so does the end of speaking when the user
  switched that on in Settings (T1.46). Waiting costs no CPU.
* A small "EN" shows when Bangla → English translation is on (T1.11).
* The › arrow opens one extra row (T1.16): the "বাং ⇄ EN" button (one click turns
  translation on, orange; another turns it off; T1.18; rounded corners, T1.21), ⚙ (its name only
  shows as a tooltip, T1.26) and ? Help. The arrow then shows ‹. The bar itself keeps its size and
  never moves when the row opens. While the row is open above the bar, ✕ sits at its top-right
  corner (T1.21).
* Opens at the bottom-right corner; the user can drag it anywhere and it
  opens there next time (``on_moved`` saves the spot).
* Recognised text is never shown here; it only appears in the user's app.

The bar and the row are two canvases; where everything sits is decided by the pure
``panel_layout.bar_spots`` and ``row_spots``.

It never takes keyboard focus, so the cursor stays in the app the user is typing in.
Only the Tk thread may call this class.
"""

from __future__ import annotations

import os
import time
import tkinter as tk
import tkinter.font as tkfont
from collections.abc import Callable

from PIL import Image, ImageTk

from . import panel_art, winapi
from . import panel_layout as layout
from .ui_kit import FONT, Tooltip

ICON_FONTS = ("Segoe Fluent Icons", "Segoe MDL2 Assets")
CLOSE_GLYPH = "\ue711"  # "Cancel" (✕) in the Windows icon fonts
RIGHT_GLYPH, LEFT_GLYPH = "\ue76c", "\ue76b"  # "ChevronRight", "ChevronLeft"
GEAR_GLYPH = "\ue713"  # "Setting"
HELP_GLYPH = "\ue897"  # "Help"
FALLBACK_GLYPHS = {CLOSE_GLYPH: "✕", RIGHT_GLYPH: "›", LEFT_GLYPH: "‹", GEAR_GLYPH: "⚙", HELP_GLYPH: "?"}
SYMBOL_FONTS = ("Segoe UI Symbol", "Segoe UI")  # have the ⇄ arrows; Nirmala UI may not
ANIMATE_MS = 50
FLASH_MS = 3000  # an error word stays this long, then the normal word comes back
TITLE_SIZES = (11, 10, 9)  # largest Bangla font size whose word still fits the panel


class Panel:
    def __init__(
        self,
        root: tk.Tk,
        on_mic: Callable[[], None],
        on_close: Callable[[], None],
        on_moved: Callable[[int, int], None] = lambda x, y: None,
        on_translate: Callable[[bool], None] = lambda on: None,
        on_settings: Callable[[], None] = lambda: None,
        on_help: Callable[[], None] = lambda: None,
        on_drawer: Callable[[bool], None] = lambda expanded: None,
    ) -> None:
        self.root = root
        self.on_mic, self.on_close, self.on_moved = on_mic, on_close, on_moved
        self.on_translate, self.on_settings, self.on_help = on_translate, on_settings, on_help
        self.on_drawer = on_drawer
        self.scale = max(1.0, root.winfo_fpixels("1i") / 96.0)
        self.saved_pos: tuple[int, int] | None = None  # where the user dragged it; None = default corner
        self.state = "idle"
        self.visible = False
        self.badge_on = False
        self.expanded = False  # the › row is open
        self._above = True  # the row opens above the bar (or below, near the top of the screen)
        self.translation_on = False
        self.translation_available = True  # False while English is the spoken language
        self._hover: str | None = None  # which small button is under the mouse
        self._flash_text: str | None = None
        self._flash_job: str | None = None
        self._flash_until = 0.0  # time.monotonic
        self._level = 0.0
        self._shown_level = 0.0
        self._drawn: tuple | None = None
        self._images: dict[tuple, ImageTk.PhotoImage] = {}  # every picture for this theme and row
        self._panes: dict[tk.Canvas, Image.Image] = {}  # the glass under the bar and under the row
        self.switch_fill = ""  # the colour "বাং ⇄ EN" is painted in now (the smoke test reads it)
        self.close_in_row = False  # ✕ is at the top-right corner of the open row, not on the bar
        self._anim_job: str | None = None
        self._hwnd = 0
        self._x = self._y = 0
        self._press: tuple[int, int, int, int] | None = None  # pointer x, y and window x, y at press
        self._pressed: str | None = None  # the button under the mouse at press
        self._last_click: tuple[str | None, float] = (None, 0.0)  # which button, and when
        self._dragging = False
        self._light: bool | None = None  # the Windows app theme the panel was last painted for
        self._palette = layout.DARK
        self._font_path = panel_art.icon_font_path(os.environ.get("WINDIR")) if winapi.IS_WINDOWS else None
        self.alpha = 1.0  # how solid the window is (T1.26)

        root.title("Baklipi")
        root.overrideredirect(True)
        root.attributes("-topmost", True)

        families = set(tkfont.families(root))
        self._icon_family = next((name for name in ICON_FONTS if name in families), None)
        symbol_family = next((name for name in SYMBOL_FONTS if name in families), FONT)
        width, height = self._size()
        drawer_height = self._px(layout.DRAWER_HEIGHT)

        # The bar, one line (owner, T1.17): mic · word · (EN) · › · ✕. Its size never changes (T1.16).
        self.bar = tk.Canvas(root, width=width, height=height, bd=0, highlightthickness=0, takefocus=0)
        # The row the arrow opens: বাং ⇄ EN · ⚙ · ? · ✕ (T1.16, T1.18, T1.26).
        self.drawer = tk.Canvas(root, width=width, height=drawer_height, bd=0, highlightthickness=0, takefocus=0)
        self._title_fonts = [tkfont.Font(root, family=FONT, size=size) for size in TITLE_SIZES]
        self._word_font = tkfont.Font(root, family=FONT, size=9, weight="bold")
        self._swap_font = tkfont.Font(root, family=symbol_family, size=10)
        self._badge_font = tkfont.Font(root, family=FONT, size=8, weight="bold")
        icon_family, icon_size = (self._icon_family, 9) if self._icon_family else (FONT, 11)
        self._icon_font = tkfont.Font(root, family=icon_family, size=icon_size)
        self._gear_font = tkfont.Font(root, family=icon_family, size=icon_size + 2)
        gap, edge = self._px(4), self._px(8)
        words = (
            (layout.OUTPUT_BANGLA, self._word_font),
            (layout.SWAP, self._swap_font),
            (layout.OUTPUT_ENGLISH, self._word_font),
        )
        self._switch_words = [(text, font, font.measure(text)) for text, font in words]
        self._switch_gap, self._switch_edge = gap, edge
        self.switch_width = edge * 2 + gap * 2 + sum(width for _text, _font, width in self._switch_words)
        self._spots: dict[tk.Canvas, dict[str, layout.Spot]] = {self.bar: {}, self.drawer: {}}
        self._clicks: dict[str, Callable[[], None]] = {
            "mic": lambda: self.on_mic(),
            "close": lambda: self.on_close(),
            "arrow": self.toggle_drawer,
            "switch": self.toggle_translation,
            "settings": lambda: self.on_settings(),
            "help": lambda: self.on_help(),
        }
        self.tooltip = Tooltip(root, layout.TOOLTIP_MS)
        for canvas in (self.bar, self.drawer):
            canvas.bind("<Motion>", self._on_hover)
            canvas.bind("<Leave>", lambda _e: self._set_hover(None))
        self.bar.grid(row=0, column=0)

        # Child widgets carry the toplevel in their bindtags, so these see clicks anywhere on the panel.
        root.bind("<ButtonPress-1>", self._on_press)
        root.bind("<B1-Motion>", self._on_motion)
        root.bind("<ButtonRelease-1>", self._on_release)

        self._apply_theme()
        self.set_state("idle")  # draws the first image now, so a drawing problem shows at start-up
        self._prepare_native()

    def _px(self, value: float) -> int:
        return int(round(value * self.scale))

    def _size(self) -> tuple[int, int]:
        """The bar's size (the window is taller while the › row is open)."""
        return self._px(layout.WIDTH), self._px(layout.HEIGHT)

    def _glyph(self, glyph: str) -> str:
        return glyph if self._icon_family else FALLBACK_GLYPHS[glyph]

    def _prepare_native(self) -> None:
        """Map the window once off-screen, make it a no-focus overlay, then hide it."""
        width, height = self._size()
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
        winapi.set_border_color(self._hwnd, self._palette.border)
        self._apply_glass()
        winapi.hide(self._hwnd)

    # ------------------------------------------------------------ theme
    def _apply_theme(self) -> None:
        """Follow Windows' Light/Dark app mode (checked each time the panel opens). The mic is always orange."""
        self._apply_glass()
        light = winapi.apps_use_light_theme()
        if self._light == light:
            return
        self._light = light
        self._palette = layout.palette(light)
        self.root.configure(bg=self._palette.bg)
        winapi.set_border_color(self._hwnd, self._palette.border)
        self._layout_rows()

    def _apply_glass(self) -> None:
        """See-through, unless the user switched off Windows' transparency effects (T1.26, R30)."""
        self.alpha = layout.panel_alpha(winapi.transparency_effects())
        winapi.set_alpha(self._hwnd, self.alpha)

    # ------------------------------------------------------------ position
    def _area(self, bar: tuple[int, int] | None = None) -> tuple[int, int, int, int]:
        """The main screen without the taskbar; with ``bar``, the screen that a bar there is on."""
        middle = None if bar is None else self._middle(bar)
        return winapi.work_area(middle) or (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())

    def _middle(self, bar: tuple[int, int]) -> tuple[int, int]:
        width, height = self._size()
        return bar[0] + width // 2, bar[1] + height // 2

    def _opens_above(self, bar: tuple[int, int]) -> bool:
        """Is there room for the row above the bar, on the screen where the bar is? (fix log #16)"""
        return layout.drawer_opens_above(bar[1], self._px(layout.DRAWER_HEIGHT), self._area(bar)[1])

    def _box(self, bar: tuple[int, int]) -> tuple[int, int, int, int]:
        """The whole window for a bar at ``bar``, with the › row open or closed."""
        width, height = self._size()
        return layout.window_box(bar, width, height, self._px(layout.DRAWER_HEIGHT), self.expanded, self._above)

    def _bar_pos(self) -> tuple[int, int]:
        """Where the bar is now (the window's corner moves when the row opens above it)."""
        return layout.bar_origin((self._x, self._y), self._px(layout.DRAWER_HEIGHT), self.expanded, self._above)

    def _place(self) -> tuple[int, int, int, int]:
        width, height = self._size()
        bar = layout.resolve_position(
            self.saved_pos, self._area(), width, height, self._px(layout.MARGIN), winapi.point_on_screen
        )
        self._above = self._opens_above(bar)
        box = self._box(bar)
        self._x, self._y = box[0], box[1]
        self._layout_rows()
        self.root.geometry(f"{box[2]}x{box[3]}+{box[0]}+{box[1]}")
        return box

    def _move(self, x: int, y: int) -> None:
        self._x, self._y = x, y
        if self._hwnd:
            winapi.move_window(self._hwnd, x, y)
        else:
            self.root.geometry(f"+{x}+{y}")

    def reset_position(self) -> None:
        """Back to the default corner (tray menu)."""
        self.saved_pos = None
        if self.visible:
            x, y, _w, _h = self._place()
            self._move(x, y)

    # ------------------------------------------------------------ the › row (T1.16)
    def _layout_rows(self) -> None:
        """Put the row above or below the bar (or hide it), and draw both."""
        self.bar.grid_forget()
        self.drawer.grid_forget()
        # ✕ moves up to the row's top-right corner; its place on the bar stays empty, so ‹ does not
        # jump away from under the mouse that just clicked › (R24).
        self.close_in_row = layout.close_in_row(self.expanded, self._above)
        width, height = self._size()
        drawer_height = self._px(layout.DRAWER_HEIGHT) if self.expanded else 0
        pane = panel_art.glass(width, height + drawer_height, self._palette)
        bar_y = drawer_height if self._above else 0
        self._panes = {self.bar: panel_art.crop(pane, (0, bar_y, width, height))}
        self.bar.grid(row=1 if bar_y else 0, column=0)
        if self.expanded:
            row_y = 0 if self._above else height
            self._panes[self.drawer] = panel_art.crop(pane, (0, row_y, width, drawer_height))
            self.drawer.grid(row=0 if self._above else 1, column=0)
        self._images.clear()
        self._drawn = None
        self._redraw()

    def _redraw(self) -> None:
        """Draw both canvases afresh (theme, row, badge or "বাং ⇄ EN" changed). Cheap: a few small pictures."""
        self._draw_bar()
        if self.expanded:
            self._draw_row()

    def _picture(self, key: tuple, make: Callable[[], Image.Image]) -> ImageTk.PhotoImage:
        """A cached Tk picture (Tk also needs us to keep a reference while it is shown)."""
        image = self._images.get(key)
        if image is None:
            image = self._images[key] = ImageTk.PhotoImage(make(), master=self.root)
        return image

    def _start_canvas(self, canvas: tk.Canvas, spots: dict[str, layout.Spot]) -> None:
        canvas.delete("all")
        self._spots[canvas] = spots
        canvas.create_image(0, 0, anchor="nw", image=self._picture(("pane", canvas), lambda: self._panes[canvas]))

    def _text(self, canvas: tk.Canvas, spot: layout.Spot, text: str, font: tkfont.Font, color: str, tag: str) -> None:
        """``text`` in the middle of ``spot``."""
        x, y = spot[0] + spot[2] // 2, spot[1] + spot[3] // 2
        canvas.create_text(x, y, text=text, font=font, fill=color, tags=tag)

    def _button(self, canvas: tk.Canvas, name: str, glyph: str, font: tkfont.Font) -> None:
        """A small glyph with a rounded plate behind it while the mouse is on it."""
        spot, pal = self._spots[canvas][name], self._palette
        hovered = self._hover == name
        if hovered:
            plate = self._picture(
                ("plate", canvas, spot),
                lambda: panel_art.pill(
                    spot[2], spot[3], self._px(5), panel_art.crop(self._panes[canvas], spot), pal.hover
                ),
            )
            canvas.create_image(spot[0], spot[1], anchor="nw", image=plate)
        self._text(canvas, spot, self._glyph(glyph), font, pal.fg if hovered else pal.sub, name)

    def _draw_bar(self) -> None:
        badge_width = self._badge_font.measure("EN") + self._px(6) if self.badge_on else 0
        self._start_canvas(self.bar, layout.bar_spots(self._px, badge_width, not self.close_in_row))
        spots, pal = self._spots[self.bar], self._palette
        self._mic_item = self.bar.create_image(spots["mic"][0], spots["mic"][1], anchor="nw")
        left, top, _width, height = spots["word"]
        self._title_item = self.bar.create_text(left, top + height // 2, anchor="w", fill=pal.fg, tags="title")
        if self.badge_on:
            self._text(self.bar, spots["badge"], "EN", self._badge_font, pal.fg, "badge")
        right = layout.arrow_points_right(self.expanded)
        self._button(self.bar, "arrow", RIGHT_GLYPH if right else LEFT_GLYPH, self._icon_font)
        if "close" in spots:
            self._button(self.bar, "close", CLOSE_GLYPH, self._icon_font)
        self._drawn = None
        self._draw()
        self._show_title()

    def _draw_row(self) -> None:
        self._start_canvas(self.drawer, layout.row_spots(self._px, self.switch_width, self.close_in_row))
        pal, width = self._palette, self._size()[0]
        line = self._px(layout.DRAWER_HEIGHT) - 1 if self._above else 0  # between the row and the bar
        self.drawer.create_line(0, line, width, line, fill=layout.mix(pal.fg, pal.bg, 0.12))
        self._draw_switch()
        self._button(self.drawer, "settings", GEAR_GLYPH, self._gear_font)
        self._button(self.drawer, "help", HELP_GLYPH, self._icon_font)
        if self.close_in_row:
            self._button(self.drawer, "close", CLOSE_GLYPH, self._icon_font)

    def _draw_switch(self) -> None:
        """ "বাং ⇄ EN" is one rounded pill: orange with white words while translating (owner, T1.18), plain
        when off, greyed out while English is the spoken language."""
        pal, hovered = self._palette, self._hover == "switch"
        if self.translation_on and self.translation_available:
            fill = layout.mix("#ffffff", layout.MIC_COLOR, 0.12) if hovered else layout.MIC_COLOR
            color = layout.glyph_color(layout.MIC_COLOR)
        else:
            fill = layout.mix(pal.fg, pal.bg, 0.16 if hovered and self.translation_available else 0.08)
            color = pal.fg if self.translation_available else pal.sub
        spot = self._spots[self.drawer]["switch"]
        self.switch_picture = self._picture(
            ("switch", fill),
            lambda: panel_art.pill(
                spot[2],
                spot[3],
                self._px(layout.PILL_RADIUS),
                panel_art.crop(self._panes[self.drawer], spot),
                fill,
            ),
        )
        self.drawer.create_image(spot[0], spot[1], anchor="nw", image=self.switch_picture)
        x = spot[0] + self._switch_edge
        for text, font, width in self._switch_words:
            self.drawer.create_text(x, spot[1] + spot[3] // 2, text=text, font=font, anchor="w", fill=color)
            x += width + self._switch_gap
        self.switch_fill = fill

    def set_expanded(self, expanded: bool) -> None:
        """Open or close the › row (also used at start-up with the saved choice)."""
        if expanded == self.expanded:
            return
        bar = self._bar_pos()
        self.expanded = expanded
        if expanded:
            self._above = self._opens_above(bar)
        box = self._box(bar)
        self._x, self._y = box[0], box[1]
        self._set_hover(None)
        self._layout_rows()
        if not self.visible:
            return
        self.root.geometry(f"{box[2]}x{box[3]}+{box[0]}+{box[1]}")
        if self._hwnd:
            self.root.update_idletasks()
            winapi.show_no_activate(self._hwnd, *box)

    def toggle_drawer(self) -> None:
        self.set_expanded(not self.expanded)
        self.on_drawer(self.expanded)

    def toggle_translation(self) -> None:
        """A click on "বাং ⇄ EN": the button turns orange (or back) at once; the app saves the choice."""
        new = layout.translate_click(self.translation_on, self.translation_available)
        if new is None:  # English is spoken: nothing to translate
            return
        self.set_translation(new, self.translation_available)
        self.on_translate(new)

    def set_translation(self, on: bool, available: bool = True) -> None:
        """Show whether translation is on (orange) or off (greyed out while English is spoken)."""
        self.translation_on, self.translation_available = on, available
        if self.expanded:
            self._draw_row()

    def _on_hover(self, event: tk.Event) -> None:
        self._set_hover(layout.spot_at(self._spots[event.widget], event.x, event.y))

    def _set_hover(self, name: str | None) -> None:
        if name == self._hover:
            return
        self._hover = name
        for canvas in (self.bar, self.drawer):
            canvas.config(cursor="hand2" if name else "")
        self._redraw()
        if name == "settings" and self._press is None:
            left, top, width, _height = self._spots[self.drawer]["settings"]
            x = self.drawer.winfo_rootx() + left + width // 2
            self.tooltip.later(layout.SETTINGS_WORD, x, self.drawer.winfo_rooty() + top, self._palette)
        else:
            self.tooltip.hide()

    def _on_press(self, event: tk.Event) -> None:
        self.tooltip.hide()
        self._press = (event.x_root, event.y_root, self._x, self._y)
        self._pressed = layout.spot_at(self._spots.get(event.widget, {}), event.x, event.y)
        self._dragging = False

    def _on_motion(self, event: tk.Event) -> None:
        if self._press is None:
            return
        px, py, wx, wy = self._press
        dx, dy = event.x_root - px, event.y_root - py
        if self._dragging or layout.is_drag(dx, dy, self._pressed is not None, self._px(100) / 100):
            self._dragging = True
            self._move(wx + dx, wy + dy)

    def _on_release(self, event: tk.Event) -> None:
        if self._press is None:
            return
        self._press = None
        if self._dragging:
            self._dragging = False
            self.saved_pos = self._bar_pos()
            self.on_moved(*self.saved_pos)
            return
        # Released without dragging: a click on the button where the press began, also when the finger slid
        # to its edge meanwhile (T1.34, fix log #13).
        name, now = self._pressed, time.monotonic()
        last, self._last_click = self._last_click, (name, now)
        if name is not None and not layout.is_second_of_double_click(last[0], name, now - last[1]):
            self._clicks[name]()

    # ------------------------------------------------------------ public API
    def show(self, state: str = "listening") -> None:
        """Bring the panel on screen (if hidden) in ``state``."""
        self._apply_theme()
        if state in ("opening", "listening"):
            self._shown_level = 0.0
        self.set_state(state)
        # It may wait on screen for days; meanwhile the monitor it was on can be gone (fix log #16).
        if self.visible and winapi.point_on_screen(*self._middle(self._bar_pos())):
            return
        x, y, width, height = self._place()
        if self._hwnd:
            self.root.update_idletasks()
            winapi.show_no_activate(self._hwnd, x, y, width, height)
        else:
            self.root.deiconify()
        self.visible = True
        self._kick_animation()

    def hide(self) -> None:
        """Off the screen: ✕, exit, or the end of speaking when the user wants that (T1.46)."""
        if self._hwnd:
            winapi.hide(self._hwnd)
        else:
            self.root.withdraw()
        self.visible = False
        self._set_hover(None)  # otherwise ✕ would still be lit when the panel comes back
        self._press = None
        self._dragging = False
        self._end_flash()

    def under_mouse(self) -> bool:
        """Is the mouse on the panel right now?"""
        if not self.visible:
            return False
        left, top, width, height = self._box(self._bar_pos())
        x, y = self.root.winfo_pointerxy()
        return left <= x < left + width and top <= y < top + height

    def set_state(self, state: str) -> None:
        self.state = state
        self._draw()  # first, so the mic's real width is known when the word is fitted
        self._show_title()
        self._kick_animation()

    def set_level(self, level: float) -> None:
        self._level = level

    def set_badge(self, on: bool) -> None:
        """Show "EN" while Bangla → English translation is on."""
        if on == self.badge_on:
            return
        self.badge_on = on
        self._draw_bar()  # the word gets less or more room

    def flash(self, word: str, ms: int = FLASH_MS) -> None:
        """One short word ("নেট নেই") for a few seconds; the app shows details in a notification."""
        self._end_flash()
        self._flash_text, self._flash_until = word, time.monotonic() + ms / 1000
        self._show_title()
        self._flash_job = self.root.after(ms, self._end_flash)

    def flash_left(self) -> float:
        """Seconds that such a word stays on the panel from now on."""
        return 0.0 if self._flash_text is None else max(0.0, self._flash_until - time.monotonic())

    # ------------------------------------------------------------ words
    def _end_flash(self) -> None:
        if self._flash_job:
            self.root.after_cancel(self._flash_job)
            self._flash_job = None
        if self._flash_text is not None:
            self._flash_text = None
            self._show_title()

    def _show_title(self) -> None:
        text = self._flash_text if self._flash_text is not None else layout.TITLES.get(self.state, "")
        self.bar.itemconfig(self._title_item, text=text, font=self._title_font(text))

    def title_text(self) -> str:
        """The word now on the panel (the smoke test reads it)."""
        return str(self.bar.itemcget(self._title_item, "text"))

    def title_room(self) -> int:
        """Pixels left for the word between the mic and "EN" or ›."""
        return self._spots[self.bar]["word"][2]

    def _title_font(self, text: str) -> tkfont.Font:
        room = self.title_room()
        for font in self._title_fonts:
            if font.measure(text) <= room:
                return font
        return self._title_fonts[-1]

    # ------------------------------------------------------------ drawing
    def _kick_animation(self) -> None:
        if self._anim_job is None and self.visible and self.state in layout.ANIMATED_STATES:
            self._anim_job = self.root.after(ANIMATE_MS, self._animate)

    def _animate(self) -> None:
        if not self.visible or self.state not in layout.ANIMATED_STATES:
            self._anim_job = None  # waiting or typing: no timer, no CPU
            return
        target = self._level if self.state == "hearing" else 0.0
        self._shown_level += (target - self._shown_level) * 0.35
        self._draw()
        self._anim_job = self.root.after(ANIMATE_MS, self._animate)

    def _draw(self) -> None:
        """Show the button image for the current state; images are cached, so this is cheap."""
        step = layout.level_step(self._shown_level) if self.state == "hearing" else None
        key = (self.state, step)
        if key == self._drawn:
            return
        fill = layout.state_color(self.state)
        ring = None if step is None else step / layout.LEVEL_STEPS
        self.mic_picture = self._picture(
            ("mic", *key),
            lambda: panel_art.mic_button(
                self._px(layout.MIC_SIZE),
                panel_art.crop(self._panes[self.bar], self._spots[self.bar]["mic"]),
                fill,
                layout.glyph_color(fill),
                ring=ring,
                font_path=self._font_path,
            ),
        )
        self.bar.itemconfig(self._mic_item, image=self.mic_picture)
        self._drawn = key
