"""Build the microphone library from its source, without the part that talks to sound drivers (T1.37, ADR-025).

The ready-made PyAudio for Windows holds PortAudio with four ways to the microphone. One of them, "WDM-KS", asks the
sound drivers directly, below Windows' own sound system, every time PortAudio starts, although this app never uses it.
A weak driver may not survive that (audacity/audacity#11906). So the exe is built with the same PortAudio (same
version, same source) with only "MME" switched on, Windows' ordinary sound system, which the app has always used.

    python tools/build_pyaudio.py                       build it and install it (Windows, needs git, cmake and MSVC)
    python tools/build_pyaudio.py --check               is the installed one free of driver access?
    python tools/build_pyaudio.py --check Baklipi.exe   and the one inside the exe?
"""

import importlib.util
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

# PortAudio v19.7.0, the version inside PyAudio 0.2.14's own Windows package.
PORTAUDIO_URL = "https://github.com/PortAudio/portaudio.git"
PORTAUDIO_COMMIT = "147dd722548358763a8b649b3e4b41dfffbcfbb6"
PYAUDIO = "PyAudio==0.2.14 --hash=sha256:78dfff3879b4994d1f4fc6485646a57755c6ee3c19647a491f790a0895bd2f87"

SWITCHES = {
    "PA_USE_WMME": "ON",
    "PA_USE_WDMKS": "OFF",  # talks to the drivers
    "PA_USE_WDMKS_DEVICE_INFO": "OFF",  # so does this: MME would ask them how many channels they have
    "PA_USE_DS": "OFF",
    "PA_USE_WASAPI": "OFF",
    "PA_USE_ASIO": "OFF",
    "PA_BUILD_SHARED": "OFF",
    "PA_BUILD_STATIC": "ON",
    "PA_LIBNAME_ADD_SUFFIX": "OFF",
    "PA_DLL_LINK_WITH_STATIC_RUNTIME": "ON",
    "CMAKE_POLICY_VERSION_MINIMUM": "3.5",  # today's CMake refuses the older version named in PortAudio's file
}
# Words that are in the file only if it can reach the drivers: the Windows call itself, the library that lists
# drivers, and the name of that part of PortAudio.
FORBIDDEN = (b"DeviceIoControl", b"SETUPAPI", b"SetupDi", b"WDM-KS")


def driver_access(library: bytes) -> list[str]:
    """What in this library can talk to a driver; [] = nothing."""
    text = library.lower()
    return [word.decode() for word in FORBIDDEN if word.lower() in text]


def installed_library() -> bytes:
    return pathlib.Path(importlib.util.find_spec("pyaudio._portaudio").origin).read_bytes()


def library_in_exe(exe: str) -> bytes:
    from PyInstaller.archive.readers import CArchiveReader

    archive = CArchiveReader(exe)
    (name,) = (name for name in archive.toc if "_portaudio" in name)
    return archive.extract(name)


def check(exe: str | None) -> None:
    library = library_in_exe(exe) if exe else installed_library()
    found = driver_access(library)
    if found:
        sys.exit(f"The microphone library in {exe or 'this Python'} can talk to sound drivers: {found}")
    if b"waveInOpen" not in library:
        sys.exit("This does not look like the microphone library: no waveInOpen in it")
    print(f"The microphone library in {exe or 'this Python'} ({len(library) // 1024} KB) has no driver access.")


def build() -> None:
    def run(*command: str, env: dict[str, str] | None = None) -> None:
        print(">", *command, flush=True)
        subprocess.run(command, check=True, env=env)  # noqa: S603

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        work = pathlib.Path(folder)
        source, made, kit = work / "portaudio", work / "made", work / "kit"
        run("git", "init", "-q", str(source))
        run("git", "-C", str(source), "fetch", "-q", "--depth", "1", PORTAUDIO_URL, PORTAUDIO_COMMIT)
        run("git", "-C", str(source), "checkout", "-q", PORTAUDIO_COMMIT)
        run("cmake", "-S", str(source), "-B", str(made), "-A", "x64", *(f"-D{k}={v}" for k, v in SWITCHES.items()))
        run("cmake", "--build", str(made), "--config", "Release", "--target", "portaudio_static")

        # PyAudio's setup.py expects the folders of a vcpkg package.
        shutil.copytree(source / "include", kit / "include")
        (kit / "lib").mkdir()
        (library,) = made.rglob("portaudio.lib")
        shutil.copy(library, kit / "lib")
        wanted = work / "pyaudio.txt"
        wanted.write_text(PYAUDIO, encoding="ascii")
        pip = (sys.executable, "-m", "pip")
        wheels = work / "wheels"
        options = ("--no-deps", "--no-binary", "PyAudio", "--no-cache-dir", "--require-hashes")
        env = {**os.environ, "VCPKG_PATH": str(kit)}
        run(*pip, "wheel", *options, "-r", str(wanted), "-w", str(wheels), env=env)
        (wheel,) = wheels.glob("*.whl")
        run(*pip, "install", "--force-reinstall", "--no-deps", str(wheel))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        check(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        build()
        check(None)
