"""Tell users about a new version or Pro, once (owner, T1.22).

Every 7 days (owner: "এত তাড়াহুড়া নাই") the app reads one small file, ``update.json``, from
the owner's website. If it names a newer version, the user gets one tray notification and a
line in Settings with a download link that opens in the browser. The app never downloads
or runs anything by itself, and sends nothing about the user (no name, id or settings):
it is a plain request for a public file, like opening a web page.

The file (the owner uploads it; an example is in ``docs/website/baklipi/update.json``)::

    {"version": "1.5.0",
     "url": "https://github.com/anwarkus100-art/voice-typing-for-windows-10-and-11/releases/latest",
     "message": "বাক্‌লিপি 1.5.0 এসেছে: …",
     "check_url": "https://arsolutionbd.com/baklipi/update.json"}

``message`` and ``check_url`` are optional. ``check_url`` moves later checks to a new address,
so an old app keeps finding the file if it ever moves (risk R27).

Everything here except ``fetch`` is pure and unit-tested; ``fetch`` uses only the standard library.
"""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlsplit

from . import APP_NAME, APP_NAME_EN, __version__

UPDATE_URL = "https://arsolutionbd.com/baklipi/update.json"
CHECK_EVERY = 7 * 24 * 3600  # seconds between checks (owner)
FIRST_CHECK_MS = 60_000  # a minute after start-up, never during it
RETRY_MS = 6 * 3600 * 1000  # the app runs for days: look again every 6 hours whether a check is due
TIMEOUT = 10  # seconds
MAX_BYTES = 16_000  # the real file is ~300 bytes; anything bigger is not ours
MAX_MESSAGE = 200  # characters of the notification text
# Only these sites are ever read or opened (the owner's website, GitHub, the Microsoft Store).
ALLOWED_HOSTS = frozenset(
    {
        "arsolutionbd.com",
        "www.arsolutionbd.com",
        "github.com",
        "raw.githubusercontent.com",
        "apps.microsoft.com",
    }
)
_VERSION = re.compile(r"\d{1,4}\.\d{1,4}\.\d{1,4}")

SETTINGS_LINE = "নতুন ভার্সন আছে: {version}"
DOWNLOAD_WORD = "ডাউনলোড"
DEFAULT_MESSAGE = f"{APP_NAME} এর নতুন ভার্সন {{version}} এসেছে। সেটিংস → সম্পর্কে থেকে ডাউনলোড করুন।"
CHECK_TITLE, CHECK_HOW_OFTEN = "নতুন ভার্সনের খবর নিন", "৭ দিনে একবার"


@dataclass(frozen=True)
class Update:
    version: str
    url: str
    message: str
    check_url: str | None


def is_allowed_url(url: object) -> bool:
    """An https address on one of ``ALLOWED_HOSTS``; anything else is never read or opened."""
    if not isinstance(url, str) or not url or any(ch.isspace() for ch in url):
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme == "https" and parts.hostname in ALLOWED_HOSTS and parts.port is None


def version_tuple(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def is_newer(remote: str, local: str = __version__) -> bool:
    if not (_VERSION.fullmatch(remote) and _VERSION.fullmatch(local)):
        return False
    return version_tuple(remote) > version_tuple(local)


def is_due(last_check: int, now: float) -> bool:
    """Seven days since the last successful check (or never, or the clock was set back)."""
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
    return Update(version, url, message, check_url if is_allowed_url(check_url) else None)


def notification(update: Update) -> str:
    return update.message or DEFAULT_MESSAGE.format(version=update.version)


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
