"""T1.22, T1.40: once a day the app looks on the owner's website for a new version.

Installing it is in ``test_self_update.py``.
"""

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


def test_checked_once_a_day():
    # Owner (T1.40): "প্রতিদিন একবার করে"; it was every 7 days until 1.6.0.
    assert updates.CHECK_EVERY == DAY
    assert updates.RETRY_MS <= 3600 * 1000  # looks at the clock often enough for "once a day" to be true
    now = 1_800_000_000
    assert updates.is_due(0, now)  # never checked
    assert not updates.is_due(now - DAY + 60, now)
    assert updates.is_due(now - DAY, now)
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
        _file(version="৯.০.০"),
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


# ---------- T1.40: what the file must hold before the app installs anything ----------
SHA = "0123456789abcdef" * 4


def test_the_fingerprint_of_the_exe_is_read():
    assert updates.parse(_file(sha256=SHA.upper())).sha256 == SHA
    assert updates.parse(_file()).sha256 is None  # only news, nothing to install


@pytest.mark.parametrize("bad", ["", SHA[:-1], SHA + "0", "g" * 64, 5, None, [SHA], SHA + "\n"])
def test_a_strange_fingerprint_means_news_only(bad):
    update = updates.parse(_file(sha256=bad))
    assert update is not None and update.sha256 is None


def test_the_exe_comes_only_from_our_own_releases():
    # The address is built inside the app: whoever controls the website cannot send another program.
    assert updates.download_url("1.8.0") == (
        "https://github.com/anwarkus100-art/voice-typing-for-windows-10-and-11/releases/download/v1.8.0/Baklipi.exe"
    )
    with pytest.raises(ValueError):
        updates.download_url("1.8.0/../../../evil/x")


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/somebody-else/tool/releases/latest",
        "https://raw.githubusercontent.com/somebody-else/tool/main/update.json",
        "https://github.com/anwarkus100-art/voice-typing-for-windows-10-and-11/../../somebody-else/tool",
        "https://github.com/anwarkus100-art/voice-typing-for-windows-10-and-11/%2e%2e/%2e%2e/somebody-else/tool",
        "https://github.com/",
    ],
)
def test_only_our_own_part_of_github_is_allowed(url):
    assert not updates.is_allowed_url(url)


def test_our_own_part_of_github_is_allowed():
    assert updates.is_allowed_url(PAGE)
    assert updates.is_allowed_url("https://github.com/anwarkus100-art/Voice-typing-for-windows-10-and-11/releases")


def test_settings_say_what_happens():
    assert "দিনে একবার" in updates.CHECK_HOW_OFTEN
    assert updates.state_text("newest") == "এটাই সবচেয়ে নতুন ভার্সন"
    assert updates.state_text("getting", "1.8.0", 40) == "নতুন ভার্সন 1.8.0 নামছে… ৪০%"
    assert __version__ in updates.state_text("")
    for state in updates.STATES:
        text = updates.state_text(state, "1.8.0", 5)
        assert text and "{" not in text
