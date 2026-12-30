"""The app updates itself (owner, T1.40, ADR-027).

Once a day ``updates.py`` reads ``update.json`` on the owner's website. If it names a newer version and the
SHA-256 (the "fingerprint") of its exe, the app

1. downloads the exe, only from our own GitHub Releases: the address is built inside the app (``download``);
2. throws it away unless it is exactly the file with that fingerprint;
3. starts it once with ``--start-check`` to see that it works on this computer (``try_out``);
4. waits until the user neither speaks nor has one of our windows open (``may_install``);
5. ends, puts the new exe in the place of the old one, starts it and waits until it says that it runs
   (``hand_over``). If it does not, the old exe comes back and the user only gets the news with a link.

So a stranger needs both the website *and* the GitHub account to send users another program.

A running exe cannot be overwritten on Windows, but it can be renamed. After that the old program cannot
load any more modules (PyInstaller reads them from the exe), so everything ``hand_over`` needs is imported here,
at the top. The words between two versions (``--start-check``, ``--updated`` …) must never change: an installed
app uses them to talk to a version that does not exist yet.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from . import APP_NAME_EN, __version__, updates
from . import settings as settings_mod

log = logging.getLogger(__name__)

MAX_BYTES = 150_000_000  # the exe is ~28 MB
MAX_SECONDS = 3600  # a download that takes longer is given up and tried again the next day
CHUNK = 1 << 16
READ_TIMEOUT = 30  # seconds without a single byte
TRY_SECONDS = 120  # an old laptop with an antivirus needs a while for the first start
START_SECONDS = 120
QUIET_SECONDS = 60  # since the user last spoke
RENAME_TRIES, RENAME_PAUSE = 20, 0.5  # an antivirus may hold a new file for some seconds

# Between two versions. Never change these.
START_CHECK, UPDATED, UPDATE_FAILED, SHOW_PANEL = "--start-check", "--updated", "--update-failed", "--show-panel"
STARTED_FILE = "started.txt"
_VERSION = re.compile(r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}")


class UpdateError(Exception):
    """The new version is not installed; the text is for the log."""


class DoesNotWorkHere(UpdateError):
    """The right file, but it does not run on this computer: trying again every day would only cost data."""


@dataclass(frozen=True)
class Ready:
    """A downloaded, verified and tried version, waiting for a quiet moment."""

    version: str
    path: Path
    sha256: str


@dataclass(frozen=True)
class Start:
    """What the version before this one said when it started us."""

    updated: str = ""  # this version was just installed
    failed: str = ""  # that version did not start, so we are back
    show_panel: bool = False  # the panel was on screen


def read_start(args: list[str]) -> Start:
    if len(args) < 2 or not _VERSION.fullmatch(args[1]):
        return Start()
    if args[0] == UPDATED:
        return Start(updated=args[1], show_panel=SHOW_PANEL in args[2:])
    if args[0] == UPDATE_FAILED:
        return Start(failed=args[1], show_panel=SHOW_PANEL in args[2:])
    return Start()


# ---------------------------------------------------------------- rules
def folder() -> Path:
    return settings_mod.app_dir() / "update"


def can_install(exe: Path | None = None, frozen: bool | None = None) -> bool:
    """Only the exe itself, in a folder where the user may write (so never a Microsoft Store copy)."""
    exe = Path(sys.executable) if exe is None else exe
    if not (getattr(sys, "frozen", False) if frozen is None else frozen):
        return False
    try:
        with tempfile.TemporaryFile(dir=exe.parent):
            return True
    except OSError:
        return False


def wanted(update: updates.Update, settings: dict, asked: bool) -> bool:
    """Install this one? ``asked``: the user clicked "এখনই দেখুন"; an earlier failure doesn't count then.

    There is no way to switch updates off (owner, T1.45, ADR-030)."""
    if not update.sha256 or not updates.is_newer(update.version):
        return False
    return asked or settings["update_failed"] != update.version


def may_install(speaking: bool, window_open: bool, since_speech: float) -> bool:
    """The app is away for a few seconds, so never in the user's way."""
    return not speaking and not window_open and since_speech >= QUIET_SECONDS


# ---------------------------------------------------------------- download
def _is_source(url: str) -> bool:
    """GitHub, or the store where GitHub keeps the files of a release."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    return parts.scheme == "https" and (host == "github.com" or host.endswith(".githubusercontent.com"))


class OurRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _is_source(newurl):
            raise urllib.error.HTTPError(req.full_url, code, "redirected to a different site", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(request: urllib.request.Request, timeout: float):
    return urllib.request.build_opener(OurRedirects).open(request, timeout=timeout)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def download(
    version: str,
    sha256: str,
    where: Path,
    progress: Callable[[int], None] = lambda percent: None,
    open_url: Callable = _open,
    clock: Callable[[], float] = time.monotonic,
) -> Path:
    """The exe of ``version`` in ``where``: exactly the file with that fingerprint, or an error and no file."""
    where.mkdir(parents=True, exist_ok=True)
    target = where / f"{APP_NAME_EN}-{version}.exe"
    if target.is_file() and sha256_of(target) == sha256:
        return target
    part = target.with_suffix(".part")
    request = urllib.request.Request(  # noqa: S310 (https and our own releases only, see updates.download_url)
        updates.download_url(version), headers={"User-Agent": f"{APP_NAME_EN}/{__version__}"}
    )
    try:
        with open_url(request, timeout=READ_TIMEOUT) as response, part.open("wb") as file:
            _copy(response, file, sha256, progress, clock)
        os.replace(part, target)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    return target


def _copy(response, file, sha256: str, progress: Callable[[int], None], clock: Callable[[], float]) -> None:
    if not _is_source(response.geturl()):
        raise UpdateError("the download came from a different site")
    total = int(response.headers.get("Content-Length") or 0)
    if total > MAX_BYTES:
        raise UpdateError("the download is too big")
    digest, size, told, began = hashlib.sha256(), 0, 0, clock()
    while chunk := response.read(CHUNK):
        size += len(chunk)
        if size > MAX_BYTES:
            raise UpdateError("the download is too big")
        if clock() - began > MAX_SECONDS:
            raise UpdateError("the download took too long")
        digest.update(chunk)
        file.write(chunk)
        percent = min(100, size * 100 // total) if total else 0
        if percent > told:
            told = percent
            progress(percent)
    if digest.hexdigest() != sha256:
        raise UpdateError("the download is not the file that the website named")


# ---------------------------------------------------------------- programs
def start(exe: Path, *args: str) -> subprocess.Popen:
    """Start an exe of ours as its own program (it may have the same name as the one that runs now)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("_PYI_") and k not in ("TCL_LIBRARY", "TK_LIBRARY")}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return subprocess.Popen([str(exe), *args], cwd=exe.parent, env=env)  # noqa: S603 (our own verified exe, no shell)


def stop_tree(process: subprocess.Popen) -> None:
    """End a program that we started, with the second process of a one-file exe."""
    if process.poll() is not None:
        return
    if sys.platform == "win32":
        taskkill = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "taskkill.exe"
        subprocess.run(  # noqa: S603 (Windows' own tool, our own process number)
            [str(taskkill), "/PID", str(process.pid), "/T", "/F"],
            creationflags=subprocess.CREATE_NO_WINDOW,
            capture_output=True,
            timeout=30,
        )
    else:
        process.kill()


def try_out(exe: Path, version: str) -> None:
    """Start the new exe once, without its panel or shortcut: does it work here, and is it the version we want?"""
    answer = exe.with_suffix(".json")
    answer.unlink(missing_ok=True)
    try:
        process = start(exe, START_CHECK, str(answer))
        try:
            code = process.wait(TRY_SECONDS)
        except subprocess.TimeoutExpired:
            stop_tree(process)
            raise DoesNotWorkHere("the new version did not answer") from None
        said = json.loads(answer.read_text(encoding="utf-8"))
        if code != 0 or not isinstance(said, dict) or said.get("ok") is not True or said.get("version") != version:
            raise DoesNotWorkHere(f"code {code}: {str(said)[:2000]}")
    except (OSError, ValueError) as exc:  # broken, blocked by the antivirus, or no answer
        raise DoesNotWorkHere(f"it could not be tried: {type(exc).__name__}: {exc}") from exc
    finally:
        answer.unlink(missing_ok=True)


def start_check(out: str) -> int:
    """``--start-check out.json``: build the whole app once, unseen; no shortcut, tray icon or microphone."""
    result: dict = {"ok": False, "version": __version__}
    try:
        import pyaudio  # noqa: F401 (the microphone library must load)

        from .app import App

        app = App()
        app.root.update()
        app.root.destroy()
        result["ok"] = True
    except Exception:
        result["error"] = traceback.format_exc()
    Path(out).write_text(json.dumps(result), encoding="utf-8")
    return 0 if result["ok"] else 1


def prepare(update: updates.Update, progress: Callable[[int], None]) -> Ready:
    """Download, verify and try (in a background thread). Raises when anything is not right."""
    path = download(update.version, update.sha256, folder(), progress)
    try:
        try_out(path, update.version)
    except UpdateError:
        path.unlink(missing_ok=True)
        raise
    return Ready(update.version, path, update.sha256)


# ---------------------------------------------------------------- the hand-over
def _beside(exe: Path) -> tuple[Path, Path]:
    """Our own names for the new and the old exe in the exe's folder; nobody else uses them."""
    return exe.with_name(f"{exe.stem}.update-new.exe"), exe.with_name(f"{exe.stem}.update-old.exe")


def _rename(source: Path, target: Path) -> None:
    for left in range(RENAME_TRIES - 1, -1, -1):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if not left:
                raise
            time.sleep(RENAME_PAUSE)


def _place(ready: Ready, exe: Path) -> None:
    """The new exe in the place of the running one, or an error and everything as before."""
    new, old = _beside(exe)
    try:
        shutil.copyfile(ready.path, new)
        if sha256_of(new) != ready.sha256:
            raise UpdateError("the downloaded file was changed")
        _rename(exe, old)
        try:
            _rename(new, exe)
        except OSError:
            _rename(old, exe)
            raise
    except (OSError, UpdateError):
        new.unlink(missing_ok=True)
        raise


def _put_back(exe: Path) -> None:
    new, old = _beside(exe)
    if exe.exists():
        _rename(exe, new)
    _rename(old, exe)


def _says_started(process: subprocess.Popen, version: str) -> bool:
    ends = time.monotonic() + START_SECONDS
    while time.monotonic() < ends:
        try:
            if (folder() / STARTED_FILE).read_text(encoding="utf-8") == version:
                return True
        except OSError:
            pass
        if process.poll() is not None:
            return False
        time.sleep(0.1)
    return False


def hand_over(ready: Ready, exe: Path, show_panel: bool) -> bool:
    """Our window, shortcut and tray icon are gone: put the new version in place and start it. True if it runs."""
    more = (SHOW_PANEL,) if show_panel else ()
    log.info("installing version %s", ready.version)
    try:
        _place(ready, exe)
    except (OSError, UpdateError) as exc:
        log.error("version %s could not be put in place: %s: %s", ready.version, type(exc).__name__, exc)
        start(exe, UPDATE_FAILED, ready.version, *more)
        return False
    try:
        (folder() / STARTED_FILE).unlink(missing_ok=True)
        process = start(exe, UPDATED, ready.version, *more)
        if _says_started(process, ready.version):
            log.info("version %s runs", ready.version)
            return True
        stop_tree(process)
    except (OSError, subprocess.SubprocessError):
        log.exception("version %s could not be started", ready.version)
    log.error("version %s did not start; going back to %s", ready.version, __version__)
    _put_back(exe)
    start(exe, UPDATE_FAILED, ready.version, *more)
    return False


def confirm_start(version: str = __version__) -> None:
    """The app runs: tell the version that installed us, if any (it waits for this)."""
    if folder().is_dir():
        try:
            (folder() / STARTED_FILE).write_text(version, encoding="utf-8")
        except OSError:
            log.exception("could not confirm the start")


def clean_up(exe: Path, version: str = __version__, failed: str = "") -> None:
    """A minute after the start: remove what an update left behind. Only files with our own names."""
    leftovers = list(_beside(exe)) if exe.suffix.lower() == ".exe" else []
    if folder().is_dir():
        for path in folder().glob(f"{APP_NAME_EN}-*"):
            waiting = path.name.removeprefix(f"{APP_NAME_EN}-").removesuffix(".exe")
            if not (updates.is_newer(waiting, version) and waiting != failed):
                leftovers.append(path)
        leftovers.append(folder() / STARTED_FILE)
    for path in leftovers:
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:  # still in use: next time
            log.info("could not remove %s: %s", path.name, type(exc).__name__)
