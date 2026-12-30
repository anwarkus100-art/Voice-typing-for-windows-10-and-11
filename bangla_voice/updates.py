"""Look for a new version once a day (owner, T1.22; every day and with installing since T1.40).

The app reads one small file, ``update.json``, from the owner's website: a plain request for a public file, like
opening a web page, with nothing about the user (no name, id or settings). If it names a newer version,
``self_update.py`` installs it. If that is not possible, the user gets one tray notification and a line in
Settings with a download link that opens in the browser.

The file (the owner uploads it; CI makes it together with the exe, ``tools/make_update_json.py``)::

    {"version": "1.8.0",
     "sha256": "…",
     "url": "https://github.com/anwarkus100-art/voice-typing-for-windows-10-and-11/releases/latest",
     "message": "বাক্‌লিপি 1.8.0 এসেছে: …",
     "check_url": "https://arsolutionbd.com/baklipi/update.json"}

``sha256`` is the fingerprint of that version's exe; without it the app only tells the news. ``message`` and
``check_url`` are optional. ``check_url`` moves later checks to a new address, so an old app keeps finding the file
if it ever moves (risk R27).

Everything here except ``fetch`` is pure and unit-tested; ``fetch`` uses only the standard library.
"""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit

from . import APP_NAME, APP_NAME_EN, __version__
from .text_processing import to_bangla_digits

UPDATE_URL = "https://arsolutionbd.com/baklipi/update.json"
CHECK_EVERY = 24 * 3600  # seconds between checks (owner, T1.40: once a day)
FIRST_CHECK_MS = 60_000  # a minute after start-up, never during it
RETRY_MS = 3600 * 1000  # the app runs for days: look every hour whether a check is due
TIMEOUT = 10  # seconds
MAX_BYTES = 16_000  # the real file is ~300 bytes; anything bigger is not ours
MAX_MESSAGE = 200  # characters of the notification text
REPOSITORY = "anwarkus100-art/voice-typing-for-windows-10-and-11"
# Only these sites are ever read or opened (the owner's website, our part of GitHub, the Microsoft Store).
ALLOWED_HOSTS = frozenset(
    {
        "arsolutionbd.com",
        "www.arsolutionbd.com",
        "github.com",
        "raw.githubusercontent.com",
        "apps.microsoft.com",
    }
)
_VERSION = re.compile(r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}")
_SHA256 = re.compile(r"[0-9a-f]{64}")

DOWNLOAD_WORD = "ডাউনলোড"
DEFAULT_MESSAGE = f"{APP_NAME}র নতুন ভার্সন {{version}} এসেছে। সেটিংস থেকে ডাউনলোড করুন।"
# Settings: "এখনই দেখুন" with what is happening right now. That the app updates itself is told in the README's
# privacy part, not here, and it cannot be switched off (owner, T1.45, ADR-030).
NOW_TITLE, NOW_WORD = "নতুন ভার্সন এসেছে কিনা", "এখনই দেখুন"
STATES = {
    "": f"এখন চলছে ভার্সন {__version__}",
    "looking": "দেখা হচ্ছে…",
    "newest": "এটাই সবচেয়ে নতুন ভার্সন",
    "offline": "দেখা গেল না। ইন্টারনেট দেখে আবার চেষ্টা করুন।",
    "getting": "নতুন ভার্সন {version} নামছে… {percent}%",
    "ready": "নতুন ভার্সন {version} তৈরি, একটু পরে নিজে বসবে",
    "news": "নতুন ভার্সন {version} এসেছে, ডাউনলোড করে নিন",
    "failed": "নতুন ভার্সন {version} নিজে বসানো গেল না, ডাউনলোড করে নিন",
}
DONE_NOTE = f"{APP_NAME} নতুন ভার্সন {{version}} এ আপডেট হয়েছে।"


@dataclass(frozen=True)
class Update:
    version: str
    url: str
    message: str
    check_url: str | None
    sha256: str | None = None  # of the exe; None = only news, nothing to install


def is_allowed_url(url: object) -> bool:
    """An https address on one of ``ALLOWED_HOSTS``; anything else is never read or opened."""
    if not isinstance(url, str) or not url or any(ch.isspace() for ch in url):
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS or parts.port is not None:
        return False
    if parts.hostname in ("github.com", "raw.githubusercontent.com"):  # anybody can put files on GitHub
        path = unquote(parts.path).lower()
        return path.startswith(f"/{REPOSITORY}/") and ".." not in path
    return True


def download_url(version: str) -> str:
    """The exe of a version in our own GitHub Releases. Built here, never taken from the file on the website."""
    if not _VERSION.fullmatch(version):
        raise ValueError("not a version")
    return f"https://github.com/{REPOSITORY}/releases/download/v{version}/{APP_NAME_EN}.exe"


def version_tuple(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def is_newer(remote: str, local: str = __version__) -> bool:
    if not (_VERSION.fullmatch(remote) and _VERSION.fullmatch(local)):
        return False
    return version_tuple(remote) > version_tuple(local)


def is_due(last_check: int, now: float) -> bool:
    """A day since the last successful check (or never, or the clock was set back)."""
    return last_check <= 0 or now - last_check >= CHECK_EVERY or now < last_check


def parse(text: str) -> Update | None:
    """The update file, checked. Anything odd (not JSON, wrong types, a strange link) → None."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    version, url = data.get("version"), data.get("url")
    if not isinstance(version, str) or not _VERSION.fullmatch(version) or not is_allowed_url(url):
        return None
    message = data.get("message", "")
    if not isinstance(message, str):
        message = ""
    message = " ".join(message.split())[:MAX_MESSAGE]  # one line, short
    check_url = data.get("check_url")
    sha256 = data.get("sha256")
    sha256 = sha256.lower() if isinstance(sha256, str) else ""
    return Update(
        version,
        url,
        message,
        check_url if is_allowed_url(check_url) else None,
        sha256 if _SHA256.fullmatch(sha256) else None,
    )


def notification(update: Update) -> str:
    return update.message or DEFAULT_MESSAGE.format(version=update.version)


def state_text(state: str, version: str = "", percent: int = 0) -> str:
    """The small line next to "এখনই দেখুন"."""
    return STATES[state].format(version=version, percent=to_bangla_digits(str(percent)))


def should_notify(update: Update, already_told: str, local: str = __version__) -> bool:
    """A newer version the user has not been told about yet: once per version."""
    return is_newer(update.version, local) and update.version != already_told


def check_address(settings: dict) -> str:
    """Where to look: a ``check_url`` the file gave earlier, else the built-in address."""
    moved = settings.get("update_url", "")
    return moved if is_allowed_url(moved) else UPDATE_URL


def remember(settings: dict, update: Update) -> None:
    """Store what the file said (the Settings line survives a restart)."""
    settings["update_version"] = update.version
    settings["update_page"] = update.url
    if update.check_url:
        settings["update_url"] = update.check_url


def available(settings: dict, local: str = __version__) -> tuple[str, str] | None:
    """(version, page) for the Settings line, if a newer version is known; else None."""
    version, page = settings.get("update_version", ""), settings.get("update_page", "")
    if isinstance(version, str) and is_newer(version, local) and is_allowed_url(page):
        return version, page
    return None


def fetch(url: str, timeout: float = TIMEOUT) -> str:
    """Read the update file. Raises on any problem; the caller just tries again later."""
    if not is_allowed_url(url):
        raise ValueError("not an allowed address")
    headers = {"User-Agent": f"{APP_NAME_EN}/{__version__}"}
    request = urllib.request.Request(url, headers=headers)  # noqa: S310 (https and allowed hosts only, checked above)
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        if not is_allowed_url(response.geturl()):  # a redirect to somewhere else
            raise ValueError("redirected to a different site")
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("the update file is too big")
    return body.decode("utf-8")
