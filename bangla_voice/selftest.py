"""Diagnostics: ``Baklipi.exe --self-test <in.wav> <out.json> [language]``.

Recognises a WAV file through the same code path as the app (the voice filter
and phrase preparation of T1.19, then raw PCM over HTTPS to Google, no FLAC
encoder), translates a fixed Bangla sentence to English
(T1.11), and writes the result as JSON. CI runs it on the built .exe; it also
helps diagnose a user's machine.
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

        from . import google_speech
        from .audio_prep import HighPass
        from .engine import REQUEST_TIMEOUT, prepared

        with sr.AudioFile(wav) as source:
            audio = sr.Recognizer().record(source)
        if audio.sample_width == 2:  # what the capture thread does to every chunk (T1.19)
            audio = sr.AudioData(HighPass(audio.sample_rate).process(audio.frame_data), audio.sample_rate, 2)
            result["voice_filter"] = True
        audio = prepared(audio)
        request = google_speech.build_request(audio, language)
        result["endpoint"] = google_speech.GOOGLE_ENDPOINT
        result["content_type"] = request.get_header("Content-type")
        result["audio_bytes"] = len(request.data)
        try:
            result["text"] = google_speech.recognize(audio, language, REQUEST_TIMEOUT)
        except sr.UnknownValueError:
            result["text"] = ""
        except sr.RequestError as exc:
            result["request_error"] = str(exc)
        result["ok"] = True
        _translation(result)
    except Exception:
        result["error"] = traceback.format_exc()
    Path(out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if result["ok"] else 1


TRANSLATION_SAMPLE = "আমি ভাত খাই দাঁড়ি"  # → "I eat rice." ("দাঁড়ি" is the spoken full stop)


def _translation(result: dict) -> None:
    from . import translator

    result["translate_endpoint"] = translator.TRANSLATE_ENDPOINT
    try:
        result["translation"] = translator.translate_phrase(TRANSLATION_SAMPLE)
    except translator.TranslationError as exc:
        result["translation_error"] = str(exc)
