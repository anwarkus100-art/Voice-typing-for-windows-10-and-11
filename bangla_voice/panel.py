"""The small floating voice panel, styled like Windows' own voice typing (Win + H).

* A rounded bar (Windows 11) that follows the Windows Light/Dark app theme.
* One line (owner, T1.17): a smooth round orange microphone (``panel_art``), one short word
  ("বলুন…", "শুনছি…", "লিখছি…", or an error word), then a sideways › and ✕ at the right.
* After a session it stays on screen, waiting ("ক্লিক করে বলুন", grey mic): a click on
  the mic speaks again. Only ✕ hides it (owner, T1.14). Waiting costs no CPU.
* A small "EN" shows when Bangla → English translation is on (T1.11).
* The › arrow opens one extra row (T1.16): the "বাং ⇄ EN" button (one click turns
  translation on, orange; another turns it off; T1.18), ⚙ Settings and ? Help. The arrow
  then shows ‹. The bar itself keeps its size and never moves when the row opens.
* Opens at the bottom-right corner; the user can drag it anywhere and it
  opens there next time (``on_moved`` saves the spot).
* Recognised text is never shown here; it only appears in the user's app.

It never takes keyboard focus, so the cursor stays in the app the user is typing in.
Only the Tk thread may call this class.
"""

from __future__ import annotations

import os
import sys
import tkinter as tk
import tkinter.font as tkfont
from collections.abc import Callable

from PIL import ImageTk

from . import panel_art, winapi
from . import panel_layout as layout

FONT = "Nirmala UI" if sys.platform == "win32" else "TkDefaultFont"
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
        self._level = 0.0
        self._shown_level = 0.0
        self._drawn: tuple | None = None
        self._images: dict[tuple, ImageTk.PhotoImage] = {}
        self._anim_job: str | None = None
        self._hwnd = 0
        self._x = self._y = 0
        self._press: tuple[int, int, int, int] | None = None  # pointer x, y and window x, y at press
        self._dragging = False
        self._light: bool | None = None  # the Windows app theme the panel was last painted for
        self._palette = layout.DARK
        self._font_path = panel_art.icon_font_path(os.environ.get("WINDIR")) if winapi.IS_WINDOWS else None

        root.title("Baklipi")
        root.overrideredirect(True)
        root.attributes("-topmost", True)

        families = set(tkfont.families(root))
        self._icon_family = next((name for name in ICON_FONTS if name in families), None)
        symbol_family = next((name for name in SYMBOL_FONTS if name in families), FONT)
        width, height = self._size()
        drawer_height = self._px(layout.DRAWER_HEIGHT)

        # The bar, one line (owner, T1.17): mic · word · (EN) · › · ✕. Its size never changes (T1.16).
        self.bar = tk.Frame(root, width=width, height=height, bd=0, highlightthickness=0)
        self.bar.grid_propagate(False)
        self.mic = tk.Label(self.bar, bd=0, highlightthickness=0, cursor="hand2")
        self.mic.grid(row=0, column=0, padx=(self._px(6), self._px(4)), pady=self._px(6))
        self._title_fonts = [tkfont.Font(root, family=FONT, size=size) for size in TITLE_SIZES]
        self.title = tk.Label(self.bar, text="", font=self._title_fonts[0], anchor="w")
        self.title.grid(row=0, column=1, sticky="we")
        self.badge = tk.Label(self.bar, text="EN", font=(FONT, 8, "bold"), bd=0, padx=self._px(3))
        # › and ✕ side by side, the same height, with a small gap so ✕ is not hit by mistake (R24).
        button_pad = self._px(12)
        self.arrow = self._icon_label(self.bar, RIGHT_GLYPH)
        self.arrow.grid(row=0, column=3, sticky="nsew", padx=(0, self._px(3)), pady=button_pad)
        self.close = self._icon_label(self.bar, CLOSE_GLYPH)
        self.close.grid(row=0, column=4, sticky="nsew", padx=(0, self._px(8)), pady=button_pad)
        self.bar.columnconfigure(1, weight=1)
        self.bar.rowconfigure(0, weight=1)

        # The row the arrow opens: বাং ⇄ EN · ⚙ সেটিংস · ?
        self.drawer = tk.Frame(root, width=width, height=drawer_height, bd=0, highlightthickness=0)
        self.drawer.grid_propagate(False)
        self.drawer_line = tk.Frame(self.drawer, height=1, bd=0, highlightthickness=0)
        # One button (T1.18): a click anywhere on it turns translation on (orange) or off.
        self.switch = tk.Frame(self.drawer, bd=0, highlightthickness=0, cursor="hand2")
        self.out_bn = tk.Label(self.switch, text=layout.OUTPUT_BANGLA, font=(FONT, 9, "bold"), cursor="hand2")
        self.swap = tk.Label(self.switch, text=layout.SWAP, font=(symbol_family, 10), cursor="hand2")
        self.out_en = tk.Label(self.switch, text=layout.OUTPUT_ENGLISH, font=(FONT, 9, "bold"), cursor="hand2")
        self.out_bn.pack(side="left", padx=(self._px(8), 0), pady=self._px(3))
        self.swap.pack(side="left", padx=self._px(4), pady=self._px(3))
        self.out_en.pack(side="left", padx=(0, self._px(8)), pady=self._px(3))
        self.switch.grid(row=0, column=0, padx=(self._px(10), 0))
        self.settings_box = tk.Frame(self.drawer, bd=0, highlightthickness=0, cursor="hand2")
        self.gear = self._icon_label(self.settings_box, GEAR_GLYPH, width=2)
        self.gear.pack(side="left", padx=(self._px(4), 0))
        self.settings_word = tk.Label(self.settings_box, text=layout.SETTINGS_WORD, font=(FONT, 9), cursor="hand2")
        self.settings_word.pack(side="left", padx=(0, self._px(6)), pady=self._px(3))
        self.settings_box.grid(row=0, column=1)
        self.help = self._icon_label(self.drawer, HELP_GLYPH)
        self.help.grid(row=0, column=2, padx=(0, self._px(6)), pady=self._px(6), sticky="ns")
        self.drawer.columnconfigure(0, weight=1)
        self.drawer.columnconfigure(1, weight=1)
        self.drawer.rowconfigure(0, weight=1)
        self.bar.grid(row=0, column=0)

        # A release on one of these widgets is a click (if the press did not turn into a drag).
        settings_parts = (self.settings_box, self.gear, self.settings_word)
        switch_parts = (self.switch, self.out_bn, self.swap, self.out_en)
        self._clicks: dict[tk.Misc, Callable[[], None]] = {
            self.mic: lambda: self.on_mic(),
            self.close: lambda: self.on_close(),
            self.arrow: self.toggle_drawer,
            self.help: lambda: self.on_help(),
            **dict.fromkeys(switch_parts, self.toggle_translation),
            **dict.fromkeys(settings_parts, lambda: self.on_settings()),
        }
        hover_groups = {
            "close": (self.close,),
            "arrow": (self.arrow,),
            "switch": switch_parts,
            "settings": settings_parts,
            "help": (self.help,),
        }
        for name, widgets in hover_groups.items():
            for widget in widgets:
                widget.bind("<Enter>", lambda _e, name=name: self._set_hover(name), add="+")
                widget.bind("<Leave>", lambda _e: self._set_hover(None), add="+")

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

    def _icon_label(self, parent: tk.Misc, glyph: str, width: int = 3) -> tk.Label:
        """A small clickable glyph from the Windows icon font (or a plain character without it)."""
        if self._icon_family:
            return tk.Label(parent, text=glyph, font=(self._icon_family, 9), cursor="hand2", width=width)
        return tk.Label(parent, text=FALLBACK_GLYPHS[glyph], font=(FONT, 11), cursor="hand2", width=width)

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
        winapi.hide(self._hwnd)

    # ------------------------------------------------------------ theme
    def _apply_theme(self) -> None:
        """Follow Windows' Light/Dark app mode (checked each time the panel opens). The mic is always orange."""
        light = winapi.apps_use_light_theme()
        if self._light == light:
            return
        self._light = light
        self._palette = layout.palette(light)
        pal = self._palette
        for frame in (self.root, self.bar, self.drawer):
            frame.configure(bg=pal.bg)
        self.drawer_line.configure(bg=pal.border)
        self.mic.config(bg=pal.bg)
        self.title.config(bg=pal.bg, fg=pal.fg)
        self.badge.config(bg=pal.bg, fg=pal.fg)
        self._paint_buttons()
        winapi.set_border_color(self._hwnd, pal.border)
        self._images.clear()
        self._drawn = None

    # ------------------------------------------------------------ position
    def _area(self) -> tuple[int, int, int, int]:
        return winapi.work_area() or (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())

    def _box(self, bar: tuple[int, int]) -> tuple[int, int, int, int]:
        """The whole window for a bar at ``bar``, with the › row open or closed."""
        width, height = self._size()
        return layout.window_box(bar, width, height, self._px(layout.DRAWER_HEIGHT), self.expanded, self._above)

    def _bar_pos(self) -> tuple[int, int]:
        """Where the bar is now (the window's corner moves when the row opens above it)."""
        return layout.bar_origin((self._x, self._y), self._px(layout.DRAWER_HEIGHT), self.expanded, self._above)

    def _place(self) -> tuple[int, int, int, int]:
        width, height = self._size()
        area = self._area()
        bar = layout.resolve_position(
            self.saved_pos, area, width, height, self._px(layout.MARGIN), winapi.point_on_screen
        )
        self._above = layout.drawer_opens_above(bar[1], self._px(layout.DRAWER_HEIGHT), area[1])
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
        """Put the row above or below the bar (or hide it), and show › or ‹."""
        self.bar.grid_forget()
        self.drawer.grid_forget()
        bar_row = 0
        if self.expanded:
            bar_row, drawer_row = (1, 0) if self._above else (0, 1)
            self.drawer.grid(row=drawer_row, column=0)
            # The thin line sits between the row and the bar.
            line_y, anchor = (1.0, "sw") if self._above else (0.0, "nw")
            self.drawer_line.place(relx=0, rely=line_y, relwidth=1, anchor=anchor)
        self.bar.grid(row=bar_row, column=0)
        right = layout.arrow_points_right(self.expanded)
        self.arrow.config(text=self._glyph(RIGHT_GLYPH if right else LEFT_GLYPH))

    def set_expanded(self, expanded: bool) -> None:
        """Open or close the › row (also used at start-up with the saved choice)."""
        if expanded == self.expanded:
            return
        bar = self._bar_pos()
        self.expanded = expanded
        if expanded:
            self._above = layout.drawer_opens_above(bar[1], self._px(layout.DRAWER_HEIGHT), self._area()[1])
        box = self._box(bar)
        self._x, self._y = box[0], box[1]
        self._layout_rows()
        self._set_hover(None)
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
        self._paint_buttons()

    def _set_hover(self, name: str | None) -> None:
        if name != self._hover:
            self._hover = name
            self._paint_buttons()

    def _paint_buttons(self) -> None:
        """Colours of ✕, ›, the switch, ⚙ and ? for the theme, the mouse and the switch's choice."""
        pal = self._palette

        def back(name: str) -> str:
            return pal.hover if self._hover == name else pal.bg

        def front(name: str) -> str:
            return pal.fg if self._hover == name else pal.sub

        for name, widget in (("close", self.close), ("arrow", self.arrow), ("help", self.help)):
            widget.config(bg=back(name), fg=front(name))
        self.settings_box.config(bg=back("settings"))
        self.gear.config(bg=back("settings"), fg=front("settings"))
        self.settings_word.config(bg=back("settings"), fg=pal.fg)
        # "বাং ⇄ EN" is one pill: orange with white words while translating (owner, T1.18), plain when off,
        # greyed out while English is the spoken language.
        hovered = self._hover == "switch"
        if self.translation_on and self.translation_available:
            fill = layout.mix("#ffffff", layout.MIC_COLOR, 0.12) if hovered else layout.MIC_COLOR
            text = layout.glyph_color(layout.MIC_COLOR)
        else:
            fill = layout.mix(pal.fg, pal.bg, 0.16 if hovered and self.translation_available else 0.08)
            text = pal.fg if self.translation_available else pal.sub
        self.switch.config(bg=fill)
        for label in (self.out_bn, self.swap, self.out_en):
            label.config(bg=fill, fg=text)

    def _on_press(self, event: tk.Event) -> None:
        self._press = (event.x_root, event.y_root, self._x, self._y)
        self._dragging = False

    def _on_motion(self, event: tk.Event) -> None:
        if self._press is None:
            return
        px, py, wx, wy = self._press
        dx, dy = event.x_root - px, event.y_root - py
        if self._dragging or layout.is_drag(dx, dy):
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
        action = self._clicks.get(event.widget)
        if action is not None:
            action()

    # ------------------------------------------------------------ public API
    def show(self, state: str = "listening") -> None:
        """Bring the panel on screen (if hidden) in ``state``."""
        self._apply_theme()
        if state == "listening":
            self._shown_level = 0.0
        self.set_state(state)
        if self.visible:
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
        """Off the screen (✕). The app only hides it on ✕ and on exit."""
        if self._hwnd:
            winapi.hide(self._hwnd)
        else:
            self.root.withdraw()
        self.visible = False
        self._press = None
        self._dragging = False
        self._end_flash()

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
        if on:
            self.badge.grid(row=0, column=2, sticky="e", padx=(self._px(2), self._px(2)))
        else:
            self.badge.grid_remove()
        self._show_title()

    def flash(self, word: str, ms: int = FLASH_MS) -> None:
        """One short word ("নেট নেই") for a few seconds; the app shows details in a notification."""
        self._end_flash()
        self._flash_text = word
        self._show_title()
        self._flash_job = self.root.after(ms, self._end_flash)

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
        self.title.config(text=text, font=self._title_font(text))

    def title_room(self) -> int:
        """Pixels left for the word between the mic, the "EN" badge, › and ✕."""
        used = self._px(6) + self.mic.winfo_reqwidth() + self._px(4)
        used += self.arrow.winfo_reqwidth() + self._px(3) + self.close.winfo_reqwidth() + self._px(8)
        if self.badge_on:
            used += self.badge.winfo_reqwidth() + self._px(4)
        used += self._px(4)  # the label's own padding, and a little air
        return self._size()[0] - used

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
        image = self._images.get(key)
        if image is None:
            fill = layout.state_color(self.state)
            ring = None if step is None else step / layout.LEVEL_STEPS
            art = panel_art.mic_button(
                self._px(layout.MIC_SIZE),
                self._palette.bg,
                fill,
                layout.glyph_color(fill),
                ring=ring,
                font_path=self._font_path,
            )
            image = self._images[key] = ImageTk.PhotoImage(art, master=self.root)
        self.mic.config(image=image)
        self._drawn = key
