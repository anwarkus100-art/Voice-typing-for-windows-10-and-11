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


def test_state_colours():
    # Owner (T1.17): the mic is orange, not the Windows accent blue.
    assert pl.MIC_COLOR == "#ca5010"
    assert pl.state_color("listening") == pl.state_color("hearing") == pl.MIC_COLOR
    assert pl.state_color("processing") == pl.PROCESSING
    assert pl.state_color("idle") == pl.IDLE
    # Typing (blue) and waiting (grey) must look different from listening (orange).
    assert len({pl.MIC_COLOR, pl.PROCESSING, pl.IDLE}) == 3


def test_orange_mic_keeps_a_white_readable_glyph():
    assert pl.glyph_color(pl.MIC_COLOR) == "#ffffff"
    assert pl.contrast("#ffffff", pl.MIC_COLOR) >= 4.5
    assert pl.contrast("#ffffff", pl.PROCESSING) >= 4.5
    assert pl.contrast("#000000", "#ffffff") == pytest.approx(21)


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


def test_arrow_points_sideways():
    # Owner (T1.17): › next to ✕ while the row is closed, ‹ while it is open.
    assert pl.arrow_points_right(expanded=False)
    assert not pl.arrow_points_right(expanded=True)


def test_bar_is_wider_for_arrow_and_close_side_by_side():
    assert (pl.WIDTH, pl.HEIGHT) == (240, 56)  # owner: 216 → 240, height unchanged


def test_translate_button_turns_on_and_off_with_one_click():
    # Owner (T1.18): "বাং ⇄ EN"; a click turns it orange and starts translating, another click stops.
    assert pl.translate_click(on=False, available=True) is True
    assert pl.translate_click(on=True, available=True) is False
    # English is the spoken language: there is nothing to translate, the click does nothing.
    assert pl.translate_click(on=False, available=False) is None
    assert pl.translate_click(on=True, available=False) is None


def test_drawer_words():
    assert (pl.OUTPUT_BANGLA, pl.SWAP, pl.OUTPUT_ENGLISH) == ("বাং", "⇄", "EN")
    assert pl.SETTINGS_WORD == "সেটিংস"


def test_say_it_again_is_short_and_brief():
    assert pl.UNCLEAR_WORD == "আবার বলুন"
    assert pl.UNCLEAR_MS == 2000


@pytest.mark.parametrize(
    ("fill", "glyph"),
    [
        ("#0067c0", "#ffffff"),
        ("#ca5010", "#ffffff"),
        ("#f7630c", "#1b1b1b"),
        ("#000000", "#ffffff"),
        ("#ffff00", "#1b1b1b"),
    ],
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


# ---------- T1.25: never invite speech before the microphone hears (owner, ADR-017) ----------
def test_opening_word_and_grey_mic_until_the_microphone_hears():
    assert pl.TITLES["opening"] == "চালু হচ্ছে…"
    assert pl.TITLES["listening"] == pl.TITLES["hearing"] == "শুনছি…"
    assert "বলুন…" not in pl.TITLES.values()  # the old word invited speech too early
    assert pl.state_color("opening") == pl.IDLE  # grey: not hearing yet
    assert pl.state_color("listening") == pl.MIC_COLOR  # orange: speak now
    assert "opening" not in pl.ANIMATED_STATES  # waiting for the microphone costs no CPU


def test_a_click_while_the_microphone_starts_finishes_like_enter():
    assert pl.mic_click_action(session_active=True, capturing=True) == "finish"


# ---------- T1.21: ✕ at the top-right corner while the row is open; closer to the edge ----------
def test_close_moves_into_the_open_row_only_when_the_row_is_above():
    assert pl.close_in_row(expanded=True, above=True)  # the row's right end is the top-right corner
    assert not pl.close_in_row(expanded=False, above=True)  # small bar: ✕ on the bar
    assert not pl.close_in_row(expanded=True, above=False)  # row below: the bar is on top already


def test_close_sits_near_the_right_edge_but_is_not_clipped():
    # Owner: the gap right of ✕ looked odd (8 px). Windows 11 rounds the window corner, so not 0.
    assert 1 <= pl.CLOSE_RIGHT_GAP <= 3
    assert pl.PILL_RADIUS == 6  # owner's answer: slightly round, like Windows 11 buttons
