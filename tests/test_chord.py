from bangla_voice.chord import ARMED, CANCEL, FIRE, ChordDetector

LCTRL, RCTRL, LALT, RALT = 0xA2, 0xA3, 0xA4, 0xA5
SHIFT, DELETE, T = 0xA0, 0x2E, 0x54


def test_hold_fires_once():
    d = ChordDetector(hold_seconds=0.25)
    assert d.key_down(LCTRL, 0.0) == []
    assert d.key_down(LALT, 0.05) == [ARMED]
    assert d.poll(0.2) == []
    assert d.poll(0.31) == [FIRE]
    assert d.poll(0.5) == []
    # Auto-repeat of the held keys does not re-arm
    assert d.key_down(LCTRL, 0.6) == []
    assert d.key_up(LALT, 1.0) == []
    assert d.key_up(LCTRL, 1.1) == []


def test_quick_tap_fires_on_release():
    d = ChordDetector()
    d.key_down(LALT, 0.0)
    assert d.key_down(RCTRL, 0.02) == [ARMED]
    assert d.key_up(RCTRL, 0.1) == [FIRE]
    assert d.key_up(LALT, 0.12) == []


def test_ctrl_alt_del_fast_never_fires():
    d = ChordDetector()
    d.key_down(LCTRL, 0.0)
    d.key_down(LALT, 0.02)
    assert d.key_down(DELETE, 0.1) == []
    assert d.poll(1.0) == []
    d.key_up(DELETE, 1.1)
    assert d.key_up(LALT, 1.2) == []


def test_slow_shortcut_cancels_after_fire():
    d = ChordDetector()
    d.key_down(LCTRL, 0.0)
    d.key_down(LALT, 0.0)
    assert d.poll(0.3) == [FIRE]
    assert d.key_down(T, 0.5) == [CANCEL]
    assert d.key_down(T, 0.55) == []  # auto-repeat: only one cancel


def test_other_modifier_held_first_spoils():
    d = ChordDetector()
    d.key_down(SHIFT, 0.0)
    d.key_down(LCTRL, 0.0)
    assert d.key_down(LALT, 0.0) == []
    assert d.poll(1.0) == []
    assert d.key_up(LALT, 1.1) == []


def test_chord_works_again_after_release():
    d = ChordDetector()
    for start in (0.0, 5.0):
        d.key_down(LCTRL, start)
        d.key_down(LALT, start)
        assert d.poll(start + 0.3) == [FIRE]
        d.key_up(LCTRL, start + 0.4)
        d.key_up(LALT, start + 0.4)


def test_sync_forgets_lost_key_ups():
    d = ChordDetector()
    d.key_down(LCTRL, 0.0)
    d.key_down(LALT, 0.0)
    d.poll(0.3)  # fired, then Ctrl+Alt+Del: secure desktop swallows the key-ups
    d.key_down(DELETE, 0.4)
    physically_down = {LCTRL}
    d.sync(lambda vk: vk in physically_down, exclude=LCTRL)
    d.key_down(LCTRL, 10.0)
    assert d.key_down(LALT, 10.0) == [ARMED]
    assert d.poll(10.3) == [FIRE]
