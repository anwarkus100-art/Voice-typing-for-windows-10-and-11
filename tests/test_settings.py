from bangla_voice import settings


def test_defaults_when_file_missing(tmp_path):
    loaded = settings.load(tmp_path / "missing.json")
    assert loaded == settings.DEFAULTS
    assert loaded["language"] == "bn-BD"
    assert loaded["silence_timeout"] == 4.0  # owner: 4 s of silence ends dictation


def test_translation_is_off_until_the_user_turns_it_on():
    assert settings.DEFAULTS["translate_en"] is False
    assert not settings.translation_active(settings.DEFAULTS)
    assert settings.translation_active(dict(settings.DEFAULTS, translate_en=True))
    assert settings.translation_active(dict(settings.DEFAULTS, translate_en=True, language="bn-IN"))
    # English speech is never "translated" to English
    assert not settings.translation_active(dict(settings.DEFAULTS, translate_en=True, language="en-US"))
    assert settings.sanitize({"translate_en": "yes"})["translate_en"] is False


def test_panel_switch_turns_translation_on_and_off_for_bangla_only():
    # T1.16: one click on the panel's বাং/EN instead of the tray menu.
    current = dict(settings.DEFAULTS)
    assert settings.set_translation(current, True) and current["translate_en"] is True
    assert not settings.set_translation(current, True)  # already on: nothing to save
    assert settings.set_translation(current, False) and current["translate_en"] is False
    english = dict(settings.DEFAULTS, language="en-US")
    assert not settings.set_translation(english, True) and english["translate_en"] is False


def test_panel_row_starts_closed_and_is_remembered(tmp_path):
    assert settings.DEFAULTS["panel_expanded"] is False
    path = tmp_path / "s.json"
    settings.save(dict(settings.DEFAULTS, panel_expanded=True), path)
    assert settings.load(path)["panel_expanded"] is True
    assert settings.sanitize({"panel_expanded": 1})["panel_expanded"] is False


def test_the_panel_stays_on_screen_unless_the_user_wants_it_to_hide(tmp_path):
    # Owner (T1.46, ADR-031): "ডিফল্টে কন্টিনিউ স্ক্রিনে থাকবে এটাই রাখবা".
    assert settings.DEFAULTS["hide_when_done"] is False
    path = tmp_path / "s.json"
    settings.save(dict(settings.DEFAULTS, hide_when_done=True), path)
    assert settings.load(path)["hide_when_done"] is True
    assert settings.sanitize({"hide_when_done": "yes"})["hide_when_done"] is False


def test_default_timing_matches_settings_defaults():
    assert settings.timing_from(settings.DEFAULTS) == settings.Timing()


def test_roundtrip(tmp_path):
    path = tmp_path / "s.json"
    data = dict(settings.DEFAULTS, language="en-US", bangla_digits=False, pause_seconds=1.5)
    settings.save(data, path)
    assert settings.load(path) == data


def test_sanitize_rejects_bad_values():
    cleaned = settings.sanitize(
        {
            "language": "fr-FR",
            "insert_mode": 5,
            "bangla_digits": "yes",
            "pause_seconds": 0.01,
            "silence_timeout": 99,
            "initial_timeout": True,
            "unknown": 1,
        }
    )
    assert cleaned["language"] == "bn-BD"
    assert cleaned["insert_mode"] == "paste"
    assert cleaned["bangla_digits"] is True
    assert cleaned["pause_seconds"] == 0.5
    assert cleaned["silence_timeout"] == 15.0
    assert cleaned["initial_timeout"] == 8.0
    assert "unknown" not in cleaned


def test_corrupt_file_falls_back(tmp_path):
    path = tmp_path / "s.json"
    path.write_text("{not json", encoding="utf-8")
    assert settings.load(path) == settings.DEFAULTS
    path.write_text("[1, 2]", encoding="utf-8")
    assert settings.load(path) == settings.DEFAULTS


def test_timing_from_settings():
    timing = settings.timing_from(dict(settings.DEFAULTS, silence_timeout=4.0))
    assert timing.silence_timeout == 4.0
    assert timing.pause_seconds == 1.0


def test_panel_position_is_kept_only_when_valid(tmp_path):
    path = tmp_path / "s.json"
    settings.save(dict(settings.DEFAULTS, panel_x=1500, panel_y=-20), path)  # negative = left/top monitor
    loaded = settings.load(path)
    assert (loaded["panel_x"], loaded["panel_y"]) == (1500, -20)
    for bad in (
        {"panel_x": 10},
        {"panel_x": "10", "panel_y": 5},
        {"panel_x": True, "panel_y": 1},
        {"panel_x": 1.5, "panel_y": 2},
        {"panel_x": 10**9, "panel_y": 0},
    ):
        cleaned = settings.sanitize(bad)
        assert (cleaned["panel_x"], cleaned["panel_y"]) == (None, None), bad


def test_welcome_window_only_for_new_users():
    # T1.24 (owner, ADR-016): "শুধু প্রথমবার". Users updating from an earlier version already ran it.
    assert settings.welcome_due(dict(settings.DEFAULTS))
    assert not settings.welcome_due(dict(settings.DEFAULTS, first_run_done=True))


def test_a_crash_while_saving_keeps_the_old_settings(tmp_path, monkeypatch):
    # Before 1.5.0 the file was emptied first and then written: a power cut in between lost everything.
    path = tmp_path / "settings.json"
    settings.save(dict(settings.DEFAULTS, language="bn-IN"), path)

    def power_cut(self, *args, **kwargs):
        with open(self, "w", encoding="utf-8") as file:
            file.write('{"language": "bn-')
        raise OSError("power cut")

    monkeypatch.setattr(type(path), "write_text", power_cut)
    settings.save(dict(settings.DEFAULTS, language="en-US"), path)
    monkeypatch.undo()
    assert settings.load(path)["language"] == "bn-IN"


def test_the_chosen_microphone_is_remembered(tmp_path):
    path = tmp_path / "s.json"
    settings.save(dict(settings.DEFAULTS, microphone="হেডসেট (USB)"), path)
    assert settings.load(path)["microphone"] == "হেডসেট (USB)"
    assert settings.DEFAULTS["microphone"] == "" and settings.sanitize({"microphone": 3})["microphone"] == ""
