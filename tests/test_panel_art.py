"""T1.09: the microphone button is drawn smoothly at every display scale."""

import glob

import pytest

from bangla_voice import panel_art, panel_layout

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


# ---------- T1.21: "বাং ⇄ EN" with rounded corners (owner: "কণাগুলো রাউন্ড করে দিও", 6 px) ----------
@pytest.mark.parametrize("scale", [1.0, 1.5])
def test_pill_has_rounded_corners_in_the_panel_background(scale):
    width, height, radius = round(80 * scale), round(26 * scale), round(6 * scale)
    img = panel_art.pill(width, height, radius, BG, "#ca5010")
    assert img.size == (width, height) and img.mode == "RGB"
    for corner in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
        assert _close(img.getpixel(corner), BG), corner  # outside the rounded corner: panel colour
    assert _close(img.getpixel((width // 2, height // 2)), "#ca5010")  # the button itself
    assert _close(img.getpixel((width // 2, 0)), "#ca5010", tol=40)  # straight top edge: filled
    assert _close(img.getpixel((0, height // 2)), "#ca5010", tol=40)  # straight left edge: filled


def test_pill_corner_is_smooth_and_only_slightly_round():
    img = panel_art.pill(80, 26, 6, BG, FILL)
    # 6 px, like Windows 11 buttons: a few pixels in from the corner it is already the button.
    assert _close(img.getpixel((6, 6)), FILL)
    corner_colours = {img.getpixel((x, y)) for x in range(6) for y in range(6)}
    assert any(not (_close(c, BG, 2) or _close(c, FILL, 2)) for c in corner_colours)  # anti-aliased


def test_square_pill_when_radius_is_zero():
    img = panel_art.pill(40, 20, 0, BG, FILL)
    assert _close(img.getpixel((0, 0)), FILL)


# ---------- T1.26: glass and rounded shapes ----------
def _light(pixel):
    return sum(pixel[:3])


@pytest.mark.parametrize("colors", [panel_layout.LIGHT, panel_layout.DARK])
def test_glass_is_lit_from_above_and_has_a_bright_rim(colors):
    pane = panel_art.glass(240, 96, colors)
    assert pane.size == (240, 96) and pane.mode == "RGB"
    column = [_light(pane.getpixel((120, y))) for y in range(1, 95)]
    assert column == sorted(column, reverse=True) and column[0] > column[-1]
    assert _light(pane.getpixel((120, 0))) > _light(pane.getpixel((120, 95)))


def test_the_microphone_sits_on_the_glass_without_a_box_around_it():
    pane = panel_art.glass(240, 56, panel_layout.LIGHT)
    under = panel_art.crop(pane, (6, 6, 44, 44))
    button = panel_art.mic_button(44, under, "#ca5010", "#ffffff")
    for corner in ((0, 0), (43, 0), (0, 43), (43, 43)):
        assert button.getpixel(corner) == under.getpixel(corner)


def test_switch_knob_is_right_when_on_and_left_when_off():
    on = panel_art.toggle(40, 20, True, "#ca5010", "#ffffff")
    off = panel_art.toggle(40, 20, False, "#c9c3b8", "#ffffff")
    assert _light(on.getpixel((30, 10))) > _light(on.getpixel((10, 10)))
    assert _light(off.getpixel((10, 10))) > _light(off.getpixel((30, 10)))
    assert on.getpixel((0, 0))[3] == 0  # rounded: nothing in the corner


def test_card_has_an_edge_and_the_warm_card_blends_from_left_to_right():
    card = panel_art.on("#f5f2ec", panel_art.rounded(200, 80, 10, "#fcfaf6", "#404040"))
    assert _light(card.getpixel((100, 0))) < _light(card.getpixel((100, 40)))
    assert card.getpixel((0, 0)) == (0xF5, 0xF2, 0xEC)
    warm = panel_art.rounded(200, 80, 10, "#fdeadd", None, "#fcf7f1")
    assert _light(warm.getpixel((190, 40))) > _light(warm.getpixel((10, 40)))


def test_key_and_logo_draw():
    key = panel_art.key_cap(50, 30, 6, "#ca5010", "#8f380b", 2)
    assert key.getpixel((25, 10))[:3] == (0xCA, 0x50, 0x10) and key.getpixel((25, 29))[:3] == (0x8F, 0x38, 0x0B)
    logo = panel_art.logo(38, 9, "#ca5010", "#ffffff")
    colors = {logo.getpixel((x, 19))[:3] for x in range(38)}
    assert logo.size == (38, 38) and max(map(_light, colors)) > 600
