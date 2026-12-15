"""T1.22: news of a new version from the owner's website, every 7 days, told once, never auto-downloaded."""

import json

import pytest

from bangla_voice import __version__, settings, updates

DAY = 24 * 3600
PAGE = "https://github.com/anwarkus100-art/voice-typing-for-windows-10-and-11/releases/latest"


def _file(**fields):
    data = {"version": "9.0.0", "url": PAGE, "message": "নতুন ভার্সন এসেছে"}
    data.update(fields)
    return json.dumps({k: v for k, v in data.items() if v is not None}, ensure_ascii=False)


def test_the_file_is_on_the_owners_website_over_https():
    assert updates.UPDATE_URL == "https://arsolutionbd.com/baklipi/update.json"
    assert updates.is_allowed_url(updates.UPDATE_URL)


def test_checked_every_seven_days():
    # Owner: "এত তাড়াহুড়া নাই" → 7 days.
    assert updates.CHECK_EVERY == 7 * DAY
    now = 1_800_000_000
    assert updates.is_due(0, now)  # never checked
    assert not updates.is_due(now - 6 * DAY, now)
    assert updates.is_due(now - 7 * DAY, now)
    assert updates.is_due(now + DAY, now)  # the clock was set back: check rather than wait for years


def test_newer_versions_compare_as_numbers():
    assert updates.is_newer("1.10.0", "1.9.9")  # not as text
    assert updates.is_newer("2.0.0", "1.4.0")
    assert not updates.is_newer("1.4.0", "1.4.0")
    assert not updates.is_newer("1.3.9", "1.4.0")
    assert not updates.is_newer("v2", "1.4.0")


def test_a_good_file_is_read():
    update = updates.parse(_file(check_url="https://arsolutionbd.com/new/update.json"))
    assert update == updates.Update("9.0.0", PAGE, "নতুন ভার্সন এসেছে", "https://arsolutionbd.com/new/update.json")
    assert updates.notification(update) == "নতুন ভার্সন এসেছে"


def test_without_a_message_a_default_text_names_the_version():
    update = updates.parse(_file(message=None))
    assert "9.0.0" in updates.notification(update)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "not json",
        "[]",
        _file(version=None),
        _file(version="9"),
        _file(version="9.0.0; rm"),
        _file(url=None),
        _file(url="http://arsolutionbd.com/download"),  # unencrypted
        _file(url="https://evil.example.com/Baklipi.exe"),  # not an allowed site
        _file(url="javascript:alert(1)"),
        _file(url="https://arsolutionbd.com:8443/x"),
    ],
)
def test_a_broken_or_strange_file_is_ignored(text):
    assert updates.parse(text) is None


def test_a_strange_check_url_is_dropped_but_the_news_is_kept():
    update = updates.parse(_file(check_url="https://evil.example.com/update.json"))
    assert update is not None and update.check_url is None


def test_a_long_message_is_cut_to_one_short_line():
    update = updates.parse(_file(message="ক\n" * 500))
    assert len(update.message) <= updates.MAX_MESSAGE and "\n" not in update.message


def test_told_once_per_new_version():
    update = updates.parse(_file())
    assert updates.should_notify(update, already_told="", local="1.4.0")
    assert not updates.should_notify(update, already_told="9.0.0", local="1.4.0")  # told already
    same = updates.parse(_file(version=__version__))
    assert not updates.should_notify(same, already_told="")  # nothing new


def test_the_file_can_move_to_a_new_address():
    current = dict(settings.DEFAULTS)
    assert updates.check_address(current) == updates.UPDATE_URL
    updates.remember(current, updates.parse(_file(check_url="https://arsolutionbd.com/v2/update.json")))
    assert updates.check_address(current) == "https://arsolutionbd.com/v2/update.json"
    current["update_url"] = "https://evil.example.com/u.json"  # a hand-edited settings file
    assert updates.check_address(current) == updates.UPDATE_URL


def test_settings_line_only_for_a_newer_version_with_a_safe_page():
    current = dict(settings.DEFAULTS)
    assert updates.available(current) is None
    updates.remember(current, updates.parse(_file()))
    assert updates.available(current, local="1.4.0") == ("9.0.0", PAGE)
    assert updates.available(current, local="9.0.0") is None  # already updated
    current["update_page"] = "http://arsolutionbd.com"
    assert updates.available(current, local="1.4.0") is None


def test_settings_keep_the_update_state_and_reject_garbage():
    assert settings.DEFAULTS["update_check"] is True  # on by default; Settings can turn it off
    clean = settings.sanitize({"update_last_check": 1_800_000_000, "update_notified": "1.5.0"})
    assert clean["update_last_check"] == 1_800_000_000 and clean["update_notified"] == "1.5.0"
    for bad in (-5, "soon", True, 1.5):
        assert settings.sanitize({"update_last_check": bad})["update_last_check"] == 0


def test_fetch_refuses_addresses_that_are_not_allowed():
    with pytest.raises(ValueError):
        updates.fetch("http://arsolutionbd.com/baklipi/update.json")
    with pytest.raises(ValueError):
        updates.fetch("https://evil.example.com/update.json")


def test_the_example_file_for_the_website_is_valid():
    # The owner uploads docs/website/baklipi/update.json; it must parse and name this version.
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "docs" / "website" / "baklipi" / "update.json"
    update = updates.parse(path.read_text(encoding="utf-8"))
    assert update is not None and update.version == __version__
