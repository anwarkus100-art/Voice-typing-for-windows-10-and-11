"""App icon (a white microphone on the app's orange circle), drawn with Pillow.

The tray, the exe and the title bars of the app's windows show it. Until 1.7.0 it was green, although the
microphone everywhere in the app is orange (T1.48).
"""

from __future__ import annotations

from PIL import Image, ImageDraw

from .panel_layout import MIC_COLOR

WHITE = (255, 255, 255, 255)


def make_icon(size: int = 64) -> Image.Image:
    big = 256  # draw large, then downscale for smooth edges
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, big - 4, big - 4), fill=MIC_COLOR)
    d.rounded_rectangle((100, 44, 156, 150), radius=28, fill=WHITE)  # mic head
    d.arc((72, 82, 184, 186), start=0, end=180, fill=WHITE, width=14)  # holder
    d.rectangle((121, 184, 135, 210), fill=WHITE)  # stem
    d.rounded_rectangle((92, 204, 164, 218), radius=7, fill=WHITE)  # base
    return img.resize((size, size), Image.LANCZOS)


def save_ico(path: str) -> None:
    make_icon(256).save(path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (256, 256)])
