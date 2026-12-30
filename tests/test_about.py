"""T1.15/T1.16: the About section shows the owner's company and a safe website link."""

import ast
import pathlib
import re

import pytest

from bangla_voice import APP_NAME, __version__, about, updates
from bangla_voice.segmenter import Timing
from bangla_voice.text_processing import process_transcript, to_bangla_digits

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_company_name_is_exactly_what_the_owner_asked_for():
    # Owner: "এ এন্ড আর সলিউশন বিডি … বিডির পাশে একটা ডট চিহ্ন থাকবে"
    assert about.COMPANY == "A&R Solution BD"
    # Owner (T1.26, ADR-019): the last line of Settings; the name itself is the link, no address written out.
    assert about.DEVELOPED_BY == "Developed by"


def test_version_is_shown():
    assert __version__ in about.VERSION_LINE


@pytest.mark.parametrize("url", ["https://example.com", "https://www.example.com.bd/", "https://example.com/about"])
def test_https_websites_are_accepted(url):
    assert about.is_valid_website(url)
    assert about.website_enabled(url)


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "http://example.com",  # never send users to an unencrypted page
        "javascript:alert(1)",
        "file:///C:/Windows/System32/cmd.exe",
        "https://",
        "https://localhost",
        "example.com",
        "https://exa mple.com",
        "ftp://example.com",
    ],
)
def test_anything_but_a_real_https_website_is_refused(url):
    assert not about.is_valid_website(url)
    assert not about.website_enabled(url)


def test_configured_website_is_valid_or_empty():
    # A typo in WEBSITE_URL must not ship: either still empty (hidden) or a real https address.
    assert about.WEBSITE_URL == "" or about.is_valid_website(about.WEBSITE_URL)


def test_privacy_line_says_that_speech_and_translated_text_leave_the_computer():
    # Owner (T1.41, ADR-028): "server" instead of the company's name. That they leave must stay said.
    assert "আপনার কণ্ঠ" in about.PRIVACY and "এনক্রিপ্টেড হয়ে সার্ভারে যায়" in about.PRIVACY
    assert "অনুবাদ চালু থাকলে লেখাটাও সার্ভারে যায়" in about.PRIVACY


def test_the_words_people_search_for_stand_next_to_the_name():
    # T1.20 (owner, ADR-015): the name stays বাক্‌লিপি; "বাংলা ভয়েস টাইপিং" is added where it is seen.
    from bangla_voice import APP_NAME, APP_TAGLINE, APP_TITLE

    assert APP_NAME == "বাক্‌লিপি"
    assert APP_TAGLINE == "বাংলা ভয়েস টাইপিং"
    assert APP_TITLE.startswith(APP_NAME) and APP_TAGLINE in APP_TITLE
    assert APP_TAGLINE in about.TITLE


def test_the_about_link_is_the_owners_website():
    # Owner (2026-12-13): "https://arsolutionbd.com/ … এটা ডোমেইন আমার কেনা আছে"
    assert about.WEBSITE_URL == "https://arsolutionbd.com"
    assert about.website_enabled()


def test_the_shortcut_is_taught_with_the_real_keys():
    # T1.24 (owner): users must learn at once that Ctrl + Alt starts listening.
    assert about.SHORTCUT_KEYS == ("Ctrl", "Alt")
    assert about.SHORTCUT_LABEL == "শর্টকাট:"
    welcome = " ".join(about.WELCOME_LINES)
    assert "Ctrl + Alt" in welcome
    assert "শুনছি…" in welcome  # speak when the panel says it hears (T1.25)
    assert "Esc" in welcome and "Enter" in welcome


def _shown_texts():
    """Every Bangla text in the app's code, without the docstrings."""
    for path in sorted((ROOT / "bangla_voice").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        owners = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        docs = {ast.get_docstring(node, clean=False) for node in ast.walk(tree) if isinstance(node, owners)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value not in docs:
                if re.search("[\u0980-\u09ff]", node.value):
                    yield path.name, node.value


def test_the_app_says_server_and_the_public_readme_says_whose():
    # Owner (T1.41): no "Google" in the app's own words. The README keeps telling where the voice goes.
    texts = list(_shown_texts())
    assert len(texts) > 50  # the search itself works
    assert [(name, text) for name, text in texts if re.search("google|গুগল", text, re.IGNORECASE)] == []
    privacy = (ROOT / "README.md").read_text(encoding="utf-8").split("**প্রাইভেসি:**")[1][:900]
    assert "Google এ যায়" in privacy and "Google Translate এ যায়" in privacy


def test_no_spelling_or_politeness_slips_in_what_people_read():
    # Owner (T1.43): check the spelling before the website. "ফেরাও" is the familiar form; the app says "আপনি" everywhere.
    pages = [
        (name, (ROOT / name).read_text(encoding="utf-8"))
        for name in ("README.md", "docs/INSTALL.md", "docs/website/README.md")
    ]
    for name, text in [*_shown_texts(), *pages]:
        for slip in ("কিভাবে", "ফেরাও", "ইন্সটল", "যাই।"):
            assert slip not in text, (name, slip)
    assert updates.DEFAULT_MESSAGE.startswith(f"{APP_NAME}র নতুন ভার্সন")  # not "বাক্‌লিপি এর"


def test_the_update_check_is_described_in_the_privacy_policy_and_not_in_the_app():
    # Owner (T1.45, ADR-030): "দিনে একবার চেক করে এই লেখাটা রাখার দরকার নাই, প্রয়োজন হলে এটা প্রাইভেসি পলিসি".
    for name, text in _shown_texts():
        for words in ("দিনে একবার", "GitHub থেকে", "বন্ধ করা যায়"):
            assert words not in text, (name, text)
    privacy = (ROOT / "README.md").read_text(encoding="utf-8").split("**প্রাইভেসি:**")[1].split("## ")[0]
    assert "দিনে একবার `arsolutionbd.com`" in privacy and "নিজে বসায়" in privacy
    assert "আপনার কোনো তথ্য যায় না" in privacy
    for page in ("README.md", "docs/INSTALL.md"):  # nobody looks for a switch that is gone
        text = (ROOT / page).read_text(encoding="utf-8")
        assert "সেটিংসে বন্ধ করা যায়" not in text and "একই জায়গায় বন্ধও করা যায়" not in text, page


# ---------- T1.35: the "?" window ----------
def test_every_sign_in_the_help_really_works_when_spoken():
    for spoken, shown in about.HELP_SIGNS:
        typed = {"↵": "\n", "¶": "\n\n"}.get(shown, shown)
        text = process_transcript(f"আমি {spoken}", "bn-BD")
        assert text.strip(" ").endswith(typed), (spoken, text)


def test_the_help_says_how_long_the_app_really_waits():
    words, how = about.HELP_END[0]
    assert how == f"{to_bangla_digits(str(round(Timing().silence_timeout)))} সেকেন্ড"
    assert [how for _words, how in about.HELP_END[1:]] == ["Enter", "Esc"]


def test_the_help_has_few_words():
    # Owner: "অল্প লেখা দাও … এত লেখাপড়ার সময় করে মানুষের"
    parts = [about.HELP_HEADING, *about.HELP_STEPS, about.HELP_SIGNS_LABEL, about.HELP_END_LABEL, about.HELP_TIP]
    parts += (
        [spoken for spoken, _sign in about.HELP_SIGNS] + [words for words, _how in about.HELP_END] + [about.HELP_NET]
    )
    assert sum(len(part.split()) for part in parts) <= 50
    assert max(len(line) for step in about.HELP_STEPS for line in step.split("\n")) <= 15  # fits its card
