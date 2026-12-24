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

from .panel_layout import Palette, mix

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


def glass(width: int, height: int, colors: Palette) -> Image.Image:
    """The panel's background: a pane of glass with light from above and a bright rim (owner, T1.26)."""
    column = Image.new("RGB", (1, height))
    for y in range(height):
        share = y / max(1, height - 1)
        column.putpixel((0, y), _rgb(mix(colors.bottom, colors.top, share)))
    img = column.resize((width, height))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, width - 1, height - 1), outline=_rgb(mix(colors.rim, colors.bottom, 0.6)))
    d.line((0, 0, width - 1, 0), fill=_rgb(colors.rim))
    return img


def _rgb(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def crop(pane: Image.Image, spot: tuple[int, int, int, int]) -> Image.Image:
    """The part of ``pane`` under a button at ``spot`` (left, top, width, height)."""
    left, top, width, height = spot
    return pane.crop((left, top, left + width, top + height))


def rounded(
    width: int,
    height: int,
    radius: int,
    fill: str,
    edge: str | None = None,
    fill_right: str | None = None,
) -> Image.Image:
    """A smooth rounded shape on nothing (RGBA), with an optional thin edge and a left-to-right blend.

    Tk cannot draw rounded corners, so shapes are drawn four times larger and shrunk, like the microphone.
    """
    s = SUPERSAMPLE
    radius = max(0, min(radius, width // 2, height // 2))
    box = (0, 0, width * s - 1, height * s - 1)
    mask = Image.new("L", (width * s, height * s), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=radius * s, fill=255)
    mask = mask.resize((width, height), Image.LANCZOS)
    body = Image.new("RGB", (width, height), fill)
    if fill_right is not None:
        row = Image.new("RGB", (width, 1))
        for x in range(width):
            row.putpixel((x, 0), _rgb(mix(fill_right, fill, x / max(1, width - 1))))
        body = row.resize((width, height))
    if edge is not None:
        inner = Image.new("L", (width * s, height * s), 0)
        inset = (s, s, width * s - 1 - s, height * s - 1 - s)
        ImageDraw.Draw(inner).rounded_rectangle(inset, radius=max(0, radius * s - s), fill=255)
        inner = inner.resize((width, height), Image.LANCZOS)
        body = Image.composite(body, Image.new("RGB", (width, height), edge), inner)
    body.putalpha(mask)
    return body


def on(background: Image.Image | str, art: Image.Image) -> Image.Image:
    """``art`` laid over a colour or a piece of the glass, as one opaque picture (what Tk shows best)."""
    if isinstance(background, str):
        background = Image.new("RGB", art.size, background)
    out = background.convert("RGBA")
    out.alpha_composite(art)
    return out.convert("RGB")


def pill(width: int, height: int, radius: int, background: Image.Image | str, fill: str) -> Image.Image:
    """A button background with smooth rounded corners (owner, T1.21: "কণাগুলো রাউন্ড করে দিও")."""
    return on(background, rounded(width, height, radius, fill))


def key_cap(width: int, height: int, radius: int, fill: str, shade: str, depth: int, rim: int = 0) -> Image.Image:
    """A keyboard key: ``fill`` with a darker lower edge, and a thin ``rim`` all around for a light key (RGBA)."""
    img = rounded(width, height, radius, shade)
    img.alpha_composite(rounded(width - 2 * rim, height - depth - rim, max(0, radius - rim), fill), (rim, rim))
    return img


def pointer(size: int, fill: str) -> Image.Image:
    """The mouse pointer, for "click where you want to write" (RGBA)."""
    s = size * SUPERSAMPLE
    img = Image.new("RGBA", (s, s), (*_rgb(fill), 0))
    outline = ((6, 3), (18, 13), (11.8, 13), (15.2, 20), (12.4, 21.3), (9.1, 14.3), (6, 18))
    ImageDraw.Draw(img).polygon([(x * s / 24, y * s / 24) for x, y in outline], fill=fill)
    return img.resize((size, size), Image.LANCZOS)


def toggle(width: int, height: int, is_on: bool, fill: str, knob: str) -> Image.Image:
    """A switch like on a phone: the knob is right when on (RGBA)."""
    img = rounded(width, height, height // 2, fill)
    gap = max(2, round(height * 0.15))
    size = height - 2 * gap
    img.alpha_composite(rounded(size, size, size // 2, knob), (width - gap - size if is_on else gap, gap))
    return img


def logo(size: int, radius: int, fill: str, glyph: str, font_path: str | None = None) -> Image.Image:
    """The microphone on a rounded orange square, for "সম্পর্কে" (RGBA)."""
    s = size * SUPERSAMPLE
    img = Image.new("RGBA", (s, s), (*_rgb(fill), 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=radius * SUPERSAMPLE, fill=fill)
    _draw_glyph(d, s / 2, s, glyph, font_path, 0.5)
    return img.resize((size, size), Image.LANCZOS)


def _draw_glyph(d: ImageDraw.ImageDraw, c: float, s: int, color: str, font_path: str | None, share: float) -> None:
    font = _font(font_path, round(s * share)) if font_path else None
    if font is not None:
        d.text((c, c), MIC_GLYPH, font=font, fill=color, anchor="mm")
    else:
        _draw_mic_shapes(d, c, round(s * share / 0.36), color)


def mic_button(
    size: int,
    background: Image.Image | str,
    fill: str,
    glyph: str,
    ring: float | None = None,
    font_path: str | None = None,
) -> Image.Image:
    """The round microphone button as an RGB image of ``size`` × ``size`` pixels.

    ``ring`` (0–1) draws the pulsing "hearing" ring; None draws no ring. ``background`` is a colour
    or the piece of glass under the button; the picture itself is opaque.
    """
    s = size * SUPERSAMPLE
    c = s / 2
    img = Image.new("RGBA", (s, s), (*_rgb(fill), 0))
    d = ImageDraw.Draw(img)
    radius = CIRCLE * s
    if ring is not None:
        outer = radius + s * (RING_MIN + RING_GROW * min(max(ring, 0.0), 1.0))
        d.ellipse((c - outer, c - outer, c + outer, c + outer), fill=(*_rgb(fill), round(255 * 0.35)))
    d.ellipse((c - radius, c - radius, c + radius, c + radius), fill=fill)
    _draw_glyph(d, c, s, glyph, font_path, 0.36)
    return on(background, img.resize((size, size), Image.LANCZOS))
