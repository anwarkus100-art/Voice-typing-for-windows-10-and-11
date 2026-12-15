"""The "সম্পর্কে (About)" part of the settings window (owner, T1.15/T1.16).

Pure (no Tk or Windows imports). The window itself is in ``settings_window.py``.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from . import APP_NAME, APP_NAME_EN, APP_TAGLINE, __version__

# Owner: "এ এন্ড আর সলিউশন বিডি … বিডির পাশে একটা ডট চিহ্ন থাকবে".
COMPANY = "A&R Solution BD."

# The owner's website (owner, 2026-12-13, ADR-015). An empty value hides the link line.
# Only https:// addresses are ever shown or opened.
WEBSITE_URL = "https://arsolutionbd.com"

TITLE = f"{APP_NAME} ({APP_NAME_EN}) — {APP_TAGLINE}"
VERSION_LINE = f"ভার্সন {__version__}"
TAGLINE = "Windows 10 আর 11 এর জন্য বাংলা ভয়েস টাইপিং। পুরো ফ্রি।"
MADE_BY_PREFIX = "তৈরি করেছে:"
MADE_BY = f"{MADE_BY_PREFIX} {COMPANY}"
PRIVACY = (
    "প্রাইভেসি: আপনার কণ্ঠ শুধু লেখায় রূপান্তরের জন্য এনক্রিপ্ট করে (HTTPS) Google এ যায়। "
    "অনুবাদ চালু থাকলে লেখাটাও Google Translate এ যায়। বাক্‌লিপি আপনার কথা বা লেখা কোথাও জমা রাখে না। "
    "৭ দিনে একবার arsolutionbd.com থেকে নতুন ভার্সনের খবর দেখে; এতে আপনার কোনো তথ্য যায় না (উপরে বন্ধ করা যায়)।"
)

# The shortcut, taught at once (owner, T1.24, ADR-016): the first-launch welcome window and the
# top of the Settings window show these keys in bold, in the mic's orange.
SHORTCUT_KEYS = ("Ctrl", "Alt")
SHORTCUT_LABEL = "শর্টকাট:"
SHORTCUT_HINT = "যেকোনো জায়গায় চাপুন, তারপর বাংলায় বলুন।"
WELCOME_HEADING = f"{APP_NAME} চালু হয়েছে"
WELCOME_LINES = (
    "লেখার জায়গায় ক্লিক করুন (Word, ব্রাউজার, Facebook…),",
    'তারপর Ctrl + Alt একসাথে চাপুন। প্যানেলে "শুনছি…" এলে বাংলায় বলুন।',
    "থামাতে চুপ থাকুন বা Enter; বাতিল করতে Esc।",
    "অ্যাপটা টাস্কবারের ডান কোণে (মাইক আইকন) চুপচাপ চলে। না দেখলে সেখানে ^ চিহ্নে ক্লিক করুন।",
)
WELCOME_OK = "বুঝেছি"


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
