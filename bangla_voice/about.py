"""The "সম্পর্কে (About)" part of the settings window (owner, T1.15/T1.16).

Pure (no Tk or Windows imports). The window itself is in ``settings_window.py``.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from . import APP_NAME, APP_NAME_EN, APP_TAGLINE, __version__

# No dot at the end (owner, 2026-12-22, T1.33, ADR-023).
COMPANY = "A&R Solution BD"

# The owner's website (owner, 2026-12-13, ADR-015). An empty value hides the link line.
# Only https:// addresses are ever shown or opened.
WEBSITE_URL = "https://arsolutionbd.com"

TITLE = f"{APP_NAME} ({APP_NAME_EN}) — {APP_TAGLINE}"
VERSION_LINE = f"ভার্সন {__version__}"
TAGLINE = "Windows 10 আর 11 এর জন্য বাংলা ভয়েস টাইপিং। পুরো ফ্রি।"
# At the very bottom of the Settings window; the company's name itself is the link (owner, T1.26, ADR-019).
DEVELOPED_BY = "Developed by"
PRIVACY = (
    "প্রাইভেসি: আপনার কণ্ঠ শুধু লেখায় রূপান্তরের জন্য এনক্রিপ্ট করে (HTTPS) Google এ যায়। "
    "অনুবাদ চালু থাকলে লেখাটাও Google Translate এ যায়। বাক্‌লিপি আপনার কথা বা লেখা কোথাও জমা রাখে না। "
    "দিনে একবার আমাদের ওয়েবসাইটে দেখে নতুন ভার্সন এসেছে কিনা, এলে GitHub থেকে নামিয়ে বসায়; "
    "এতে আপনার কোনো তথ্য যায় না (উপরে বন্ধ করা যায়)।"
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

# The "?" window (owner, T1.35): option 1 of docs/mockups/T1.35-help.png, as few words as possible.
CLOSE_WORD = "বন্ধ করুন"
HELP_TITLE = f"{APP_NAME} — সাহায্য"
HELP_HEADING = "কিভাবে ব্যবহার করবেন"
HELP_STEPS = ("লেখার জায়গায়\nক্লিক করুন", "একসাথে\nচাপুন", "“শুনছি…” এলে\nবাংলায় বলুন")
HELP_SIGNS_LABEL = "মুখে বলুন, চিহ্ন বসবে"
HELP_SIGNS = (
    ("দাঁড়ি", "।"),
    ("কমা", ","),
    ("প্রশ্নবোধক", "?"),
    ("বিস্ময়সূচক", "!"),
    ("নতুন লাইন", "↵"),
    ("নতুন প্যারা", "¶"),
)
HELP_END_LABEL = "শেষ করা"
HELP_END = (("চুপ থাকলে নিজেই থামে", "৪ সেকেন্ড"), ("এখনই শেষ", "Enter"), ("বাতিল", "Esc"))
HELP_TIP = "শব্দ বেশি হলে মাইকের কাছে বলুন, বা ⚙ → মাইক পরীক্ষা"
HELP_NET = "ইন্টারনেট লাগবে"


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
