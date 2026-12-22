"""T1.26: the Settings window's colours and size (owner, ADR-019)."""

import pytest

from bangla_voice import look, settings
from bangla_voice.panel_layout import MIC_COLOR, contrast


@pytest.mark.parametrize("colors", [look.LIGHT, look.DARK])
def test_every_word_is_readable(colors):
    for background in (colors.window, colors.card):
        assert contrast(colors.text, background) >= 7
        assert contrast(colors.sub, background) >= 4.5
        assert contrast(colors.orange, background) >= 4.5
    for background in (colors.warm_a, colors.warm_b):  # the Ctrl + Alt card and Donate
        assert contrast(colors.text, background) >= 7
        assert contrast(colors.sub, background) >= 4.5
        assert contrast(colors.orange, background) >= 4.5
    assert contrast(colors.orange, colors.chosen) >= 4.5  # the chosen side-by-side button
    assert contrast(colors.text, colors.track) >= 4.5


def test_light_is_the_owners_off_white_never_pure_white():
    assert look.look(True) is look.LIGHT and look.look(False) is look.DARK
    assert (look.LIGHT.window, look.LIGHT.card) == ("#f5f2ec", "#fcfaf6")
    assert "#ffffff" not in vars(look.LIGHT).values()
    assert look.ON == MIC_COLOR  # switches and buttons are the microphone's orange


def test_cards_scroll_only_when_the_screen_is_too_small():
    assert look.view_height(content=700, fixed=110, screen=1040) == 700  # full HD: everything at once
    small = look.view_height(content=800, fixed=110, screen=728)  # a 1366 x 768 laptop with its taskbar
    assert small + 110 < 728 and small > 500
    assert look.view_height(content=800, fixed=110, screen=100) == 120  # never nothing


def test_a_click_finds_the_right_side_by_side_button():
    widths = [120, 50, 60]
    assert [look.segment_at(x, widths) for x in (-3, 0, 119, 120, 169, 170, 229, 400)] == [0, 0, 0, 1, 1, 2, 2, 2]


def test_side_by_side_buttons_offer_exactly_the_real_choices():
    assert list(settings.LANGUAGE_BUTTONS) == list(settings.LANGUAGES)
    assert list(settings.INSERT_BUTTONS) == list(settings.INSERT_MODES)
