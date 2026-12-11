"""T1.09: the panel opens bottom-right, remembers where it was dragged, and never opens off-screen."""

import pytest

from bangla_voice import panel_layout as pl

AREA = (0, 0, 1920, 1040)  # 1080p screen minus a 40 px taskbar


def test_first_time_bottom_right_corner():
    assert pl.default_position(AREA, 216, 56, 16) == (1920 - 216 - 16, 1040 - 56 - 16)


def test_saved_position_is_used_while_it_is_on_a_screen():
    assert pl.resolve_position((300, 40), AREA, 216, 56, 16, lambda x, y: True) == (300, 40)


def test_off_screen_position_falls_back_to_the_corner():
    # e.g. the panel was left on an external monitor that is now unplugged
    seen = []

    def on_screen(x, y):
        seen.append((x, y))
        return False

    assert pl.resolve_position((2500, 300), AREA, 216, 56, 16, on_screen) == pl.default_position(AREA, 216, 56, 16)
    assert seen == [(2500 + 108, 300 + 28)]  # the panel's centre is what must be visible


def test_no_saved_position_uses_the_corner():
    assert pl.resolve_position(None, AREA, 216, 56, 16, lambda x, y: True) == (1688, 968)


def test_tiny_screen_keeps_panel_inside():
    assert pl.default_position((0, 0, 100, 40), 216, 56, 16) == (0, 0)


def test_click_versus_drag():
    assert not pl.is_drag(0, 0)
    assert not pl.is_drag(3, -3)  # a shaky click is still a click
    assert pl.is_drag(4, 0)
    assert pl.is_drag(0, -10)


def test_level_steps():
    assert pl.level_step(0.0) == 0
    assert pl.level_step(1.0) == pl.LEVEL_STEPS
    assert pl.level_step(5.0) == pl.LEVEL_STEPS
    assert pl.level_step(-1.0) == 0


def test_windows_accent_colour_is_abgr():
    assert pl.accent_from_dword(0xFFD47800) == "#0078d4"
    assert pl.accent_from_dword(None) is None


def test_state_colours():
    assert pl.state_color("listening", "#123456") == "#123456"
    assert pl.state_color("hearing", "#123456") == "#123456"
    assert pl.state_color("processing", "#123456") == pl.PROCESSING
    assert pl.state_color("idle", "#123456") == pl.IDLE


def test_waiting_panel_has_a_word_and_does_not_animate():
    # T1.14: after a session the panel stays, waiting; it must cost no CPU (no 50 ms timer).
    assert pl.TITLES["idle"] == "ক্লিক করে বলুন"
    assert "idle" not in pl.ANIMATED_STATES and "processing" not in pl.ANIMATED_STATES
    assert set(pl.ANIMATED_STATES) == {"listening", "hearing"}


def test_mic_click_starts_when_waiting_and_finishes_when_listening():
    # Owner: Ctrl+Alt *and* a click on the mic both start speaking ("দুইটা অপশনই রাখতে হবে").
    assert pl.mic_click_action(session_active=False, capturing=False) == "start"
    assert pl.mic_click_action(session_active=True, capturing=True) == "finish"
    assert pl.mic_click_action(session_active=True, capturing=False) is None  # still typing the last words


def test_settings_and_help_wait_until_the_user_stops_speaking():
    # T1.16: those windows take keyboard focus; opened mid-speech, the words would be typed into them.
    assert pl.window_click_action(session_active=False) == "open"
    assert pl.window_click_action(session_active=True) == "after_session"


def test_drawer_opens_above_the_bar_when_there_is_room():
    assert pl.drawer_opens_above(bar_y=968, drawer_height=40, area_top=0)  # default bottom-right spot
    assert pl.drawer_opens_above(bar_y=40, drawer_height=40, area_top=0)
    assert not pl.drawer_opens_above(bar_y=39, drawer_height=40, area_top=0)  # dragged to the top edge
    assert not pl.drawer_opens_above(bar_y=-1000, drawer_height=40, area_top=-1030)  # monitor above


def test_bar_stays_put_when_the_drawer_opens_and_closes():
    # Above: the window grows upwards, so the mic and ✕ don't jump under the mouse.
    assert pl.window_box((1688, 968), 216, 56, 40, expanded=False, above=True) == (1688, 968, 216, 56)
    assert pl.window_box((1688, 968), 216, 56, 40, expanded=True, above=True) == (1688, 928, 216, 96)
    assert pl.window_box((300, 10), 216, 56, 40, expanded=True, above=False) == (300, 10, 216, 96)
    for expanded in (False, True):
        for above in (False, True):
            x, y, _w, _h = pl.window_box((500, 600), 216, 56, 40, expanded, above)
            assert pl.bar_origin((x, y), 40, expanded, above) == (500, 600)


def test_arrow_points_where_the_row_goes():
    assert pl.arrow_points_up(expanded=False, above=True)  # closed, opens upwards
    assert not pl.arrow_points_up(expanded=True, above=True)  # open above: points back down
    assert not pl.arrow_points_up(expanded=False, above=False)
    assert pl.arrow_points_up(expanded=True, above=False)


def test_drawer_words():
    assert (pl.OUTPUT_BANGLA, pl.OUTPUT_ENGLISH) == ("বাং", "EN")
    assert pl.SETTINGS_WORD == "সেটিংস"


@pytest.mark.parametrize(
    ("fill", "glyph"), [("#0067c0", "#ffffff"), ("#000000", "#ffffff"), ("#ffff00", "#1b1b1b"), ("#ffffff", "#1b1b1b")]
)
def test_microphone_stays_readable_on_any_accent(fill, glyph):
    assert pl.glyph_color(fill) == glyph


def test_theme_palettes():
    assert pl.palette(light=True) is pl.LIGHT
    assert pl.palette(light=False) is pl.DARK
    assert pl.LIGHT.bg != pl.DARK.bg


def test_mix():
    assert pl.mix("#ffffff", "#000000", 1.0) == "#ffffff"
    assert pl.mix("#ffffff", "#000000", 0.0) == "#000000"
    assert pl.mix("#ff0000", "#0000ff", 0.5) == "#800080"


def test_error_short_word_and_detail():
    from bangla_voice.engine import MIC_ERROR, NET_ERROR

    assert pl.split_error(MIC_ERROR)[0] == "মাইক নেই"
    assert pl.split_error(NET_ERROR)[0] == "নেট নেই"
    for message in (MIC_ERROR, NET_ERROR):
        short, detail = pl.split_error(message)
        assert len(short) <= 10 and len(detail) > len(short)  # short on the panel, detail in a notification
    assert pl.split_error("শুধু শিরোনাম") == ("শুধু শিরোনাম", "শুধু শিরোনাম")
