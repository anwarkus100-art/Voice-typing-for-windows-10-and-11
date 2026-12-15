"""Smooth (anti-aliased) drawing of the panel's round microphone button with Pillow.

Tk's Canvas cannot smooth curved edges, which made the old microphone look jagged.
Here everything is drawn four times larger and then shrunk, so edges are smooth at
any display scale. The microphone symbol comes from Windows' own icon font
(Segoe Fluent Icons on Windows 11, Segoe MDL2 Assets on Windows 10) when present,
otherwise it is drawn with shapes. Pure: no Tk or Windows imports.
"""

from __future__ import annotations

import functools
import os

from PIL import Image, ImageDraw, ImageFont

from .panel_layout import mix

SUPERSAMPLE = 4
MIC_GLYPH = ""  # "Microphone" in Segoe Fluent Icons and Segoe MDL2 Assets
ICON_FONT_FILES = ("SegoeIcons.ttf", "segmdl2.ttf")  # Windows 11, then Windows 10
CIRCLE = 0.375  # button radius as a share of the image size
RING_MIN, RING_GROW = 0.04, 0.08  # "hearing" ring: gap outside the button, extra size at full level


def icon_font_path(windir: str | None) -> str | None:
    """Path of Windows' icon font, or None (then the microphone is drawn with shapes)."""
    if not windir:
        return None
    for name in ICON_FONT_FILES:
        path = os.path.join(windir, "Fonts", name)
        if os.path.isfile(path):
            return path
    return None


@functools.lru_cache(maxsize=8)
def _font(path: str, size: int) -> ImageFont.FreeTypeFont | None:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return None


def _draw_mic_shapes(d: ImageDraw.ImageDraw, c: float, s: int, color: str) -> None:
    """A microphone made of shapes, centred at (c, c) in an image of size ``s``."""
    d.rounded_rectangle((c - 0.06 * s, c - 0.17 * s, c + 0.06 * s, c + 0.04 * s), radius=0.06 * s, fill=color)
    holder = (c - 0.11 * s, c - 0.09 * s, c + 0.11 * s, c + 0.10 * s)
    d.arc(holder, start=0, end=180, fill=color, width=round(0.025 * s))
    d.rectangle((c - 0.0125 * s, c + 0.095 * s, c + 0.0125 * s, c + 0.15 * s), fill=color)
    d.rounded_rectangle((c - 0.07 * s, c + 0.14 * s, c + 0.07 * s, c + 0.165 * s), radius=0.0125 * s, fill=color)


def pill(width: int, height: int, radius: int, bg: str, fill: str) -> Image.Image:
    """A button background with smooth rounded corners (owner, T1.21: "কণাগুলো রাউন্ড করে দিও").

    Tk cannot draw rounded corners, so the shape is drawn four times larger and shrunk, like
    the microphone. The corners outside the shape are ``bg`` (the panel's background).
    """
    s = SUPERSAMPLE
    img = Image.new("RGB", (width * s, height * s), bg)
    radius = max(0, min(radius, width // 2, height // 2))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, width * s - 1, height * s - 1), radius=radius * s, fill=fill)
    return img.resize((width, height), Image.LANCZOS)


def mic_button(
    size: int,
    bg: str,
    fill: str,
    glyph: str,
    ring: float | None = None,
    font_path: str | None = None,
) -> Image.Image:
    """The round microphone button as an RGB image of ``size`` × ``size`` pixels.

    ``ring`` (0–1) draws the pulsing "hearing" ring; None draws no ring. The image is
    opaque (``bg`` around the circle) so it looks the same on every Tk version.
    """
    s = size * SUPERSAMPLE
    c = s / 2
    img = Image.new("RGB", (s, s), bg)
    d = ImageDraw.Draw(img)
    radius = CIRCLE * s
    if ring is not None:
        outer = radius + s * (RING_MIN + RING_GROW * min(max(ring, 0.0), 1.0))
        d.ellipse((c - outer, c - outer, c + outer, c + outer), fill=mix(fill, bg, 0.35))
    d.ellipse((c - radius, c - radius, c + radius, c + radius), fill=fill)
    font = _font(font_path, round(s * 0.36)) if font_path else None
    if font is not None:
        d.text((c, c), MIC_GLYPH, font=font, fill=glyph, anchor="mm")
    else:
        _draw_mic_shapes(d, c, s, glyph)
    return img.resize((size, size), Image.LANCZOS)
