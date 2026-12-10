"""T1.09: the microphone button is drawn smoothly at every display scale."""

import glob

import pytest

from bangla_voice import panel_art

BG, FILL, GLYPH = "#2b2b2b", "#0067c0", "#ffffff"


def _rgb(color):
    return tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))


def _close(pixel, color, tol=12):
    return all(abs(a - b) <= tol for a, b in zip(pixel, _rgb(color), strict=True))


@pytest.mark.parametrize("scale", [1.0, 1.25, 1.5, 2.0])
def test_button_size_follows_display_scale(scale):
    size = round(44 * scale)
    img = panel_art.mic_button(size, BG, FILL, GLYPH)
    assert img.size == (size, size)
    assert img.mode == "RGB"


def test_circle_background_and_microphone_colours():
    img = panel_art.mic_button(88, BG, FILL, GLYPH)
    assert _close(img.getpixel((0, 0)), BG)  # corner: panel background
    assert _close(img.getpixel((44, 44 - 30)), FILL)  # inside the circle, above the microphone
    assert _close(img.getpixel((44, 40)), GLYPH)  # the microphone head


def test_edges_are_smooth_not_jagged():
    # Anti-aliasing leaves in-between colours on the circle's edge; a jagged Tk Canvas would not.
    img = panel_art.mic_button(44, BG, FILL, GLYPH)
    colours = {img.getpixel((x, y)) for x in range(44) for y in range(44)}
    blends = [c for c in colours if not (_close(c, BG, 2) or _close(c, FILL, 2) or _close(c, GLYPH, 2))]
    assert len(blends) > 10


def test_hearing_ring_grows_with_the_voice_level():
    quiet = panel_art.mic_button(88, BG, FILL, GLYPH, ring=0.0)
    loud = panel_art.mic_button(88, BG, FILL, GLYPH, ring=1.0)
    no_ring = panel_art.mic_button(88, BG, FILL, GLYPH)
    edge = (44, 44 - 41)  # just outside the circle, inside the full ring
    assert _close(no_ring.getpixel(edge), BG)
    assert not _close(loud.getpixel(edge), BG)
    assert quiet.tobytes() != loud.tobytes()


def test_icon_font_lookup(tmp_path):
    assert panel_art.icon_font_path(None) is None
    assert panel_art.icon_font_path(str(tmp_path)) is None
    fonts = tmp_path / "Fonts"
    fonts.mkdir()
    (fonts / "segmdl2.ttf").write_bytes(b"x")
    assert panel_art.icon_font_path(str(tmp_path)).endswith("segmdl2.ttf")  # Windows 10
    (fonts / "SegoeIcons.ttf").write_bytes(b"x")
    assert panel_art.icon_font_path(str(tmp_path)).endswith("SegoeIcons.ttf")  # Windows 11 preferred


def test_broken_font_falls_back_to_drawn_microphone(tmp_path):
    bad = tmp_path / "bad.ttf"
    bad.write_bytes(b"not a font")
    img = panel_art.mic_button(88, BG, FILL, GLYPH, font_path=str(bad))
    assert _close(img.getpixel((44, 40)), GLYPH)


def test_real_font_renders_without_error():
    fonts = glob.glob("/usr/share/fonts/**/*.ttf", recursive=True) + glob.glob("C:/Windows/Fonts/segoeui.ttf")
    if not fonts:
        pytest.skip("no TrueType font on this machine")
    img = panel_art.mic_button(44, BG, FILL, GLYPH, font_path=fonts[0])
    assert img.size == (44, 44)
