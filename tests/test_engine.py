"""Recognition thread must always finish a session ("done"), whatever Google returns."""

import http.client
import math
import queue
import threading
import time
from array import array

import speech_recognition as sr

from bangla_voice import audio_prep, engine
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


class _FakeMic:
    """Stands in for an open microphone stream and records how many are open at once."""

    SAMPLE_RATE, SAMPLE_WIDTH, CHUNK = 16000, 2, 512
    active = peak = 0
    lock = threading.Lock()

    def __init__(self):
        with _FakeMic.lock:
            _FakeMic.active += 1
            _FakeMic.peak = max(_FakeMic.peak, _FakeMic.active)
        self.stream = self

    def close(self):
        time.sleep(0.05)  # closing the sound device takes a moment
        with _FakeMic.lock:
            _FakeMic.active -= 1

    def read(self, size):
        time.sleep(0.005)
        return b"\x00\x00" * size


def test_a_new_session_waits_until_the_last_one_closed_the_microphone(monkeypatch):
    # Found by CI (T1.14): Esc and an immediate click on the mic started a new session while the old
    # one was still closing the microphone. PortAudio is not thread-safe, so two threads opening and
    # closing it at once can kill the app.
    _FakeMic.active = _FakeMic.peak = 0
    monkeypatch.setattr(engine._AUDIO, "open", _FakeMic)
    events = queue.Queue()
    eng = engine.VoiceEngine(events.put)
    first = eng.start("bn-BD", Timing())
    time.sleep(0.05)  # listening
    eng.cancel()  # Esc…
    second = eng.start("bn-BD", Timing())  # …and a click on the mic right away
    time.sleep(0.1)
    eng.cancel()
    done = set()
    deadline = time.monotonic() + 5
    while done != {first.id, second.id} and time.monotonic() < deadline:
        try:
            event = events.get(timeout=0.2)
        except queue.Empty:
            continue
        if event[0] == "done":
            done.add(event[1])
    assert done == {first.id, second.id}, "a session never finished"
    assert _FakeMic.peak == 1, "two sessions had the microphone open at the same time"


# ---------- T1.19: single words and voice focus ----------
def _recognise_phrases(monkeypatch, phrases, outcome, cancel=False):
    seen = []

    def fake_recognize(audio, language, timeout):
        seen.append(audio)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    monkeypatch.setattr(engine.google_speech, "recognize", fake_recognize)
    posted = []
    session = engine.Session("bn-BD", Timing())
    if cancel:
        session.cancelled.set()
    audio_q = queue.Queue()
    for phrase in phrases:
        audio_q.put(phrase)
    audio_q.put(None)
    engine.VoiceEngine(posted.append)._recognise(session, audio_q)
    return posted, session, seen


def _phrase(seconds, voiced, amplitude=1000):
    n = int(16000 * seconds)
    return engine.Phrase(array("h", [amplitude, -amplitude] * (n // 2)).tobytes(), 16000, 2, voiced)


def test_a_clear_word_google_did_not_understand_asks_to_say_it_again(monkeypatch):
    posted, session, _ = _recognise_phrases(monkeypatch, [_phrase(1.0, voiced=0.5)], sr.UnknownValueError())
    assert ("unclear", session.id) in posted
    # It was speech, not noise: the microphone must not get less sensitive.
    assert session.noise_hits == 0


def test_a_short_burst_google_did_not_understand_is_noise(monkeypatch):
    posted, session, _ = _recognise_phrases(monkeypatch, [_phrase(1.0, voiced=0.15)], sr.UnknownValueError())
    assert ("unclear", session.id) not in posted
    assert session.noise_hits == 1


def test_no_say_it_again_after_esc(monkeypatch):
    posted, session, seen = _recognise_phrases(
        monkeypatch, [_phrase(1.0, voiced=0.5)], sr.UnknownValueError(), cancel=True
    )
    assert not seen and ("unclear", session.id) not in posted


def test_google_gets_a_short_quiet_word_padded_and_raised(monkeypatch):
    word = _phrase(0.4, voiced=0.3, amplitude=1000)
    posted, session, seen = _recognise_phrases(monkeypatch, [word], "ঠিক")
    assert ("text", session.id, "ঠিক") in posted
    sent = seen[0]
    assert len(sent.frame_data) // 2 >= int(16000 * audio_prep.MIN_PHRASE_SECONDS)
    samples = array("h")
    samples.frombytes(sent.frame_data)
    assert max(samples) == 1000 * audio_prep.MAX_GAIN


class _ScriptedSource:
    """A microphone that plays a script of (seconds, amplitude) once, then silence."""

    SAMPLE_RATE, SAMPLE_WIDTH, CHUNK = 16000, 2, 512

    def __init__(self, script):
        self.chunks = []
        for seconds, amplitude in script:
            for _ in range(round(seconds / (512 / 16000))):
                self.chunks.append(array("h", [amplitude, -amplitude] * 256).tobytes())
        self.stream = self

    def read(self, size):
        return self.chunks.pop(0) if self.chunks else bytes(2 * size)


def test_a_click_puts_the_panel_back_to_listening(monkeypatch):
    posted = []
    eng = engine.VoiceEngine(posted.append)
    session = engine.Session("bn-BD", Timing(initial_timeout=3.0))
    source = _ScriptedSource([(1.0, 0), (0.064, 3000)])  # silence, then a 64 ms click
    audio_q = queue.Queue()
    assert eng._listen(session, source, audio_q) == "timeout"
    states = [e[2] for e in posted if e[0] == "state"]
    assert states == ["listening", "hearing", "listening"]
    assert audio_q.empty()  # nothing went to Google


def test_capture_removes_hum_before_detecting_speech(monkeypatch):
    # A steady 50 Hz hum (fan, mains) must not count as speech. Without the filter the hum is louder
    # than the capped threshold and the panel would show "hearing" for ever.
    posted = []
    eng = engine.VoiceEngine(posted.append)
    session = engine.Session("bn-BD", Timing(initial_timeout=2.0))

    class Hum:
        SAMPLE_RATE, SAMPLE_WIDTH, CHUNK = 16000, 2, 512

        def __init__(self):
            self.stream = self
            self.i = 0

        def read(self, size):
            if self.i > 16000 * 4:  # safety stop: the test must end even if the hum counts as speech
                session.stop_mode = "cancel"
            out = array("h")
            for _ in range(size):
                out.append(int(1500 * math.sin(2 * math.pi * 50 * self.i / 16000)))
                self.i += 1
            return out.tobytes()

    audio_q = queue.Queue()
    assert eng._listen(session, Hum(), audio_q) == "timeout"
    assert "hearing" not in [e[2] for e in posted if e[0] == "state"]
    assert audio_q.empty()


# ---------- T1.25: "শুনছি…" only once the microphone really hears; one PortAudio for the app ----------
def test_listening_is_shown_only_after_the_first_sound_arrives():
    # Owner (2026-12-14): the panel said "বলুন…" before the microphone was open, so a word said at
    # once was lost. "listening" (the panel's "শুনছি…") must come after the first chunk was read.
    order = []
    eng = engine.VoiceEngine(lambda event: order.append(("post", event[0], event[2] if len(event) > 2 else None)))
    session = engine.Session("bn-BD", Timing(initial_timeout=0.5))

    class Slow(_ScriptedSource):
        def read(self, size):
            order.append(("read",))
            return super().read(size)

    assert eng._listen(session, Slow([]), queue.Queue()) == "timeout"
    first_state = order.index(("post", "state", "listening"))
    assert ("read",) in order[:first_state], order[:3]
    assert [e for e in order if e[:2] == ("post", "state")][0] == ("post", "state", "listening")


def test_no_listening_word_when_the_session_ends_before_the_mic_delivers_sound():
    posted = []
    eng = engine.VoiceEngine(posted.append)
    session = engine.Session("bn-BD", Timing())
    session.stop_mode = "cancel"  # Esc while the microphone was still starting
    assert eng._listen(session, _ScriptedSource([]), queue.Queue()) == "cancel"
    assert not [e for e in posted if e[0] == "state"]


class _FakePyAudio:
    started = 0
    fail_opens = 0

    def __init__(self):
        _FakePyAudio.started += 1
        self.terminated = False

    def open(self, **kwargs):
        assert kwargs["input"] and kwargs["rate"] == engine.SAMPLE_RATE and kwargs["channels"] == 1
        if _FakePyAudio.fail_opens:
            _FakePyAudio.fail_opens -= 1
            raise OSError("Invalid input device")
        return _FakePyStream()

    def terminate(self):
        self.terminated = True


class _FakePyStream:
    def read(self, size, exception_on_overflow=True):
        assert exception_on_overflow is False  # a busy laptop must not end the session with an overflow
        return bytes(2 * size)

    def is_stopped(self):
        return False

    def stop_stream(self):
        pass

    def close(self):
        pass


def _fake_pyaudio(monkeypatch):
    import sys
    import types

    module = types.SimpleNamespace(PyAudio=_FakePyAudio, paInt16=8)
    monkeypatch.setitem(sys.modules, "pyaudio", module)
    _FakePyAudio.started = _FakePyAudio.fail_opens = 0
    return engine._Audio()


def test_the_sound_system_starts_once_not_every_session(monkeypatch):
    audio = _fake_pyaudio(monkeypatch)
    audio.warm()
    for _ in range(3):
        stream = audio.open()
        assert stream.read(512) == bytes(1024)
        stream.close()
    assert _FakePyAudio.started == 1


def test_a_microphone_that_does_not_open_restarts_the_sound_system_once(monkeypatch):
    # R29: a headset plugged in after the app started is only seen after PortAudio restarts.
    audio = _fake_pyaudio(monkeypatch)
    audio.warm()
    _FakePyAudio.fail_opens = 1
    audio.open().close()
    assert _FakePyAudio.started == 2


def test_no_microphone_at_all_is_an_error_not_a_loop(monkeypatch):
    audio = _fake_pyaudio(monkeypatch)
    _FakePyAudio.fail_opens = 5
    try:
        audio.open()
    except OSError:
        pass
    else:
        raise AssertionError("opening should fail")
    assert _FakePyAudio.started == 2 and _FakePyAudio.fail_opens == 3
