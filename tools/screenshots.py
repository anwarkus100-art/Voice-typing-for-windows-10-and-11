"""Pictures of the real panel, Settings, help and welcome windows on Windows, for the owner to look at (T1.26).

CI runs this and keeps the pictures as the artifact "screenshots". It checks nothing: what must be
right is checked in windows_smoke_test.py. Run: python tools/screenshots.py [folder]
"""

import pathlib
import sys
import time
import tkinter as tk

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

from PIL import ImageGrab

from bangla_voice import panel_layout, settings, support, winapi
from bangla_voice.help_window import HelpWindow
from bangla_voice.panel import Panel
from bangla_voice.settings_window import SettingsWindow
from bangla_voice.welcome_window import WelcomeWindow

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "screenshots")
OUT.mkdir(parents=True, exist_ok=True)


def settle(root: tk.Tk, seconds: float = 0.3) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        root.update()
        time.sleep(0.02)


def shot(root: tk.Tk, box: tuple[int, int, int, int], name: str) -> None:
    settle(root)
    options = {"include_layered_windows": True} if sys.platform == "win32" else {}
    ImageGrab.grab(bbox=box, **options).save(OUT / f"{name}.png")
    print("saved", name)


def desk(root: tk.Tk) -> tk.Toplevel:
    """Something colourful behind the panel, so the glass shows."""
    top = tk.Toplevel(root)
    top.overrideredirect(True)
    top.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")
    canvas = tk.Canvas(top, highlightthickness=0, bg="#f4f6fb")
    canvas.pack(fill="both", expand=True)
    for i, color in enumerate(("#2f6fd6", "#38a169", "#e0a100", "#c2417c", "#4b5563", "#1f9bb5")):
        for row in range(4):
            x, y = 40 + i * 190 + (row % 2) * 60, 40 + row * 180
            canvas.create_oval(x, y, x + 150, y + 150, fill=color, outline="")
    for y in range(20, 1400, 26):
        canvas.create_line(20, y, 1900, y, fill="#8a93a6")
    top.update()
    return top


def main() -> None:
    for light in (True, False):
        winapi.apps_use_light_theme = lambda light=light: light
        theme = "light" if light else "dark"
        root = tk.Tk()
        panel = Panel(root, on_mic=lambda: None, on_close=lambda: None)
        behind = desk(root)
        panel.saved_pos = (300, 300)
        box = (260, 230, 260 + panel._px(330), 230 + panel._px(180))
        panel.show("idle")
        shot(root, box, f"panel-{theme}-1-waiting")
        panel.set_state("hearing")
        panel.set_level(0.8)
        shot(root, box, f"panel-{theme}-2-hearing")
        panel.set_badge(True)
        panel.set_expanded(True)
        panel.set_translation(True)
        panel._set_hover("settings")
        settle(root, panel_layout.TOOLTIP_MS / 1000 + 0.3)
        shot(root, box, f"panel-{theme}-3-row-open")
        panel.hide()
        behind.destroy()

        for number in ("", "01700000000"):  # as it is now, and as it will be with a bKash number (made up)
            support.BKASH_NUMBER = number
            window = SettingsWindow(root, dict(settings.DEFAULTS), lambda event: None)
            window.show()
            settle(root)
            left, top = window.top.winfo_rootx(), window.top.winfo_rooty()
            box_w = (left, top, left + window.top.winfo_width(), top + window.top.winfo_height())
            name = f"settings-{theme}" + ("-with-donate" if number else "")
            if not number:
                shot(root, box_w, f"{name}-top")
                window.test_started()
                window.test_level(0.6, True)
            window.scroller.view.yview_moveto(1)
            shot(root, box_w, f"{name}-bottom")
            window.testing = False
            window.close()
        support.BKASH_NUMBER = ""
        for name, window in (("help", HelpWindow(root)), ("welcome", WelcomeWindow(root))):
            window.show()
            settle(root)
            left, top = window.top.winfo_rootx(), window.top.winfo_rooty()
            box_w = (left, top, left + window.top.winfo_width(), top + window.top.winfo_height())
            shot(root, box_w, f"{name}-{theme}")
            window.close()
        root.destroy()


main()
