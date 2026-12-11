"""T1.15/T1.16: the About section shows the owner's company and a safe website link."""

import pytest

from bangla_voice import __version__, about


def test_company_name_is_exactly_what_the_owner_asked_for():
    # Owner: "এ এন্ড আর সলিউশন বিডি … বিডির পাশে একটা ডট চিহ্ন থাকবে"
    assert about.COMPANY == "A&R Solution BD."
    assert about.COMPANY in about.MADE_BY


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


def test_link_text_is_short():
    assert about.website_label("https://example.com/") == "example.com"
    assert about.website_label("https://example.com/about") == "example.com/about"


def test_privacy_line_names_both_google_services():
    assert "HTTPS" in about.PRIVACY and "Google Translate" in about.PRIVACY
