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


def test_a_click_on_a_button_may_shake_more():
    # Owner (T1.34): › opened only at the 2nd or 3rd click. On a touchpad the finger slides a few pixels while it
    # presses; 4 pixels already counted as dragging the panel, and the click was lost (fix log #13).
    for dx, dy in ((4, 0), (6, 3), (-8, 5), (0, 11)):
        assert not pl.is_drag(dx, dy, on_button=True), (dx, dy)
    assert pl.is_drag(12, 0, on_button=True)  # the panel can still be dragged by a button
    # On a 150 % display the same finger movement is 1.5 times as many pixels.
    assert not pl.is_drag(16, 0, on_button=True, scale=1.5) and pl.is_drag(18, 0, on_button=True, scale=1.5)
    assert not pl.is_drag(5, 0, scale=1.5) and pl.is_drag(6, 0, scale=1.5)


def test_a_double_click_counts_once():
    # People double-click out of habit: the row opened and closed again at once, as if nothing had happened.
    assert pl.is_second_of_double_click("arrow", "arrow", 0.2)
    assert not pl.is_second_of_double_click("arrow", "arrow", 0.6)  # a real second click closes the row
    assert not pl.is_second_of_double_click("arrow", "settings", 0.2)  # › and then ⚙ quickly
    assert not pl.is_second_of_double_click(None, "arrow", 0.0)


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


def test_the_bar_is_small_and_thin():
    # Owner (T1.39, ADR-026): size 1 of the sample picture; it was 240 × 56 until 1.6.0.
    assert (pl.WIDTH, pl.HEIGHT, pl.DRAWER_HEIGHT) == (204, 42, 34)


def test_the_words_keep_their_size_on_the_small_bar():
    # Measured on Windows (CI, 1.6.0): "ক্লিক করে বলুন", the longest word, is 97 px wide at size 11 and
    # "EN" takes 21 px. At size 9, the smallest one, the word is 97 × 9 / 11 = 80 px wide.
    assert pl.bar_spots(round)["word"][2] >= 97
    assert pl.bar_spots(round, 21)["word"][2] >= 80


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


# ---------- T1.26: glass, only the ⚙ sign, and where everything sits ----------
def test_glass_is_see_through_only_with_windows_transparency_effects():
    assert pl.panel_alpha(False) == 1.0  # Settings → Colours → Transparency effects off: solid (R30)
    assert 0.8 <= pl.panel_alpha(True) <= 0.9  # the owner chose the light see-through glass, not a hint of it


@pytest.mark.parametrize("colors", [pl.LIGHT, pl.DARK])
@pytest.mark.parametrize("behind", ["#ffffff", "#808080", "#000000", "#ffd34d", "#2f6fd6"])
def test_words_stay_readable_on_the_glass_over_anything(colors, behind):
    def seen(color):
        return pl.seen_over(color, behind, pl.GLASS_ALPHA)

    for glass in (colors.top, colors.bg, colors.bottom):
        assert pl.contrast(seen(colors.fg), seen(glass)) >= 7
        assert pl.contrast(seen(colors.sub), seen(glass)) >= 4.5
    assert pl.contrast(seen(colors.fg), seen(colors.hover)) >= 4.5
    assert pl.contrast(seen("#ffffff"), seen(pl.MIC_COLOR)) >= 3  # the microphone sign


def _overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


@pytest.mark.parametrize("scale", [1.0, 1.25, 1.5, 2.0])
@pytest.mark.parametrize("badge", [0, 20])
def test_nothing_on_the_panel_overlaps_or_leaves_it(scale, badge):
    def px(value):
        return round(value * scale)

    rows = [(pl.bar_spots(px, round(badge * scale)), pl.HEIGHT)]
    rows += [(pl.bar_spots(px, round(badge * scale), close_here=False), pl.HEIGHT)]
    rows += [(pl.row_spots(px, round(80 * scale), here), pl.DRAWER_HEIGHT) for here in (True, False)]
    for spots, height in rows:
        names = list(spots)
        for name in names:
            left, top, w, h = spots[name]
            assert left >= 0 and top >= 0 and left + w <= px(pl.WIDTH) and top + h <= px(height), name
        for i, name in enumerate(names):
            assert not [other for other in names[i + 1 :] if _overlap(spots[name], spots[other])], name


def test_one_line_mic_word_arrow_close():
    spots = pl.bar_spots(round)
    assert spots["mic"][0] < spots["word"][0] < spots["arrow"][0] < spots["close"][0]
    assert spots["arrow"][1] == spots["close"][1]
    assert spots["close"][0] - (spots["arrow"][0] + spots["arrow"][2]) >= 2  # a gap: ✕ is not hit by mistake (R24)
    assert pl.WIDTH - (spots["close"][0] + spots["close"][2]) == pl.CLOSE_RIGHT_GAP
    assert pl.bar_spots(round, 20)["word"][2] < spots["word"][2]  # "EN" takes some of the word's room


def test_the_arrow_stays_under_the_mouse_when_the_row_opens():
    assert pl.bar_spots(round)["arrow"] == pl.bar_spots(round, close_here=False)["arrow"]
    assert "close" not in pl.bar_spots(round, close_here=False)


def test_the_row_has_the_gear_next_to_translation_and_close_in_the_corner():
    spots = pl.row_spots(round, 80)
    assert spots["switch"][0] < spots["settings"][0] < spots["help"][0] < spots["close"][0]
    assert spots["close"][0] == pl.bar_spots(round)["close"][0]  # right above where ✕ was
    # The word is gone; still easy to hit: a click anywhere in the row's height counts (T1.34).
    assert spots["settings"][2] >= 32 and pl.DRAWER_HEIGHT >= 32
    middle = spots["settings"][0] + spots["settings"][2] // 2
    assert pl.spot_at(spots, middle, 0) == pl.spot_at(spots, middle, pl.DRAWER_HEIGHT - 1) == "settings"
    assert "close" not in pl.row_spots(round, 80, close_here=False)


def test_a_click_lands_on_the_button_under_the_mouse():
    spots = pl.bar_spots(round, 20)
    for name in ("mic", "arrow", "close"):
        left, top, width, height = spots[name]
        assert pl.spot_at(spots, left, top) == name
        assert pl.spot_at(spots, left + width - 1, top + height - 1) == name
    for name in ("word", "badge"):  # nothing to click: this is where the panel is dragged
        left, top, width, height = spots[name]
        assert pl.spot_at(spots, left + width // 2, top + height // 2) is None
    assert pl.spot_at(spots, 0, 0) is None


def test_the_whole_height_of_the_bar_belongs_to_the_button():
    # T1.34: a click just above or below › did nothing; now everything over and under it is ›.
    spots = pl.bar_spots(round)
    for name in ("mic", "arrow", "close"):
        middle = spots[name][0] + spots[name][2] // 2
        assert pl.spot_at(spots, middle, 0) == name and pl.spot_at(spots, middle, pl.HEIGHT - 1) == name
    row = pl.row_spots(round, 80)
    assert pl.spot_at(row, row["help"][0] + 3, 0) == "help"


def test_loud_room_word_is_short():
    assert pl.NOISY_WORD == "শব্দ বেশি" and len(pl.NOISY_WORD) <= len(pl.TITLES["idle"])


# ---------- T1.46: the panel may leave the screen by itself when speaking is over ----------
class Clock:
    now = 50.0

    def __call__(self):
        return self.now


def hiding(enabled=True, ended="timeout", flash_left=0.0):
    clock = Clock()
    plan = pl.HideWhenDone(clock)
    plan.session_over(enabled, ended, flash_left)
    return plan, clock


def test_the_panel_stays_when_the_switch_is_off():
    plan, clock = hiding(enabled=False)
    for _ in range(5):
        assert not plan.due(mouse_on_panel=False)
        clock.now += 1000


def test_after_the_silence_the_panel_hides_at_once():
    # Owner: "কথা না বললে তিন-চার সেকেন্ড পরে": those 4 s are the silence itself; nothing is added to them.
    plan, _clock = hiding(ended="timeout")
    assert plan.due(mouse_on_panel=False)
    assert not plan.due(mouse_on_panel=False)  # once; the panel may be opened again


def test_after_enter_the_user_sees_for_a_moment_that_it_is_done():
    plan, clock = hiding(ended="finish")
    assert not plan.due(mouse_on_panel=False)
    clock.now += pl.HIDE_AFTER_ENTER
    assert plan.due(mouse_on_panel=False)


def test_an_error_word_is_read_before_the_panel_hides():
    plan, clock = hiding(ended="timeout", flash_left=2.4)
    clock.now += 2.3
    assert not plan.due(mouse_on_panel=False)
    clock.now += 0.2
    assert plan.due(mouse_on_panel=False)


def test_esc_hides_the_panel_at_once():
    plan, _clock = hiding(ended="cancel", flash_left=2.4)
    assert plan.due(mouse_on_panel=False)


def test_the_panel_never_hides_under_the_mouse():
    # The user may be about to click ›, ⚙ or the mic.
    plan, clock = hiding()
    for _ in range(3):
        assert not plan.due(mouse_on_panel=True)
        clock.now += 5
    assert plan.due(mouse_on_panel=False)  # as soon as the mouse has left


def test_speaking_again_keeps_the_panel():
    plan, clock = hiding(ended="finish")
    plan.session_started()
    clock.now += 60
    assert not plan.due(mouse_on_panel=False)
