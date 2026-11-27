from bangla_voice import settings


def test_defaults_when_file_missing(tmp_path):
    loaded = settings.load(tmp_path / "missing.json")
    assert loaded == settings.DEFAULTS
    assert loaded["language"] == "bn-BD"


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
