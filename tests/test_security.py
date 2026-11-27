"""Security checks from ENGINEERING_PROTOCOL Part B (B3 secrets, B4 transport, B7 no PII in logs)."""

import re
from pathlib import Path

from bangla_voice import engine

ROOT = Path(__file__).resolve().parent.parent
SOURCES = [p for p in (ROOT / "bangla_voice").rglob("*.py")]


def test_voice_is_sent_over_https_only():
    assert engine.GOOGLE_ENDPOINT.startswith("https://")
    for path in SOURCES:
        code = path.read_text(encoding="utf-8")
        assert "recognize_google(" not in code or "endpoint=GOOGLE_ENDPOINT" in code, path.name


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
