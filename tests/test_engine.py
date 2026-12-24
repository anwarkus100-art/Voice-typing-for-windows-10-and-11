"""Recognition thread must always finish a session ("done"), whatever Google returns."""

import http.client
import math
import queue
import threading
import time
import urllib.error
from array import array

import pytest
import speech_recognition as sr

from bangla_voice import audio_prep, engine
from bangla_voice.segmenter import Timing


@pytest.fixture(autouse=True)
def _short_retry_wait(monkeypatch):
    monkeypatch.setattr(engine, "RETRY_WAIT", 0.01)  # half a second for real; the tests need not wait


def _run_recognise(monkeypatch, outcomes, cancel=False):
    """Run VoiceEngine._recognise synchronously; each outcome is a text or an exception."""
    calls = iter(outcomes)

    def fake_recognize(audio, language, timeout):
        assert language == "bn-BD" and timeout in (engine.REQUEST_TIMEOUT, engine.RETRY_TIMEOUT)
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
    posted, session = _run_recognise(
        monkeypatch, [sr.RequestError("offline"), sr.RequestError("still offline"), "skipped"]
    )
    assert posted == [("error", session.id, engine.NET_ERROR), ("done", session.id)]
    assert session.stop_mode == "finish"


def test_unexpected_error_still_finishes_session(monkeypatch):
    # Bug found in review (fix log 2026-11-27 #5): a truncated or garbled Google response
    # raised an exception the thread did not catch, so "done" never came and the panel
    # stayed on "লিখছি…" with Enter swallowed system-wide.
    for exc in (ValueError("bad json"), http.client.IncompleteRead(b"")):
        posted, session = _run_recognise(monkeypatch, [exc, exc, "later"])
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

    def __init__(self, name=""):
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
    assert ("unclear", session.id, False) in posted
    # It was speech, not noise: the microphone must not get less sensitive.
    assert session.noise_hits == 0


def test_a_short_burst_google_did_not_understand_is_noise(monkeypatch):
    posted, session, _ = _recognise_phrases(monkeypatch, [_phrase(1.0, voiced=0.15)], sr.UnknownValueError())
    assert not [e for e in posted if e[0] == "unclear"]
    assert session.noise_hits == 1


def test_no_say_it_again_after_esc(monkeypatch):
    posted, session, seen = _recognise_phrases(
        monkeypatch, [_phrase(1.0, voiced=0.5)], sr.UnknownValueError(), cancel=True
    )
    assert not seen and not [e for e in posted if e[0] == "unclear"]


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
    """PyAudio's stream: ``ready`` frames can be read now; asking for more would block for ever (fix log #12)."""

    def __init__(self, ready=(10**9,)):
        self.ready, self.closed = list(ready), False

    def get_read_available(self):
        return self.ready[0] if self.ready else 0

    def read(self, size, exception_on_overflow=True):
        assert exception_on_overflow is False  # a busy laptop must not end the session with an overflow
        assert size <= self.get_read_available(), "this read would never return"
        self.ready[0] -= size
        if not self.ready[0]:
            self.ready.pop(0)
        return bytes(2 * size)

    def is_stopped(self):
        return False

    def stop_stream(self):
        pass

    def close(self):
        self.closed = True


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


# ---------- T1.28: a hiccup of the net must not lose what was said ----------
def _http_error(code):
    """What speech_recognition raises for an HTTP error: a RequestError with the HTTPError behind it."""
    try:
        try:
            raise urllib.error.HTTPError("https://www.google.com", code, "x", None, None)
        except urllib.error.HTTPError as e:
            raise sr.RequestError(f"recognition request failed: {e.reason}")  # noqa: B904 (as the library does)
    except sr.RequestError as exc:
        return exc


def _recognise_with_net(monkeypatch, outcomes, on_call=lambda session: None):
    calls = []
    outcomes = iter(outcomes)

    def fake_recognize(audio, language, timeout):
        calls.append(timeout)
        on_call(session)
        result = next(outcomes)
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr(engine.google_speech, "recognize", fake_recognize)
    monkeypatch.setattr(engine, "RETRY_WAIT", 0.01)
    posted = []
    session = engine.Session("bn-BD", Timing())
    audio_q = queue.Queue()
    audio_q.put(_phrase(1.0, voiced=0.8))
    audio_q.put(None)
    engine.VoiceEngine(posted.append)._recognise(session, audio_q)
    return posted, session, calls


def test_a_short_net_problem_is_tried_once_more(monkeypatch):
    for problem in (TimeoutError("slow"), sr.RequestError("recognition connection failed"), _http_error(503)):
        posted, session, calls = _recognise_with_net(monkeypatch, [problem, "আমি ভাত খাই"])
        assert posted == [("text", session.id, "আমি ভাত খাই"), ("done", session.id)]
        assert calls == [engine.REQUEST_TIMEOUT, engine.RETRY_TIMEOUT]


def test_no_net_at_all_tells_the_user_after_the_second_try(monkeypatch):
    posted, session, calls = _recognise_with_net(monkeypatch, [OSError("offline"), OSError("offline"), "never"])
    assert posted == [("error", session.id, engine.NET_ERROR), ("done", session.id)]
    assert len(calls) == 2


def test_a_refusal_is_not_asked_again(monkeypatch):
    for code in (400, 403, 429):
        posted, session, calls = _recognise_with_net(monkeypatch, [_http_error(code), "never"])
        assert len(calls) == 1 and ("error", session.id, engine.NET_ERROR) in posted


def test_not_understood_is_an_answer_not_a_net_problem(monkeypatch):
    posted, session, calls = _recognise_with_net(monkeypatch, [sr.UnknownValueError(), "never"])
    assert len(calls) == 1 and ("unclear", session.id, False) in posted


def test_esc_while_waiting_to_try_again_asks_nothing_more(monkeypatch):
    posted, session, calls = _recognise_with_net(
        monkeypatch, [TimeoutError("slow"), "never"], on_call=lambda session: session.cancelled.set()
    )
    assert len(calls) == 1 and not [e for e in posted if e[0] == "text"]
    assert posted[-1] == ("done", session.id)


# ---------- T1.27: the speech model in the engine ----------
class _FakeModel:
    """A speech model that calls everything louder than 2000 a voice; can break after some chunks."""

    def __init__(self, works_for=10**9, voice=0.95):
        self.resets, self.left, self.value = 0, works_for, voice

    def reset(self):
        self.resets += 1

    def voice(self, chunk):
        self.left -= 1
        if self.left < 0:
            raise ValueError("broken model")
        return self.value if max(array("h", chunk)) > 2000 else 0.02


def _listen_with(monkeypatch, model, script, timing=None):
    monkeypatch.setattr(engine._DETECTOR, "_model", model)
    posted, audio_q = [], queue.Queue()
    session = engine.Session("bn-BD", timing or Timing(initial_timeout=3.0))
    reason = engine.VoiceEngine(posted.append)._listen(session, _ScriptedSource(script), audio_q)
    return reason, posted, list(audio_q.queue), session


def test_the_model_decides_what_is_speech(monkeypatch):
    loud = [(0.5, 0), (1.0, 6000), (1.0, 0)]
    model = _FakeModel()
    _, _, phrases, _ = _listen_with(monkeypatch, model, loud)
    assert len(phrases) == 1 and phrases[0].voiced_seconds > 0.8 and model.resets == 1
    # The same loud sound, but the model says it is no voice (typing): nothing goes to Google.
    _, posted, phrases, _ = _listen_with(monkeypatch, _FakeModel(voice=0.05), loud)
    assert not phrases and "hearing" not in [e[2] for e in posted if e[0] == "state"]


def test_without_the_model_or_when_it_breaks_loudness_decides(monkeypatch):
    for model in (None, _FakeModel(works_for=0), _FakeModel(works_for=20)):
        _, posted, phrases, session = _listen_with(monkeypatch, model, [(0.5, 0), (1.0, 6000), (1.0, 0)])
        assert len(phrases) == 1, model
        assert not [e for e in posted if e[0] == "error"]


def test_a_missing_model_package_never_stops_the_app(monkeypatch):
    def missing(rate):
        raise ImportError("no silero_vad_lite")

    monkeypatch.setattr(engine, "SileroDetector", missing)
    detector = engine._Detector()
    detector.load()
    assert detector.listener()(bytes(1024)) is None


def test_a_crowd_tells_the_panel_and_types_what_was_said(monkeypatch):
    timing = Timing(breathless_limit=5.0, max_phrase_seconds=2.0)
    reason, posted, phrases, session = _listen_with(monkeypatch, _FakeModel(), [(0.3, 0), (30.0, 6000)], timing)
    assert reason == "timeout" and ("noisy", session.id) in posted
    assert len(phrases) >= 2


# ---------- T1.27 step 4: choosing and testing the microphone ----------
class _ManyMics(_FakePyAudio):
    names = [("Microsoft Sound Mapper - Input", 2), ("Speakers", 0), ("Headset (USB)", 1), ("মাইক্রোফোন", 1)]
    opened = []

    def get_default_host_api_info(self):
        return {"index": 0, "deviceCount": len(self.names)}

    def get_device_info_by_host_api_device_index(self, host, i):
        return {"index": 10 + i, "name": self.names[i][0], "maxInputChannels": self.names[i][1]}

    def open(self, **kwargs):
        _ManyMics.opened.append(kwargs.pop("input_device_index", None))
        return super().open(**kwargs)


def test_the_chosen_microphone_is_opened_and_an_unplugged_one_is_replaced(monkeypatch):
    audio = _fake_pyaudio(monkeypatch)
    monkeypatch.setattr(__import__("pyaudio"), "PyAudio", _ManyMics)
    _ManyMics.opened.clear()
    assert list(audio.microphones()) == ["Microsoft Sound Mapper - Input", "Headset (USB)", "মাইক্রোফোন"]
    for name in ("", "Headset (USB)", "মাইক্রোফোন", "gone"):
        audio.open(name).close()
    assert _ManyMics.opened == [None, 12, 13, None]


def _wait_for(events, kind, seconds=5):
    seen = []
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            seen.append(events.get(timeout=0.2))
        except queue.Empty:
            continue
        if seen[-1][:2] == kind:
            return seen
    raise AssertionError(f"{kind} never came: {seen}")


def test_the_microphone_test_reports_a_level_and_a_verdict(monkeypatch):
    monkeypatch.setattr(engine._DETECTOR, "_model", _FakeModel())
    monkeypatch.setattr(engine._AUDIO, "open", lambda name="": _TestSource([(1.0, 0), (3.0, 6000)]))
    events = queue.Queue()
    engine.VoiceEngine(events.put).test_microphone()
    seen = _wait_for(events, ("mic_test", "end"))
    assert seen[-1][2] == "good"
    levels = [e for e in seen if e[1] == "level"]
    assert any(e[2] > 0.5 and e[3] for e in levels) and not levels[0][3]


def test_speaking_stops_a_running_microphone_test(monkeypatch):
    monkeypatch.setattr(engine._AUDIO, "open", _FakeMic)
    _FakeMic.active = _FakeMic.peak = 0
    events = queue.Queue()
    eng = engine.VoiceEngine(events.put)
    eng.test_microphone()
    time.sleep(0.05)
    session = eng.start("bn-BD", Timing())
    seen = _wait_for(events, ("mic_test", "end"))
    assert seen[-1][2] is None  # stopped: no verdict about the microphone
    _wait_for(events, ("state", session.id))
    eng.cancel()
    _wait_for(events, ("done", session.id))
    assert _FakeMic.peak == 1  # never both at once (fix log #8)


class _TestSource(_ScriptedSource):
    def close(self):
        pass


# ---------- T1.36: a microphone that stops delivering sound (fix log #12) ----------
@pytest.fixture
def _impatient(monkeypatch):
    monkeypatch.setattr(engine, "FIRST_SOUND_SECONDS", 0.4)  # 10 s and 3 s for real
    monkeypatch.setattr(engine, "STALL_SECONDS", 0.15)


def _stalling_mic(monkeypatch, ready):
    streams = []

    def open_it(name=""):
        streams.append(_FakePyStream(ready))
        return engine._MicStream(streams[-1])

    monkeypatch.setattr(engine._AUDIO, "open", open_it)
    return streams


def test_a_chunk_is_put_together_from_whatever_windows_has_ready():
    # Never ask PortAudio for more than it has: its own wait has no end.
    stream = _FakePyStream([200, 200, 112, 512])
    mic = engine._MicStream(stream)
    assert mic.read(512) == bytes(1024) and mic.read(512) == bytes(1024)
    assert stream.ready == []


def test_a_microphone_that_goes_silent_ends_the_session_and_is_closed(monkeypatch, _impatient):
    # Unplugged, or the laptop slept: PortAudio waits for ever. The panel said "শুনছি…" for ever, Enter
    # did nothing, and every later session said "মাইক ব্যস্ত" until the app was restarted.
    streams = _stalling_mic(monkeypatch, [512] * 20)
    events = queue.Queue()
    eng = engine.VoiceEngine(events.put)
    session = eng.start("bn-BD", Timing())
    seen = _wait_for(events, ("done", session.id))
    assert ("error", session.id, engine.MIC_STALLED) in seen
    assert ("capture_end", session.id, "error") in seen
    assert streams[0].closed and not engine._MIC_LOCK.locked() and engine._AUDIO._pa is None
    second = eng.start("bn-BD", Timing())  # the next one has the microphone at once
    seen = _wait_for(events, ("state", second.id))
    assert not [e for e in seen if e[0] == "error"]
    eng.cancel()
    _wait_for(events, ("done", second.id))


def test_words_said_before_the_microphone_went_silent_are_not_lost(monkeypatch, _impatient):
    heard = []
    monkeypatch.setattr(engine.google_speech, "recognize", lambda audio, *_: heard.append(audio) or "আমি")
    monkeypatch.setattr(engine._DETECTOR, "_model", None)

    class Talking(_ScriptedSource):
        def read(self, size):
            if not self.chunks:
                raise engine.MicrophoneStalled("no sound")
            return super().read(size)

        def close(self):
            pass

    monkeypatch.setattr(engine._AUDIO, "open", lambda name="": Talking([(0.5, 0), (1.0, 6000)]))
    events = queue.Queue()
    session = engine.VoiceEngine(events.put).start("bn-BD", Timing())
    seen = _wait_for(events, ("done", session.id))
    assert len(heard) == 1 and ("text", session.id, "আমি") in seen


@pytest.mark.parametrize("where", ["get_read_available", "read"])
def test_a_microphone_that_vanishes_with_an_error_is_the_same_as_a_silent_one(monkeypatch, where):
    # Measured on Windows (mic-test.yml): when the sound service stops, PortAudio answers "Unanticipated host error".
    # The words already said were lost, and the user was told to look at the privacy settings.
    def gone(*_args, **_kwargs):
        raise OSError(-9999, "Unanticipated host error")

    stream = _FakePyStream([512] * 3)
    mic = engine._MicStream(stream)
    mic.read(512)
    setattr(stream, where, gone)
    with pytest.raises(engine.MicrophoneStalled):  # then the tail is typed and MIC_STALLED shown, as above
        mic.read(512)


def test_a_slow_microphone_gets_longer_for_its_first_sound(monkeypatch, _impatient):
    # A Bluetooth headset may need a few seconds to start; that is not a microphone that went silent.
    stream = _FakePyStream([512] * 3)
    mic, began = engine._MicStream(stream), time.monotonic()
    real = stream.get_read_available
    stream.get_read_available = lambda: 0 if time.monotonic() - began < 0.25 else real()
    assert mic.read(512) == bytes(1024)
    mic.read(512), mic.read(512)
    began_waiting = time.monotonic()
    with pytest.raises(engine.MicrophoneStalled):
        mic.read(512)
    assert time.monotonic() - began_waiting < 0.35  # after the first sound it is noticed sooner


def test_esc_and_enter_work_at_once_while_the_microphone_is_silent(monkeypatch):
    # With the real, long limits: the session must not wait for them.
    for stop, reason in (("cancel", "cancel"), ("finish", "finish")):
        streams = _stalling_mic(monkeypatch, [])
        events = queue.Queue()
        eng = engine.VoiceEngine(events.put)
        session = eng.start("bn-BD", Timing())
        time.sleep(0.05)
        began = time.monotonic()
        getattr(eng, stop)()
        seen = _wait_for(events, ("done", session.id))
        assert time.monotonic() - began < 1, "waited for the microphone"
        assert ("capture_end", session.id, reason) in seen and streams[0].closed


def test_the_microphone_test_ends_when_no_sound_comes(monkeypatch, _impatient):
    streams = _stalling_mic(monkeypatch, [512] * 5)
    events = queue.Queue()
    engine.VoiceEngine(events.put).test_microphone()
    seen = _wait_for(events, ("mic_test", "end"))
    assert seen[-1][2] == engine.mic_test.SILENT and streams[0].closed
    assert not engine._MIC_LOCK.locked()


# ---------- T1.37: Settings does not restart the sound system ----------
def test_opening_settings_does_not_restart_the_sound_system(monkeypatch):
    audio = _fake_pyaudio(monkeypatch)
    monkeypatch.setattr(__import__("pyaudio"), "PyAudio", _ManyMics)
    monkeypatch.setattr(engine, "_AUDIO", audio)
    events = queue.Queue()
    eng = engine.VoiceEngine(events.put)
    audio.warm()
    for fresh, starts in ((False, 1), (False, 1), (True, 2)):  # only "বদলান" looks for new microphones
        eng.list_microphones(fresh)
        assert "Headset (USB)" in events.get(timeout=5)[1]
        assert _FakePyAudio.started == starts, fresh


def test_the_microphone_list_is_kept_when_the_microphone_is_in_use(monkeypatch):
    monkeypatch.setattr(engine, "LIST_WAIT", 0.05)
    events = queue.Queue()
    with engine._MIC_LOCK:  # a session is running
        engine.VoiceEngine(events.put).list_microphones(True)
        assert events.get(timeout=5) == ("mics", None)  # None = no news, not "there are no microphones"


def test_a_microphone_plugged_in_meanwhile_is_noticed(monkeypatch):
    # PortAudio's list is from when it started: a new headset shifts the numbers in it, so the wrong microphone
    # could open. Settings no longer starts it afresh, so every session looks whether anything changed.
    audio = _fake_pyaudio(monkeypatch)
    now = [(1, 0)]
    monkeypatch.setattr(engine.winapi, "microphones_now", lambda: now[0])
    for change, starts in (((1, 0), 1), ((1, 0), 1), ((2, 0), 2), ((2, 1), 3), ((2, 1), 3)):
        now[0] = change  # how many there are, and which one Windows uses
        audio.open().close()
        assert _FakePyAudio.started == starts, change
