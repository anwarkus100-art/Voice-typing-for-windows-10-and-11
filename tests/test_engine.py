"""Recognition thread must always finish a session ("done"), whatever Google returns."""

import http.client
import queue

import speech_recognition as sr

from bangla_voice import engine
from bangla_voice.segmenter import Timing


def _run_recognise(monkeypatch, outcomes, cancel=False):
    """Run VoiceEngine._recognise synchronously; each outcome is a text or an exception."""
    calls = iter(outcomes)

    def fake_recognize(audio, language, timeout):
        assert language == "bn-BD" and timeout == engine.REQUEST_TIMEOUT
        result = next(calls)
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr(engine.google_speech, "recognize", fake_recognize)
    posted = []
    eng = engine.VoiceEngine(posted.append)
    session = engine.Session("bn-BD", Timing())
    if cancel:
        session.cancelled.set()
    audio_q = queue.Queue()
    for _ in outcomes:
        audio_q.put(sr.AudioData(b"\x00\x00" * 1600, 16000, 2))
    audio_q.put(None)
    eng._recognise(session, audio_q)
    return posted, session


def test_texts_are_posted_in_order_then_done(monkeypatch):
    posted, session = _run_recognise(monkeypatch, ["আমি", "ভাত খাই"])
    assert posted == [("text", session.id, "আমি"), ("text", session.id, "ভাত খাই"), ("done", session.id)]


def test_unclear_audio_counts_as_noise(monkeypatch):
    posted, session = _run_recognise(monkeypatch, [sr.UnknownValueError(), "ঠিক আছে"])
    assert session.noise_hits == 1
    assert posted == [("text", session.id, "ঠিক আছে"), ("done", session.id)]


def test_network_error_reports_once_and_finishes(monkeypatch):
    posted, session = _run_recognise(monkeypatch, [sr.RequestError("offline"), "skipped"])
    assert posted == [("error", session.id, engine.NET_ERROR), ("done", session.id)]
    assert session.stop_mode == "finish"


def test_unexpected_error_still_finishes_session(monkeypatch):
    # Bug found in review (fix log 2026-11-27 #5): a truncated or garbled Google response
    # raised an exception the thread did not catch, so "done" never came and the panel
    # stayed on "লিখছি…" with Enter swallowed system-wide.
    for exc in (ValueError("bad json"), http.client.IncompleteRead(b"")):
        posted, session = _run_recognise(monkeypatch, [exc, "later"])
        assert posted[-1] == ("done", session.id)
        assert ("error", session.id, engine.NET_ERROR) in posted


def test_cancelled_session_types_nothing(monkeypatch):
    posted, session = _run_recognise(monkeypatch, ["কিছু"], cancel=True)
    assert posted == [("done", session.id)]


def _run_translating(monkeypatch, phrases, translate):
    monkeypatch.setattr(engine.translator, "translate_phrase", translate)
    return _run_recognise_with(monkeypatch, phrases, translate=True)


def _run_recognise_with(monkeypatch, outcomes, translate):
    calls = iter(outcomes)
    monkeypatch.setattr(engine.google_speech, "recognize", lambda audio, language, timeout: next(calls))
    posted = []
    eng = engine.VoiceEngine(posted.append)
    session = engine.Session("bn-BD", Timing(), translate=translate)
    audio_q = queue.Queue()
    for _ in outcomes:
        audio_q.put(sr.AudioData(b"\x00\x00" * 1600, 16000, 2))
    audio_q.put(None)
    eng._recognise(session, audio_q)
    return posted, session


def test_translation_on_posts_english(monkeypatch):
    posted, session = _run_translating(monkeypatch, ["আমি ভাত খাই"], lambda raw, timeout: "I eat rice")
    assert posted == [("translated", session.id, "I eat rice"), ("done", session.id)]


def test_translation_off_never_calls_the_translator(monkeypatch):
    def boom(raw, timeout):
        raise AssertionError("translator called while translation is off")

    monkeypatch.setattr(engine.translator, "translate_phrase", boom)
    posted, session = _run_recognise_with(monkeypatch, ["আমি ভাত খাই"], translate=False)
    assert posted == [("text", session.id, "আমি ভাত খাই"), ("done", session.id)]


def test_failed_translation_types_the_bangla_and_tells_once(monkeypatch):
    # Never lose what was said (R22): the Bangla is typed; the user is told once per session.
    def fail(raw, timeout):
        raise engine.translator.TranslationError("HTTP Error 429")

    posted, session = _run_translating(monkeypatch, ["আমি", "ভাত খাই"], fail)
    assert posted == [
        ("error", session.id, engine.TRANSLATE_ERROR),
        ("text", session.id, "আমি"),
        ("text", session.id, "ভাত খাই"),
        ("done", session.id),
    ]


def test_unexpected_translation_error_still_types_the_bangla(monkeypatch):
    def broken(raw, timeout):
        raise KeyError("odd answer")

    posted, session = _run_translating(monkeypatch, ["আমি"], broken)
    assert ("text", session.id, "আমি") in posted and posted[-1] == ("done", session.id)
