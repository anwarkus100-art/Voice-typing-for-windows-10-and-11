"""User settings stored in %APPDATA%\\BanglaVoiceTyping\\settings.json."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .segmenter import Timing

LANGUAGES = {
    "bn-BD": "বাংলা (বাংলাদেশ)",
    "bn-IN": "বাংলা (ভারত)",
    "en-US": "English",
}

INSERT_MODES = {
    "paste": "পেস্ট (প্রস্তাবিত)",
    "type": "টাইপ (কী-স্ট্রোক)",
}

DEFAULTS: dict = {
    "language": "bn-BD",
    "insert_mode": "paste",
    "bangla_digits": True,
    # Timing (seconds). See PLAN.md §4.6 for why these values.
    "pause_seconds": 1.0,
    "silence_timeout": 5.0,
    "initial_timeout": 8.0,
    "first_run_done": False,
}

# (min, max) accepted for numeric settings; out-of-range values are clamped.
_RANGES = {
    "pause_seconds": (0.5, 3.0),
    "silence_timeout": (2.0, 15.0),
    "initial_timeout": (3.0, 30.0),
}


def app_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "BanglaVoiceTyping"


def settings_path() -> Path:
    return app_dir() / "settings.json"


def sanitize(raw: dict) -> dict:
    """Merge ``raw`` over the defaults, dropping wrong types and clamping numbers."""
    result = dict(DEFAULTS)
    for key, default in DEFAULTS.items():
        if key not in raw:
            continue
        value = raw[key]
        if isinstance(default, bool):
            if isinstance(value, bool):
                result[key] = value
        elif isinstance(default, float):
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                low, high = _RANGES[key]
                result[key] = float(min(max(value, low), high))
        elif isinstance(default, str):
            if isinstance(value, str):
                result[key] = value
    if result["language"] not in LANGUAGES:
        result["language"] = DEFAULTS["language"]
    if result["insert_mode"] not in INSERT_MODES:
        result["insert_mode"] = DEFAULTS["insert_mode"]
    return result


def load(path: Path | None = None) -> dict:
    path = path or settings_path()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = {}
    return sanitize(raw if isinstance(raw, dict) else {})


def save(settings: dict, path: Path | None = None) -> None:
    path = path or settings_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def timing_from(settings: dict) -> Timing:
    return Timing(
        pause_seconds=settings["pause_seconds"],
        silence_timeout=settings["silence_timeout"],
        initial_timeout=settings["initial_timeout"],
    )
