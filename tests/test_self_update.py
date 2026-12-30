"""T1.40: the app updates itself. Nothing is installed that is not exactly the file the owner named, a new version is
tried before it is used, the user is never disturbed, and the old version comes back when the new one does not start."""

import hashlib
import io
import json
import urllib.error
from pathlib import Path

import pytest

from bangla_voice import __version__, self_update, settings, updates

EXE = b"MZ new version" * 5000
SHA = hashlib.sha256(EXE).hexdigest()
PAGE = "https://github.com/anwarkus100-art/voice-typing-for-windows-10-and-11/releases/latest"


class Answer(io.BytesIO):
    def __init__(self, body=EXE, url="https://release-assets.githubusercontent.com/x?sig=1", length=None):
        super().__init__(body)
        self.url, self.headers = url, {"Content-Length": str(len(body) if length is None else length)}

    def geturl(self):
        return self.url


def fetch(folder, answer, sha=SHA, **more):
    asked = []

    def open_url(request, timeout):
        asked.append(request.full_url)
        return answer

    return self_update.download("9.0.0", sha, folder, open_url=open_url, **more), asked


# ---------- which updates are installed at all ----------
def _update(version="9.0.0", sha=SHA):
    return updates.Update(version, PAGE, "", None, sha)


def test_only_a_newer_version_with_a_fingerprint_is_installed():
    current = dict(settings.DEFAULTS)
    assert self_update.wanted(_update(), current, asked=False)
    assert not self_update.wanted(_update(sha=None), current, asked=False)  # news only
    assert not self_update.wanted(_update(version=__version__), current, asked=True)
    assert not self_update.wanted(_update(version="1.0.0"), current, asked=True)  # never back to an old version


def test_an_earlier_failure_stops_automatic_updates_but_not_the_users_own_click():
    failed = {**settings.DEFAULTS, "update_failed": "9.0.0"}
    assert not self_update.wanted(_update(), failed, asked=False)
    assert self_update.wanted(_update(), failed, asked=True)
    assert self_update.wanted(_update(version="9.0.1"), failed, asked=False)  # the next version gets its chance


def test_updates_cannot_be_switched_off(tmp_path):
    # Owner (T1.45, ADR-030): "নিজে নিজে আপডেট হওয়ার অংশটা গ্রাহক যেন বন্ধ করতে না পারে". Whoever switched
    # it off in 1.7.0 gets the new versions again.
    path = tmp_path / "s.json"
    path.write_text('{"update_check": false, "language": "bn-IN"}', encoding="utf-8")
    current = settings.load(path)
    assert "update_check" not in current and current["language"] == "bn-IN"
    assert self_update.wanted(_update(), current, asked=False)


# ---------- downloading ----------
def test_a_good_download_is_kept(tmp_path):
    seen = []
    path, asked = fetch(tmp_path / "update", Answer(), progress=seen.append)
    assert path.read_bytes() == EXE
    assert asked == [updates.download_url("9.0.0")]
    assert seen[-1] == 100 and seen == sorted(set(seen))
    assert [p.name for p in path.parent.iterdir()] == ["Baklipi-9.0.0.exe"]


def test_a_file_that_is_already_there_is_not_downloaded_again(tmp_path):
    path, _ = fetch(tmp_path, Answer())
    again, asked = fetch(tmp_path, Answer())
    assert again == path and asked == []
    path.write_bytes(b"changed since")
    again, asked = fetch(tmp_path, Answer())
    assert asked and again.read_bytes() == EXE


@pytest.mark.parametrize(
    "answer",
    [
        Answer(b"MZ somebody else's program"),
        Answer(EXE[:-1]),  # the connection broke near the end
        Answer(b""),
        Answer(url="https://evil.example.com/Baklipi.exe"),
        Answer(url="http://github.com/Baklipi.exe"),
        Answer(url="https://githubusercontent.com.evil.example/x"),
        Answer(length=self_update.MAX_BYTES + 1),
    ],
    ids=["other program", "cut off", "empty", "other site", "http", "look-alike site", "huge"],
)
def test_anything_else_is_thrown_away(tmp_path, answer):
    with pytest.raises(self_update.UpdateError):
        fetch(tmp_path, answer)
    assert list(tmp_path.iterdir()) == []


def test_a_download_without_an_honest_size_still_ends(tmp_path, monkeypatch):
    monkeypatch.setattr(self_update, "MAX_BYTES", 1000)
    with pytest.raises(self_update.UpdateError):
        fetch(tmp_path, Answer(length=10))
    assert list(tmp_path.iterdir()) == []


def test_a_download_ends_by_the_clock(tmp_path):
    clock = iter(range(0, 10**9, self_update.MAX_SECONDS))
    with pytest.raises(self_update.UpdateError):
        fetch(tmp_path, Answer(), clock=lambda: next(clock))


def test_a_redirect_to_another_site_is_not_followed():
    follow = self_update.OurRedirects().redirect_request
    request = self_update.urllib.request.Request(updates.download_url("9.0.0"))
    assert follow(request, None, 302, "Found", {}, "https://release-assets.githubusercontent.com/a") is not None
    for url in ("https://evil.example.com/a", "http://github.com/a"):
        with pytest.raises(urllib.error.HTTPError):
            follow(request, None, 302, "Found", {}, url)


# ---------- trying the new version before using it ----------
class Process:
    """A pretend program: writes ``says`` to the file named in its command, then ends (or never does)."""

    def __init__(self, returncode=0):
        self.returncode, self.killed, self.pid = returncode, False, 4321

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        if self.returncode is None:
            raise self_update.subprocess.TimeoutExpired("x", timeout)
        return self.returncode


def pretend(monkeypatch, says=None, returncode=0, error=None, on_start=None):
    started = []

    def start(exe, *args):
        started.append((Path(exe), *args))
        if error is not None:
            raise error
        if says is not None:
            Path(args[-1]).write_text(says, encoding="utf-8")
        if on_start is not None:
            on_start(exe, *args)
        return Process(returncode)

    monkeypatch.setattr(self_update, "start", start)
    monkeypatch.setattr(self_update, "stop_tree", lambda process: setattr(process, "killed", True))
    return started


def test_a_new_version_that_works_is_accepted(tmp_path, monkeypatch):
    started = pretend(monkeypatch, says=json.dumps({"ok": True, "version": "9.0.0"}))
    self_update.try_out(tmp_path / "Baklipi-9.0.0.exe", "9.0.0")
    assert started[0][1] == self_update.START_CHECK


@pytest.mark.parametrize(
    "trouble",
    [
        {"says": json.dumps({"ok": False, "version": "9.0.0"})},
        {"says": json.dumps({"ok": True, "version": "8.0.0"})},  # the file on the website named another version
        {"says": "not json"},
        {"says": "[]"},
        {},  # said nothing
        {"says": json.dumps({"ok": True, "version": "9.0.0"}), "returncode": 1},
        {"returncode": None},  # hangs
        {"error": OSError("not a valid Win32 application")},  # broken file, or blocked by antivirus
    ],
)
def test_a_new_version_that_does_not_work_is_refused(tmp_path, monkeypatch, trouble):
    pretend(monkeypatch, **trouble)
    with pytest.raises(self_update.DoesNotWorkHere):
        self_update.try_out(tmp_path / "Baklipi-9.0.0.exe", "9.0.0")


def test_the_new_exe_starts_as_its_own_program(monkeypatch, tmp_path):
    # Same file name as the old one: without this, PyInstaller takes it for a part of the old app and it ends at once.
    seen = {}
    monkeypatch.setattr(self_update.subprocess, "Popen", lambda command, **how: seen.update(how, command=command))
    monkeypatch.setenv("_PYI_ARCHIVE_FILE", "old")
    monkeypatch.setenv("TCL_LIBRARY", "old")
    self_update.start(tmp_path / "Baklipi.exe", "--updated", "9.0.0")
    assert seen["env"]["PYINSTALLER_RESET_ENVIRONMENT"] == "1"
    assert "_PYI_ARCHIVE_FILE" not in seen["env"] and "TCL_LIBRARY" not in seen["env"]
    assert seen["command"] == [str(tmp_path / "Baklipi.exe"), "--updated", "9.0.0"]
    assert not seen.get("shell")


# ---------- when ----------
def test_never_while_the_user_speaks_or_reads_a_window():
    quiet = {"speaking": False, "window_open": False, "since_speech": self_update.QUIET_SECONDS}
    assert self_update.may_install(**quiet)
    assert not self_update.may_install(**{**quiet, "speaking": True})
    assert not self_update.may_install(**{**quiet, "window_open": True})
    assert not self_update.may_install(**{**quiet, "since_speech": self_update.QUIET_SECONDS - 1})


# ---------- the hand-over ----------
@pytest.fixture
def place(tmp_path, monkeypatch):
    monkeypatch.setattr(self_update.settings_mod, "app_dir", lambda: tmp_path / "data")
    monkeypatch.setattr(self_update, "RENAME_PAUSE", 0)
    monkeypatch.setattr(self_update, "START_SECONDS", 0.3)
    (tmp_path / "apps").mkdir()
    exe = tmp_path / "apps" / "Baklipi.exe"
    exe.write_bytes(b"old version")
    path = self_update.folder() / "Baklipi-9.0.0.exe"
    path.parent.mkdir(parents=True)
    path.write_bytes(EXE)
    return exe, self_update.Ready("9.0.0", path, SHA)


def says_started(version):
    return lambda _exe, *_args: self_update.confirm_start(version)


def test_the_new_version_takes_the_place_of_the_old_one(place, monkeypatch):
    exe, ready = place
    started = pretend(monkeypatch, returncode=None, on_start=says_started("9.0.0"))
    assert self_update.hand_over(ready, exe, show_panel=True)
    assert exe.read_bytes() == EXE
    assert started == [(exe, self_update.UPDATED, "9.0.0", self_update.SHOW_PANEL)]
    self_update.clean_up(exe, version="9.0.0")  # done by the new version a minute later
    assert [p.name for p in exe.parent.iterdir()] == ["Baklipi.exe"]
    assert list(self_update.folder().iterdir()) == []


@pytest.mark.parametrize(
    "trouble",
    [
        {"returncode": 1},  # ends at once
        {"returncode": None},  # runs but never says that it is ready
        {"returncode": None, "on_start": says_started("8.0.0")},  # some other version answered
    ],
)
def test_the_old_version_comes_back_when_the_new_one_does_not_start(place, monkeypatch, trouble):
    exe, ready = place
    started = pretend(monkeypatch, **trouble)
    assert not self_update.hand_over(ready, exe, show_panel=False)
    assert exe.read_bytes() == b"old version"
    assert started[-1] == (exe, self_update.UPDATE_FAILED, "9.0.0")
    self_update.clean_up(exe, version=__version__, failed="9.0.0")
    assert [p.name for p in exe.parent.iterdir()] == ["Baklipi.exe"]
    assert not ready.path.exists()  # a version that failed is not kept


def test_the_old_version_comes_back_when_windows_refuses_to_start_the_new_one(place, monkeypatch):
    exe, ready = place
    calls = []

    def start(path, *args):
        calls.append(args)
        if args[0] == self_update.UPDATED:
            exe.unlink()  # antivirus took it away
            raise OSError("virus or potentially unwanted software")
        return Process(None)

    monkeypatch.setattr(self_update, "start", start)
    assert not self_update.hand_over(ready, exe, show_panel=False)
    assert exe.read_bytes() == b"old version" and calls[-1] == (self_update.UPDATE_FAILED, "9.0.0")


def test_a_file_changed_after_the_download_is_not_installed(place, monkeypatch):
    exe, ready = place
    ready.path.write_bytes(b"MZ something else")
    started = pretend(monkeypatch)
    assert not self_update.hand_over(ready, exe, show_panel=False)
    assert exe.read_bytes() == b"old version"
    assert [p.name for p in exe.parent.iterdir()] == ["Baklipi.exe"]
    assert started == [(exe, self_update.UPDATE_FAILED, "9.0.0")]


def test_a_locked_exe_leaves_everything_as_it_was(place, monkeypatch):
    exe, ready = place
    real = self_update.os.replace

    def replace(source, target):
        if Path(target) == exe and Path(source).name.endswith("update-new.exe"):
            raise PermissionError("in use")
        real(source, target)

    monkeypatch.setattr(self_update.os, "replace", replace)
    pretend(monkeypatch)
    assert not self_update.hand_over(ready, exe, show_panel=False)
    assert exe.read_bytes() == b"old version"


def test_confirming_costs_nothing_without_an_update(tmp_path, monkeypatch):
    monkeypatch.setattr(self_update.settings_mod, "app_dir", lambda: tmp_path / "data")
    self_update.confirm_start()
    self_update.clean_up(tmp_path / "Baklipi.exe")
    assert not (tmp_path / "data").exists()


def test_a_version_that_waits_to_be_installed_is_kept(place):
    exe, ready = place
    self_update.clean_up(exe, version=__version__)
    assert ready.path.exists()


def test_the_users_own_files_next_to_the_exe_are_never_touched(place, monkeypatch):
    exe, ready = place
    own = exe.with_name("Baklipi.old.exe")
    own.write_bytes(b"my own copy")
    pretend(monkeypatch, returncode=None, on_start=says_started("9.0.0"))
    self_update.hand_over(ready, exe, show_panel=False)
    self_update.clean_up(exe, version="9.0.0")
    assert own.read_bytes() == b"my own copy"


# ---------- the command line between two versions ----------
def test_how_a_version_tells_the_next_one_what_happened():
    read = self_update.read_start
    assert read([]) == self_update.Start()
    assert read([self_update.UPDATED, "9.0.0", self_update.SHOW_PANEL]) == self_update.Start("9.0.0", "", True)
    assert read([self_update.UPDATE_FAILED, "9.0.0"]) == self_update.Start("", "9.0.0", False)
    assert read([self_update.UPDATED]) == self_update.Start()
    assert read([self_update.UPDATED, "<b>x</b>"]) == self_update.Start()  # shown to the user: only a version


def test_the_words_older_versions_use_never_change():
    # An installed app starts the *next* version with these: renaming one would stop every later update.
    assert self_update.START_CHECK == "--start-check"
    assert (self_update.UPDATED, self_update.UPDATE_FAILED) == ("--updated", "--update-failed")
    assert self_update.SHOW_PANEL == "--show-panel"
    assert self_update.STARTED_FILE == "started.txt"


def test_only_the_exe_in_a_folder_we_may_write_to_updates_itself(tmp_path, monkeypatch):
    exe = tmp_path / "Baklipi.exe"
    assert not self_update.can_install(exe, frozen=False)  # a developer's checkout
    assert self_update.can_install(exe, frozen=True)
    assert not self_update.can_install(tmp_path / "missing" / "Baklipi.exe", frozen=True)  # e.g. Microsoft Store
    assert list(tmp_path.iterdir()) == []


def test_a_failed_version_is_remembered():
    assert settings.DEFAULTS["update_failed"] == ""


# ---------- the file for the website, and the test build ----------
def _tool(name):
    from importlib import util

    spec = util.spec_from_file_location(name, Path(__file__).resolve().parent.parent / "tools" / f"{name}.py")
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_file_for_the_website_fits_the_exe(tmp_path):
    exe = tmp_path / "Baklipi.exe"
    exe.write_bytes(EXE)
    _tool("make_update_json").make(exe, tmp_path / "website" / "update.json")
    update = updates.parse((tmp_path / "website" / "update.json").read_text(encoding="utf-8"))
    assert update.version == __version__ and update.sha256 == SHA


def test_the_test_build_still_fits_the_source():
    # Told here in a second instead of after the whole Windows build.
    root = Path(__file__).resolve().parent.parent
    source = (root / "tools" / "self_update_test.py").read_text(encoding="utf-8")
    names: dict = {"__name__": "test", "__file__": str(root / "tools" / "self_update_test.py")}
    start, end = source.index("MARK = "), source.index("def build")
    exec(source[start:end], names | {"__version__": __version__}, names)  # noqa: S102 (our own tool)
    for name, before, after in names["PATCHES"]:
        text = (root / name).read_text(encoding="utf-8")
        assert text.count(before) == 1, (name, before)
        compile(text.replace(before, after), name, "exec")
