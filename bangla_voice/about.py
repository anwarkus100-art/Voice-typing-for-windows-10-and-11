"""The "সম্পর্কে (About)" part of the settings window (owner, T1.15/T1.16).

Pure (no Tk or Windows imports). The window itself is in ``settings_window.py``.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from . import APP_NAME, APP_NAME_EN, __version__

# Owner: "এ এন্ড আর সলিউশন বিডি … বিডির পাশে একটা ডট চিহ্ন থাকবে".
COMPANY = "A&R Solution BD."

# The owner's website, e.g. "https://example.com". While it is empty the link line is hidden.
# To show it, change only this line. Only https:// addresses are ever shown or opened.
WEBSITE_URL = ""

TITLE = f"{APP_NAME} ({APP_NAME_EN})"
VERSION_LINE = f"ভার্সন {__version__}"
TAGLINE = "Windows 10 আর 11 এর জন্য বাংলা ভয়েস টাইপিং। পুরো ফ্রি।"
MADE_BY = f"তৈরি করেছে: {COMPANY}"
PRIVACY = (
    "প্রাইভেসি: আপনার কণ্ঠ শুধু লেখায় রূপান্তরের জন্য এনক্রিপ্ট করে (HTTPS) Google এ যায়। "
    "অনুবাদ চালু থাকলে লেখাটাও Google Translate এ যায়। বাক্‌লিপি আপনার কথা বা লেখা কোথাও জমা রাখে না।"
)


def is_valid_website(url: str) -> bool:
    """An https address with a host name; anything else (http, javascript:, a file path…) is refused."""
    url = url.strip()
    if not url or any(ch.isspace() for ch in url):
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme == "https" and bool(parts.hostname) and "." in parts.hostname


def website_enabled(url: str | None = None) -> bool:
    """Show the link only when the owner has set a valid address."""
    return is_valid_website(WEBSITE_URL if url is None else url)


def website_label(url: str) -> str:
    """What the user reads: "example.com" for "https://example.com/"."""
    label = url.strip().removeprefix("https://")
    return label.removesuffix("/")
