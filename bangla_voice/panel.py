"""The small floating voice panel, styled like Windows' own voice typing (Win + H).

* A rounded bar (Windows 11) that follows the Windows Light/Dark app theme.
* A smooth round microphone button in the Windows accent colour (``panel_art``).
* One short word ("বলুন…", "শুনছি…", "লিখছি…", or an error word) and a ✕.
* After a session it stays on screen, waiting ("ক্লিক করে বলুন", grey mic): a click on
  the mic speaks again. Only ✕ hides it (owner, T1.14). Waiting costs no CPU.
* A small "EN" shows when Bangla → English translation is on (T1.11).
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
CLOSE_GLYPH = ""  # "Cancel" (✕) in the Windows icon fonts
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
    ) -> None:
        self.root = root
        self.on_mic, self.on_close, self.on_moved = on_mic, on_close, on_moved
        self.scale = max(1.0, root.winfo_fpixels("1i") / 96.0)
        self.saved_pos: tuple[int, int] | None = None  # where the user dragged it; None = default corner
        self.state = "idle"
        self.visible = False
        self.badge_on = False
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
        self._theme: tuple[bool, str] | None = None
        self._palette = layout.DARK
        self._accent = layout.DEFAULT_ACCENT
        self._font_path = panel_art.icon_font_path(os.environ.get("WINDIR")) if winapi.IS_WINDOWS else None

        root.title("Baklipi")
        root.overrideredirect(True)
        root.attributes("-topmost", True)

        families = set(tkfont.families(root))
        icon_family = next((name for name in ICON_FONTS if name in families), None)
        self.mic = tk.Label(root, bd=0, highlightthickness=0, cursor="hand2")
        self.mic.grid(row=0, column=0, padx=(self._px(6), self._px(4)), pady=self._px(6))
        self._title_fonts = [tkfont.Font(root, family=FONT, size=size) for size in TITLE_SIZES]
        self.title = tk.Label(root, text="", font=self._title_fonts[0], anchor="w")
        self.title.grid(row=0, column=1, sticky="we")
        self.badge = tk.Label(root, text="EN", font=(FONT, 8, "bold"), bd=0, padx=self._px(3))
        self.close = tk.Label(
            root,
            text=CLOSE_GLYPH if icon_family else "✕",
            font=(icon_family or FONT, 9 if icon_family else 11),
            cursor="hand2",
            width=3,
        )
        self.close.grid(row=0, column=3, sticky="ns", padx=(0, self._px(8)), pady=self._px(12))
        root.columnconfigure(1, weight=1)

        # Child widgets carry the toplevel in their bindtags, so these see clicks anywhere on the panel.
        root.bind("<ButtonPress-1>", self._on_press)
        root.bind("<B1-Motion>", self._on_motion)
        root.bind("<ButtonRelease-1>", self._on_release)
        self.close.bind("<Enter>", lambda _e: self.close.config(bg=self._palette.hover, fg=self._palette.fg))
        self.close.bind("<Leave>", lambda _e: self.close.config(bg=self._palette.bg, fg=self._palette.sub))

        self._apply_theme()
        self.set_state("idle")  # draws the first image now, so a drawing problem shows at start-up
        self._prepare_native()

    def _px(self, value: float) -> int:
        return int(round(value * self.scale))

    def _size(self) -> tuple[int, int]:
        return self._px(layout.WIDTH), self._px(layout.HEIGHT)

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
        """Follow Windows' Light/Dark app mode and accent colour (checked each time the panel opens)."""
        light = winapi.apps_use_light_theme()
        accent = layout.accent_from_dword(winapi.accent_color_dword()) or layout.DEFAULT_ACCENT
        if self._theme == (light, accent):
            return
        self._theme = (light, accent)
        self._palette, self._accent = layout.palette(light), accent
        pal = self._palette
        self.root.configure(bg=pal.bg)
        self.mic.config(bg=pal.bg)
        self.title.config(bg=pal.bg, fg=pal.fg)
        self.close.config(bg=pal.bg, fg=pal.sub)
        self.badge.config(bg=pal.bg, fg=pal.fg)
        winapi.set_border_color(self._hwnd, pal.border)
        self._images.clear()
        self._drawn = None

    # ------------------------------------------------------------ position
    def _place(self) -> tuple[int, int, int, int]:
        width, height = self._size()
        area = winapi.work_area() or (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        self._x, self._y = layout.resolve_position(
            self.saved_pos, area, width, height, self._px(layout.MARGIN), winapi.point_on_screen
        )
        self.root.geometry(f"{width}x{height}+{self._x}+{self._y}")
        return self._x, self._y, width, height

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
            self.saved_pos = (self._x, self._y)
            self.on_moved(self._x, self._y)
        elif event.widget is self.close:
            self.on_close()
        elif event.widget is self.mic:
            self.on_mic()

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
        """Pixels left for the word between the mic, the "EN" badge and the ✕."""
        used = self._px(6) + self.mic.winfo_reqwidth() + self._px(4)
        used += self.close.winfo_reqwidth() + self._px(8)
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
            fill = layout.state_color(self.state, self._accent)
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
