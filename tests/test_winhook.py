"""The keyboard hook's own rules (no Windows needed): Enter and Esc while the user speaks, and just after."""

import pytest

from bangla_voice import winapi, winhook

ENTER, ESC = winapi.VK_RETURN, winapi.VK_ESCAPE


class Clock:
    def __init__(self):
        self.now = 100.0

    def monotonic(self):
        return self.now


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()
    monkeypatch.setattr(winhook, "time", clock)
    return clock


def hook():
    posted = []
    return winhook.KeyboardHook(posted.append), posted


def test_enter_and_esc_belong_to_the_user_unless_they_speak(clock):
    keys, posted = hook()
    assert not keys._handle(ENTER, 0x1C, True) and not keys._handle(ENTER, 0x1C, False)
    keys.capture_keys = True
    assert keys._handle(ENTER, 0x1C, True) and keys._handle(ENTER, 0x1C, False)
    assert posted == [("hotkey", "enter")]


def test_an_esc_that_is_still_held_down_does_not_reach_the_users_app(clock):
    # Esc ends the session at once. Windows repeats a held key (first after up to 1 s, then ~30 times a second):
    # the repeats went to the user's app, where Esc may close a dialog or throw a form away (T1.48, fix log #15).
    keys, posted = hook()
    keys.capture_keys = True
    assert keys._handle(ESC, 0x01, True)
    keys.capture_keys = False  # the session is over
    for wait in (1.0, 0.03, 0.03, 0.03):
        clock.now += wait
        assert keys._handle(ESC, 0x01, True), "a repeat of the held key reached the app"
    assert keys._handle(ESC, 0x01, False)  # its release belongs to it
    assert posted == [("hotkey", "escape")]
    clock.now += 0.1
    assert not keys._handle(ESC, 0x01, True)  # a new press is the user's own again


def test_a_lost_release_does_not_cost_the_next_enter(clock):
    # Win + L or a UAC question while Enter is down: Windows never tells us that it was released.
    keys, posted = hook()
    keys.capture_keys = True
    assert keys._handle(ENTER, 0x1C, True)
    clock.now += 60
    assert keys._handle(ENTER, 0x1C, True)  # the next session: this Enter must finish it
    assert posted == [("hotkey", "enter")] * 2
    keys.capture_keys = False
    clock.now += 60
    assert not keys._handle(ENTER, 0x1C, True)
