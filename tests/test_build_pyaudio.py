"""The microphone library in the exe must not talk to sound drivers (T1.37, R35)."""

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_pyaudio", ROOT / "tools" / "build_pyaudio.py")
build_pyaudio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_pyaudio)


def test_driver_access_is_found_in_a_library():
    ordinary = b"...PyInit__portaudio\0WINMM.dll\0waveInOpen\0MME\0"
    assert build_pyaudio.driver_access(ordinary) == []
    assert build_pyaudio.driver_access(ordinary + b"KERNEL32.dll\0DeviceIoControl\0") == ["DeviceIoControl"]
    assert "SETUPAPI" in build_pyaudio.driver_access(ordinary + b"SetupAPI.dll\0SetupDiGetClassDevsA\0")
    assert build_pyaudio.driver_access(ordinary + b"Windows WDM-KS\0") == ["WDM-KS"]


def test_only_the_ordinary_windows_sound_system_is_switched_on():
    ways = {"PA_USE_WMME", "PA_USE_WDMKS", "PA_USE_WDMKS_DEVICE_INFO", "PA_USE_DS", "PA_USE_WASAPI", "PA_USE_ASIO"}
    assert {name for name in ways if build_pyaudio.SWITCHES[name] == "ON"} == {"PA_USE_WMME"}


def test_the_version_is_the_one_in_the_requirements_and_ci_uses_it():
    wanted = build_pyaudio.PYAUDIO.split(" ")[0]
    assert wanted in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    ci = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    built, others = ci.index("python tools/build_pyaudio.py\n"), ci.index("pip install -r requirements-dev.txt")
    assert built < others, "the ready-made library would be installed first"
    assert ci.index("PyInstaller --noconfirm") < ci.index("build_pyaudio.py --check dist")
