"""The small floating voice panel, styled like Windows' own voice typing (Win + H).

* A rounded bar (Windows 11) that follows the Windows Light/Dark app theme.
* A smooth round microphone button in the Windows accent colour (``panel_art``).
* One short word ("বলুন…", "শুনছি…", "লিখছি…", or an error word) and a ✕.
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
ERROR_VISIBLE_MS = 3000


class Panel:
    def __init__(
        self,
        root: tk.Tk,
        on_finish: Callable[[], None],
        on_cancel: Callable[[], None],
        on_moved: Callable[[int, int], None] = lambda x, y: None,
    ) -> None:
        self.root = root
        self.on_finish, self.on_cancel, self.on_moved = on_finish, on_cancel, on_moved
        self.scale = max(1.0, root.winfo_fpixels("1i") / 96.0)
        self.saved_pos: tuple[int, int] | None = None  # where the user dragged it; None = default corner
        self.state = "listening"
        self.visible = False
        self._level = 0.0
        self._shown_level = 0.0
        self._drawn: tuple | None = None
        self._images: dict[tuple, ImageTk.PhotoImage] = {}
        self._hide_job: str | None = None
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
        self.title = tk.Label(root, text="", font=(FONT, 11), anchor="w")
        self.title.grid(row=0, column=1, sticky="we")
        self.close = tk.Label(
            root,
            text=CLOSE_GLYPH if icon_family else "✕",
            font=(icon_family or FONT, 9 if icon_family else 11),
            cursor="hand2",
            width=3,
        )
        self.close.grid(row=0, column=2, sticky="ns", padx=(0, self._px(8)), pady=self._px(12))
        root.columnconfigure(1, weight=1)

        # Child widgets carry the toplevel in their bindtags, so these see clicks anywhere on the panel.
        root.bind("<ButtonPress-1>", self._on_press)
        root.bind("<B1-Motion>", self._on_motion)
        root.bind("<ButtonRelease-1>", self._on_release)
        self.close.bind("<Enter>", lambda _e: self.close.config(bg=self._palette.hover, fg=self._palette.fg))
        self.close.bind("<Leave>", lambda _e: self.close.config(bg=self._palette.bg, fg=self._palette.sub))

        self._apply_theme()
        self.set_state("listening")  # draws the first image now, so a drawing problem shows at start-up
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
            self.on_cancel()
        elif event.widget is self.mic:
            self.on_finish()

    # ------------------------------------------------------------ public API
    def show(self) -> None:
        self._cancel_hide()
        self._apply_theme()
        self.set_state("listening")
        self._shown_level = 0.0
        x, y, width, height = self._place()
        if self._hwnd:
            self.root.update_idletasks()
            winapi.show_no_activate(self._hwnd, x, y, width, height)
        else:
            self.root.deiconify()
        self.visible = True
        if self._anim_job is None:
            self._anim_job = self.root.after(ANIMATE_MS, self._animate)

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
        self._press = None
        self._dragging = False

    def set_state(self, state: str) -> None:
        self.state = state
        if state in layout.TITLES:
            self.title.config(text=layout.TITLES[state])
        self._draw()

    def set_level(self, level: float) -> None:
        self._level = level

    def show_error(self, short: str, hide_after_ms: int = ERROR_VISIBLE_MS) -> None:
        """One short word on the panel ("মাইক নেই"); the app shows details in a notification."""
        if not self.visible:
            self.show()
        self.state = "error"
        self.title.config(text=short)
        self._draw()
        self.hide(hide_after_ms)

    # ------------------------------------------------------------ drawing
    def _cancel_hide(self) -> None:
        if self._hide_job:
            self.root.after_cancel(self._hide_job)
            self._hide_job = None

    def _animate(self) -> None:
        if not self.visible:
            self._anim_job = None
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
