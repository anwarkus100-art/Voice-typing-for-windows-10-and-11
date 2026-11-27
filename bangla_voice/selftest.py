"""Diagnostics: ``BanglaVoiceTyping.exe --self-test <in.wav> <out.json> [language]``.

Recognises a WAV file through the same code path as the app (bundled FLAC
encoder + Google request) and writes the result as JSON. CI runs it on the
built .exe; it also helps diagnose a user's machine.
"""

from __future__ import annotations

import json
import traceback
from pathlib import Path


def run(args: list[str]) -> int:
    if len(args) < 2:
        return 2
    wav, out = args[0], args[1]
    language = args[2] if len(args) > 2 else "en-US"
    result: dict = {"ok": False}
    try:
        import speech_recognition as sr

        from .engine import GOOGLE_ENDPOINT, REQUEST_TIMEOUT

        recognizer = sr.Recognizer()
        recognizer.operation_timeout = REQUEST_TIMEOUT
        with sr.AudioFile(wav) as source:
            audio = recognizer.record(source)
        result["flac_bytes"] = len(audio.get_flac_data())
        try:
            result["endpoint"] = GOOGLE_ENDPOINT
            result["text"] = recognizer.recognize_google(audio, language=language, endpoint=GOOGLE_ENDPOINT)
        except sr.UnknownValueError:
            result["text"] = ""
        except sr.RequestError as exc:
            result["request_error"] = str(exc)
        result["ok"] = True
    except Exception:
        result["error"] = traceback.format_exc()
    Path(out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if result["ok"] else 1
