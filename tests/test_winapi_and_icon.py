import ctypes

import pytest

from bangla_voice import winapi
from bangla_voice.icon import make_icon, save_ico
from bangla_voice.panel_layout import MIC_COLOR


@pytest.mark.skipif(ctypes.sizeof(ctypes.c_void_p) != 8, reason="64-bit layout")
def test_struct_sizes_match_win64():
    assert ctypes.sizeof(winapi.INPUT) == 40
    assert ctypes.sizeof(winapi.KBDLLHOOKSTRUCT) == 24
    assert ctypes.sizeof(winapi.MONITORINFO) == 40


def test_unicode_inputs_for_bangla_and_newline():
    inputs = winapi.unicode_inputs("বা\n")
    # ব + া = 2 code units, each down+up; newline = Enter down+up
    assert len(inputs) == 6
    assert inputs[0].ki.wScan == ord("ব") and inputs[0].ki.dwFlags == winapi.KEYEVENTF_UNICODE
    assert inputs[1].ki.dwFlags == winapi.KEYEVENTF_UNICODE | winapi.KEYEVENTF_KEYUP
    assert inputs[4].ki.wVk == winapi.VK_RETURN


def test_unicode_inputs_surrogate_pair():
    assert len(winapi.unicode_inputs("😀")) == 4  # two UTF-16 units


def test_windows_functions_are_safe_noops_elsewhere():
    if winapi.IS_WINDOWS:
        pytest.skip("Linux-only check")
    winapi.tap(winapi.VK_BACK)
    assert winapi.foreground_window() == 0
    assert winapi.acquire_single_instance("x") is True


def test_icon(tmp_path):
    img = make_icon(64)
    assert img.size == (64, 64)
    assert img.getpixel((32, 4))[3] > 0  # circle drawn
    save_ico(str(tmp_path / "app.ico"))
    assert (tmp_path / "app.ico").stat().st_size > 1000


def test_the_icon_has_the_colour_of_the_microphone_in_the_app():
    # T1.48: the tray icon and the exe were green while the panel, Settings and the help show an orange microphone.
    red, green, blue, alpha = make_icon(64).getpixel((8, 32))
    want = tuple(int(MIC_COLOR[i : i + 2], 16) for i in (1, 3, 5))
    assert alpha == 255 and max(abs(a - b) for a, b in zip((red, green, blue), want, strict=True)) <= 3
