"""Security checks from ENGINEERING_PROTOCOL Part B (B3 secrets, B4 transport, B7 no PII in logs)."""

import re
from pathlib import Path

import speech_recognition as sr

from bangla_voice import google_speech, translator

ROOT = Path(__file__).resolve().parent.parent
SOURCES = [p for p in (ROOT / "bangla_voice").rglob("*.py")]


def test_voice_is_sent_over_https_only():
    assert google_speech.GOOGLE_ENDPOINT.startswith("https://")
    request = google_speech.build_request(sr.AudioData(b"\x00\x00", 16000, 2), "bn-BD")
    assert request.full_url.startswith("https://")


def test_translation_is_sent_over_https_only():
    assert translator.TRANSLATE_ENDPOINT.startswith("https://")
    assert translator.build_url("আমি").startswith("https://")


def test_no_plain_http_urls_in_code():
    for path in SOURCES:
        for line in path.read_text(encoding="utf-8").splitlines():
            if "http://" in line and not line.strip().startswith("#"):
                raise AssertionError(f"plain http URL in {path.name}: {line.strip()}")


def test_no_secrets_in_repository():
    pattern = re.compile(r"(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}", re.IGNORECASE)
    for path in ROOT.rglob("*"):
        if ".git" in path.parts or not path.is_file() or path.suffix not in {".py", ".yml", ".json", ".toml", ".md"}:
            continue
        assert not pattern.search(path.read_text(encoding="utf-8", errors="ignore")), path


def test_recognised_text_is_never_logged():
    # What the user says is private: no log call may include the transcript.
    for path in SOURCES:
        for line in path.read_text(encoding="utf-8").splitlines():
            if re.search(r"\blog\.\w+\(", line):
                assert not re.search(r"\b(text|raw|transcript)\b", line), f"{path.name}: {line.strip()}"


def test_the_part_of_pillow_with_a_known_hole_is_never_used():
    # CVE-2026-137940 (ADR-022): a crafted picture can crash Pillow's ImageMath, and there is no fix yet. The
    # owner allowed this one exception in pip-audit because the app only draws its own pictures.
    for path in [*(ROOT / "bangla_voice").glob("*.py"), ROOT / "run.pyw"]:
        code = path.read_text(encoding="utf-8")
        assert "ImageMath" not in code and "Image.open" not in code, path.name
    workflow = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    assert workflow.count("--ignore-vuln") == 1 and "--ignore-vuln CVE-2026-137940" in workflow
