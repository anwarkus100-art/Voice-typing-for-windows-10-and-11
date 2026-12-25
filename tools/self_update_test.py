"""The real exe updates itself on Windows (T1.40). Only for a throw-away CI computer.

    python tools/self_update_test.py build test-build                       a second exe that plays other versions
    python tools/self_update_test.py run dist/Baklipi.exe test-build/Baklipi.exe

``run`` pretends to be the owner's website and GitHub: it points their names to this computer (hosts file) and lets
Windows trust a certificate of its own, so the shipped exe is tested exactly as it is, over HTTPS, without any
switch for tests inside. Five copies of the app run at the same time, each with its own settings folder:

* good:    the shipped exe finds a new version, installs it, and the new one runs in its place;
* other:   the download is not the file that the website named: nothing changes;
* broken:  the right file, but not a program: nothing changes, and that version is not tried again;
* refuses: works when tried, but ends when it really starts: the old version comes back;
* hangs:   starts but never says that it runs: the old version comes back.

The test build is this source with a few lines changed (``PATCHES``). Its version is a mark at the end of the file,
so one build can play every version.
"""

import hashlib
import http.server
import json
import os
import pathlib
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace", line_buffering=True)

from bangla_voice import __version__, updates

MARK = 40  # bytes at the end of a test exe: "TEST-BUILD:98.0.0:ok      "
PATCHES = [
    (
        "bangla_voice/__init__.py",
        f'__version__ = "{__version__}"',
        'import sys\n\n_mark = ["TEST-BUILD", "0.0.0", "ok"]  # while PyInstaller builds\n'
        'if getattr(sys, "frozen", False):\n    with open(sys.executable, "rb") as _exe:\n'
        f'        _mark = _exe.read()[-{MARK}:].decode("latin-1").split(":")\n'
        "__version__, BEHAVIOUR = _mark[1], _mark[2].strip()",
    ),
    ("bangla_voice/updates.py", "FIRST_CHECK_MS = 60_000", "FIRST_CHECK_MS = 8_000"),
    ("bangla_voice/self_update.py", "START_SECONDS = 120", "START_SECONDS = 15"),
    # Several copies run at the same time, so each settings folder has its own "already running" sign.
    (
        "bangla_voice/app.py",
        'winapi.acquire_single_instance("BanglaVoiceTyping")',
        'winapi.acquire_single_instance("BaklipiTest" + os.environ["APPDATA"].replace("\\\\", "/"))',
    ),
    (
        "bangla_voice/app.py",
        "    log_path = _setup_logging()\n",
        "    from . import BEHAVIOUR\n\n"
        '    if BEHAVIOUR == "refuses":\n        os._exit(3)\n'
        '    if BEHAVIOUR == "hangs":\n        time.sleep(600)\n'
        "    log_path = _setup_logging()\n",
    ),
]


def build(out: pathlib.Path) -> None:
    with tempfile.TemporaryDirectory() as folder:
        copy = pathlib.Path(folder) / "source"
        skip = shutil.ignore_patterns(".git", "__pycache__", "build", "dist", "docs", "tests", ".*_cache", out.name)
        shutil.copytree(ROOT, copy, ignore=skip)
        for name, before, after in PATCHES:
            path = copy / name
            text = path.read_text(encoding="utf-8")
            assert text.count(before) == 1, f"{name}: {before!r} is there {text.count(before)} times"
            path.write_text(text.replace(before, after), encoding="utf-8")
        command = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed", "--name", "Baklipi"]
        command += ["--additional-hooks-dir", "hooks", "--distpath", str(out.resolve()), "run.pyw"]
        env = {**os.environ, "PYINSTALLER_CONFIG_DIR": str(pathlib.Path(folder) / "cache")}
        subprocess.run(command, cwd=copy, env=env, check=True)  # noqa: S603


def played(exe: bytes, version: str, behaviour: str = "ok") -> bytes:
    return exe + f"TEST-BUILD:{version}:{behaviour}".ljust(MARK).encode()


# ---------------------------------------------------------------- the pretend internet
HOSTS = pathlib.Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "drivers" / "etc" / "hosts"
NAMES = ("arsolutionbd.com", "github.com", "release-assets.githubusercontent.com")
OPENSSL_SETTINGS = """[req]
distinguished_name = name
x509_extensions = extensions
prompt = no
[name]
CN = Baklipi update test
[extensions]
basicConstraints = critical, CA:TRUE
subjectAltName = DNS:arsolutionbd.com, DNS:github.com, DNS:release-assets.githubusercontent.com
"""


class Site(http.server.BaseHTTPRequestHandler):
    files: dict[str, bytes] = {}  # "host/path" → content
    asked: list[str] = []

    def do_GET(self):
        address = f"{self.headers['Host']}{self.path}"
        self.asked.append(address)
        if address.startswith("github.com/") and f"release-assets.githubusercontent.com{self.path}" in self.files:
            self.send_response(302)  # as GitHub does it
            self.send_header("Location", f"https://release-assets.githubusercontent.com{self.path}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = self.files.get(address)
        self.send_response(404 if body is None else 200)
        self.send_header("Content-Length", str(len(body or b"")))
        self.end_headers()
        self.wfile.write(body or b"")

    def log_message(self, *args):
        pass


def serve(folder: pathlib.Path) -> http.server.ThreadingHTTPServer:
    settings, key, certificate = folder / "openssl.cnf", folder / "key.pem", folder / "certificate.pem"
    settings.write_text(OPENSSL_SETTINGS, encoding="utf-8")
    openssl = shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe"
    command = [openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-config", str(settings)]
    subprocess.run([*command, "-keyout", str(key), "-out", str(certificate)], check=True, capture_output=True)  # noqa: S603
    subprocess.run(["certutil", "-addstore", "-f", "Root", str(certificate)], check=True, capture_output=True)  # noqa: S603, S607
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 443), Site)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certificate, key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


# ---------------------------------------------------------------- one copy of the app
class Copy:
    def __init__(self, folder: pathlib.Path, name: str, old: bytes, version: str, new: bytes, sha256: str = "") -> None:
        self.name, self.old, self.new, self.version = name, old, new, version
        self.exe = folder / name / "app" / "Baklipi.exe"
        self.exe.parent.mkdir(parents=True)
        self.exe.write_bytes(old)
        self.data = folder / name / "data" / "BanglaVoiceTyping"
        self.data.mkdir(parents=True)
        own = {"first_run_done": True, "bangla_digits": False, "update_last_check": 0}
        path = "/baklipi/update.json"
        if name != "good":  # the shipped exe uses its built-in address
            path = f"/baklipi/{name}/update.json"
            own["update_url"] = f"https://arsolutionbd.com{path}"
        (self.data / "settings.json").write_text(json.dumps(own), encoding="utf-8")
        file = {"version": version, "url": updates.UPDATE_URL, "sha256": sha256 or hashlib.sha256(new).hexdigest()}
        Site.files[f"arsolutionbd.com{path}"] = json.dumps(file).encode()
        release = updates.download_url(version).removeprefix("https://github.com")
        Site.files[f"release-assets.githubusercontent.com{release}"] = new

    def start(self) -> None:
        env = {**os.environ, "APPDATA": str(self.data.parent)}
        subprocess.Popen([str(self.exe)], env=env, cwd=self.exe.parent)  # noqa: S603

    def log(self) -> str:
        try:
            return (self.data / "app.log").read_text(encoding="utf-8")
        except OSError:
            return ""

    def settings(self) -> dict:
        try:
            return json.loads((self.data / "settings.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def leftovers(self) -> list[str]:
        update = self.data / "update"
        return [p.name for p in self.exe.parent.iterdir() if p != self.exe] + [
            p.name for p in (update.iterdir() if update.is_dir() else [])
        ]

    def state(self) -> dict:
        """What is wrong now, by name; empty = as it should be."""
        log, settings = self.log(), self.settings()
        installed = self.name == "good"
        starts = log.count(f"(version {self.version if installed else '98.0.0'})")
        now = self.exe.read_bytes() if self.exe.exists() else b""
        checks = {
            "the right exe is in place": now == (self.new if installed else self.old),
            "it runs": starts == (2 if self.name in ("refuses", "hangs") else 1),
            "nothing is left behind": not self.leftovers(),
            "the user's settings are kept": settings.get("bangla_digits") is False,
            "failed version": settings.get("update_failed", "")
            == (self.version if self.name in ("broken", "refuses", "hangs") else ""),
            "told once": installed or settings.get("update_notified") == self.version,
            "the reason is in the log": {
                "good": f"version {self.version} runs",
                "other": "is not the file that the website named",
                "broken": "DoesNotWorkHere",
                "refuses": "did not start; going back",
                "hangs": "did not start; going back",
            }[self.name]
            in log,
        }
        return {name: ok for name, ok in checks.items() if not ok}


def running(folder: pathlib.Path) -> list[tuple[int, str]]:
    """Process number and exe of everything that runs from ``folder``."""
    ask = "Get-CimInstance Win32_Process | Where-Object ExecutablePath | "
    ask += "ForEach-Object { '{0}|{1}' -f $_.ProcessId, $_.ExecutablePath }"
    command = ["powershell", "-NoProfile", "-Command", ask]
    out = subprocess.run(command, capture_output=True, text=True, check=True).stdout  # noqa: S603
    rows = [line.split("|", 1) for line in out.splitlines() if "|" in line]
    return [(int(pid), path) for pid, path in rows if path.lower().startswith(str(folder).lower())]


def run(shipped: pathlib.Path, test: pathlib.Path) -> int:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("This changes the hosts file and the trusted certificates: only for a CI computer.")
    shipped_exe, test_exe = shipped.read_bytes(), test.read_bytes()
    old = played(test_exe, "98.0.0")
    folder = pathlib.Path(tempfile.mkdtemp(prefix="baklipi-update-")).resolve()
    hosts = HOSTS.read_bytes()
    try:
        serve(folder)
        HOSTS.write_bytes(hosts + "".join(f"\r\n127.0.0.1 {name}" for name in NAMES).encode() + b"\r\n")
        subprocess.run(["ipconfig", "/flushdns"], check=True, capture_output=True)  # noqa: S607
        copies = [
            Copy(folder, "good", shipped_exe, "99.0.1", played(test_exe, "99.0.1")),
            Copy(folder, "other", old, "99.0.2", played(test_exe, "99.0.2"), sha256="0" * 64),
            Copy(folder, "broken", old, "99.0.3", b"MZ this is not a program" * 1000),
            Copy(folder, "refuses", old, "99.0.4", played(test_exe, "99.0.4", "refuses")),
            Copy(folder, "hangs", old, "99.0.5", played(test_exe, "99.0.5", "hangs")),
        ]
        began = time.monotonic()
        for copy in copies:
            copy.start()
        waiting = list(copies)
        while waiting and time.monotonic() - began < 240:
            time.sleep(1)
            for copy in [c for c in waiting if not c.state()]:
                waiting.remove(copy)
                print(f"PASS  {copy.name}: {time.monotonic() - began:.0f} s", flush=True)
        for copy in waiting:
            print(f"FAIL  {copy.name}: not true: {list(copy.state())}; left behind: {copy.leftovers()}\n{copy.log()}")
        programs = running(folder)
        # One-file exe = two processes. The old ones have ended, and so has the version that hung.
        for copy in copies:
            mine = [path for _pid, path in programs if path.lower().startswith(str(copy.exe.parent).lower())]
            print(f"      {copy.name}: {len(mine)} processes")
            if len(mine) != 2:
                print(f"FAIL  {copy.name}: {mine}")
                waiting.append(copy)
        print("      asked for:", *sorted(set(Site.asked)), sep="\n        ")
        return 1 if waiting else 0
    finally:
        HOSTS.write_bytes(hosts)
        for pid, _path in running(folder):  # only what runs from our own test folder
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)  # noqa: S603, S607


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(pathlib.Path(sys.argv[2]))
    else:
        sys.exit(run(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])))
