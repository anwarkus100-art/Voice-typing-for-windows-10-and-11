"""Dictation sessions: microphone capture + Google recognition in background threads.

One session = one press of Ctrl+Alt. The capture thread reads the microphone
and uses Segmenter to cut phrases. Each phrase goes to a recognition thread,
which calls Google's free web speech API (``google_speech``: raw PCM over HTTPS)
in order and posts the text. The user keeps talking meanwhile.

The microphone (T1.25): one PortAudio instance (``_AUDIO``) lives as long as the app, so a
session only opens the microphone stream instead of scanning every sound device first. The
stream itself is open only while the user speaks. "listening" is posted when the first audio
really arrives; until then the panel says "চালু হচ্ছে…" and nobody is invited to speak.
A microphone that stops delivering sound (unplugged, the laptop slept) ends the session (T1.36).

Noise (T1.27): one speech model (``_DETECTOR``) tells the capture thread for every 32 ms chunk
whether it is a human voice. It runs on this computer. Without it loudness alone decides.

Events posted (all carry the session id so stale ones can be ignored):
    ("state", sid, "listening" | "hearing")   "listening" first comes with the first audio
    ("level", sid, 0.0–1.0)            microphone level for the animation
    ("text", sid, raw_text)            one recognised phrase
    ("translated", sid, english)       the same, translated (translation on, T1.11)
    ("unclear", sid, noisy)            Google understood nothing in clear speech: "say it again" (T1.19),
                                       or "too much noise" when the room nearly drowns the voice (T1.27)
    ("noisy", sid)                     sound without a breath for a minute: the session ends (T1.27)
    ("capture_end", sid, reason)       "timeout" | "finish" | "cancel" | "error"
    ("error", sid, message)            message is Bangla, shown to the user
    ("done", sid)                      all phrases recognised; session over

For the Settings window (no session):
    ("mics", [names] or None)          the microphones Windows offers; None = could not look now
    ("mic_test", "level", 0.0–1.0, hearing)   while the microphone test runs
    ("mic_test", "end", verdict)       ``mic_test`` verdict, or None if it was stopped or failed
"""

from __future__ import annotations

import itertools
import logging
import queue
import threading
import time
from collections.abc import Callable

import speech_recognition as sr

from . import audio_prep, google_speech, mic_test, translator, winapi
from .segmenter import DISCARD, LIMIT, NOISY, PHRASE, SPEECH, Segmenter, Timing, rms16
from .voice_detect import SileroDetector

log = logging.getLogger(__name__)

SAMPLE_RATE = 16000  # plenty for speech; keeps uploads small
CHUNK = 512  # 32 ms per read
REQUEST_TIMEOUT = 10  # seconds for one Google request
RETRY_WAIT, RETRY_TIMEOUT = 0.5, 6  # a short hiccup of the net: ask once more (T1.28)
TRANSLATE_TIMEOUT = 5  # seconds for one translation; on failure the Bangla is typed
MIC_WAIT = 5.0  # seconds a new session waits for the previous one to close the microphone
LIST_WAIT = 1.0  # seconds the microphone list waits for a session to end; then the known list stays
# How long an open microphone may deliver nothing. PortAudio itself would wait for ever (T1.36, fix log #12).
FIRST_SOUND_SECONDS = 10.0  # a Bluetooth headset may need a few seconds to start
STALL_SECONDS = 3.0  # after that sound comes every 32 ms, also from a silent room
SOUND_POLL = CHUNK / SAMPLE_RATE / 2  # look for new sound twice per chunk (16 ms), only while listening
# A phrase with at least this much speech that Google could not understand was a real word said
# unclearly, not noise: ask the user to say it again and don't make the microphone less sensitive.
UNCLEAR_MIN_VOICED = 0.3

# First line = the short word on the panel; the rest = detail for a Windows notification.
MIC_ERROR = "মাইক নেই\nমাইক্রোফোন পাওয়া যায়নি। Settings → Privacy → Microphone চালু আছে কিনা দেখুন।"
NET_ERROR = "নেট নেই\nইন্টারনেট সংযোগ নেই, বা সার্ভার সাড়া দিচ্ছে না। একটু পরে আবার চেষ্টা করুন।"
MIC_STALLED = "মাইক চুপ\nমাইক থেকে শব্দ আসা বন্ধ হয়ে গেছে। মাইক বা হেডসেট লাগানো আছে কিনা দেখুন, তারপর আবার Ctrl + Alt চাপুন।"
MIC_BUSY = "মাইক ব্যস্ত\nআগের শোনা এখনো বন্ধ হচ্ছে। একটু পরে আবার চেষ্টা করুন।"
TRANSLATE_ERROR = (
    "অনুবাদ হয়নি\nইংরেজিতে অনুবাদ করা গেল না, তাই বাংলাতেই লেখা হলো। নেট দেখুন, অথবা মাইক আইকনের মেনু থেকে অনুবাদ বন্ধ করুন।"
)

_ids = itertools.count(1)
# PortAudio (under PyAudio) is not thread-safe. After Esc the old capture thread may still be closing
# the microphone when a click on the waiting panel starts the next session (fix log #8), so only one
# capture thread may use it at a time.
_MIC_LOCK = threading.Lock()


class MicrophoneStalled(OSError):
    """The microphone was open, but no sound arrives any more."""


class _MicStream:
    """An open microphone stream with the attributes ``_listen`` reads (like speech_recognition's source).

    ``read`` never asks PortAudio for more than is there: its own wait has no end, so an unplugged
    microphone kept the session, Enter and the microphone lock for ever (T1.36, fix log #12).
    """

    SAMPLE_RATE, SAMPLE_WIDTH, CHUNK = SAMPLE_RATE, 2, CHUNK

    def __init__(self, pyaudio_stream) -> None:
        self._stream = pyaudio_stream
        self.stream = self
        self.stopped: Callable[[], bool] = lambda: False  # Esc or Enter: don't wait for more sound
        self._heard = False

    def read(self, size: int) -> bytes:
        """``size`` frames; b"" if ``stopped`` while waiting. Raises MicrophoneStalled if no sound comes any more."""
        try:
            return self._read(size)
        except MicrophoneStalled:
            raise
        except OSError as exc:  # Windows says so itself: unplugged, or its sound service stopped
            raise MicrophoneStalled(f"the microphone is gone: {exc}") from exc

    def _read(self, size: int) -> bytes:
        parts, last_sound = [], time.monotonic()
        while size:
            ready = self._stream.get_read_available()
            if ready > 0:
                parts.append(self._stream.read(min(ready, size), exception_on_overflow=False))
                size -= min(ready, size)
                last_sound, self._heard = time.monotonic(), True
            elif ready < 0:
                raise OSError(f"PortAudio error {ready}")
            elif self.stopped():
                return b""
            elif time.monotonic() - last_sound > (STALL_SECONDS if self._heard else FIRST_SOUND_SECONDS):
                raise MicrophoneStalled("the microphone delivers no sound")
            else:
                time.sleep(SOUND_POLL)
        return b"".join(parts)

    def close(self) -> None:
        try:
            if not self._stream.is_stopped():
                self._stream.stop_stream()
        finally:
            self._stream.close()


class _Detector:
    """The speech model for the app's life (T1.27). Loading takes a moment, so it happens in the
    background soon after start-up; a session that starts earlier does without it."""

    def __init__(self) -> None:
        self._model: SileroDetector | None = None

    def load(self) -> None:
        if self._model is None:
            try:
                self._model = SileroDetector(SAMPLE_RATE)
            except Exception:  # package missing, blocked by an antivirus…: loudness still works
                log.exception("no voice detector; loudness alone decides what is speech")

    def listener(self) -> Callable[[bytes], float | None]:
        """A function for one session: chunk → chance (0–1) of a voice, or None (then loudness decides)."""
        model = self._model
        if model is not None:
            try:
                model.reset()
            except Exception:
                log.exception("the voice detector could not be reset")
                model = None

        def voice(chunk: bytes) -> float | None:
            nonlocal model
            if model is None:
                return None
            try:
                return model.voice(chunk)
            except Exception:  # never lose the session over it
                log.exception("the voice detector failed; loudness decides from here on")
                model = None
                return None

        return voice


_DETECTOR = _Detector()


class _Audio:
    """One PortAudio (PyAudio) instance for the app's life (T1.25, ADR-017).

    ``speech_recognition.Microphone`` started PortAudio twice per session (each start scans every
    sound device), so words said right after Ctrl + Alt were lost. Now it starts once; a session
    only opens the stream. Every call must hold ``_MIC_LOCK`` (PortAudio is not thread-safe, fix
    log #8). If opening fails (a headset was unplugged, no microphone yet), PortAudio is started
    again once and the open retried, so a newly plugged microphone is found (risk R29). It also starts
    again when Windows has other microphones than before: its list of them never changes by itself (T1.37).
    """

    def __init__(self) -> None:
        self._pa = None
        self._known: tuple[int, int] | None = None  # the microphones when it started

    def _start(self):
        now = winapi.microphones_now()
        if self._pa is not None and now != self._known:
            log.info("the microphones changed (%s, was %s); restarting the sound system", now, self._known)
            self.reset()
        if self._pa is None:
            self._known = now
            import pyaudio  # imported here: the pure tests run without it

            began = time.perf_counter()
            self._pa = pyaudio.PyAudio()
            log.info("sound system ready in %.0f ms", (time.perf_counter() - began) * 1000)
        return self._pa

    def warm(self) -> None:
        """Start PortAudio ahead of the first Ctrl + Alt (called once, soon after the app starts)."""
        self._start()

    def microphones(self) -> dict[str, int]:
        """Name → device index of every microphone of Windows' normal sound system."""
        pa = self._start()
        host = pa.get_default_host_api_info()
        found: dict[str, int] = {}
        for i in range(host["deviceCount"]):
            info = pa.get_device_info_by_host_api_device_index(host["index"], i)
            name = str(info["name"]).strip()
            if info["maxInputChannels"] > 0 and name and name not in found:
                found[name] = info["index"]
        return found

    def _device(self, name: str) -> dict[str, int]:
        """The microphone chosen in Settings; Windows' own choice if none, or if it is unplugged now."""
        if not name:
            return {}
        try:
            index = self.microphones().get(name)
        except Exception:
            log.exception("could not list the microphones")
            index = None
        if index is None:
            log.info("the chosen microphone is not connected; using Windows' default")
            return {}
        return {"input_device_index": index}

    def open(self, name: str = "") -> _MicStream:
        import pyaudio

        for attempt in (1, 2):
            pa = self._start()
            try:
                stream = pa.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=SAMPLE_RATE,
                    input=True,
                    frames_per_buffer=CHUNK,
                    **self._device(name),
                )
                return _MicStream(stream)
            except Exception:
                self.reset()
                if attempt == 2:
                    raise
                log.info("microphone did not open; restarting the sound system once")
        raise AssertionError("unreachable")

    def reset(self) -> None:
        """Forget PortAudio; the next open starts it afresh (sees plugged or unplugged devices)."""
        pa, self._pa = self._pa, None
        if pa is not None:
            try:
                pa.terminate()
            except Exception:
                log.exception("could not stop the sound system")


_AUDIO = _Audio()


def warm_up() -> None:
    """Start the sound system and the voice detector in the background, ahead of the first Ctrl + Alt."""

    def run() -> None:
        _DETECTOR.load()
        if not _MIC_LOCK.acquire(timeout=MIC_WAIT):
            return  # a session is using the microphone: it starts PortAudio itself
        try:
            _AUDIO.warm()
        except Exception:
            log.exception("could not start the sound system (the first session will try again)")
        finally:
            _MIC_LOCK.release()

    threading.Thread(target=run, name="warm-up", daemon=True).start()


class Phrase(sr.AudioData):
    """One phrase of microphone audio, how many seconds of it were speech, and how loud the room was."""

    def __init__(
        self, frame_data: bytes, sample_rate: int, sample_width: int, voiced_seconds: float, noisy: bool = False
    ) -> None:
        super().__init__(frame_data, sample_rate, sample_width)
        self.voiced_seconds = voiced_seconds
        self.noisy = noisy


def prepared(audio: sr.AudioData) -> sr.AudioData:
    """The audio Google gets: a quiet phrase raised, a very short one padded with silence (T1.19)."""
    if audio.sample_width != 2:
        return audio
    return sr.AudioData(audio_prep.prepare(audio.frame_data, audio.sample_rate), audio.sample_rate, 2)


def _worth_a_retry(exc: Exception) -> bool:
    """A hiccup of the net or of Google's server, yes; a refusal (HTTP 4xx) would only be refused again."""
    cause = exc.__cause__ or exc.__context__
    code = getattr(cause, "code", None)
    return not (isinstance(code, int) and 400 <= code < 500)


class Session:
    def __init__(self, language: str, timing: Timing, translate: bool = False, microphone: str = "") -> None:
        self.id = next(_ids)
        self.language = language
        self.timing = timing
        self.microphone = microphone  # the name chosen in Settings; "" = Windows' default
        self.translate = translate  # Bangla → English (T1.11)
        self.translate_failed = False  # tell the user once per session, not for every phrase
        self.stop_mode: str | None = None  # None while running, else "finish" / "cancel"
        self.cancelled = threading.Event()
        self.capturing = True
        self.noise_hits = 0  # phrases Google could not understand (likely noise)
        self.started_at = time.perf_counter()  # Ctrl + Alt: the microphone's start-up time is logged


class VoiceEngine:
    def __init__(self, post: Callable[[tuple], None]) -> None:
        self._post = post
        self.session: Session | None = None
        self._test_stop: threading.Event | None = None  # set to end a running microphone test

    def start(self, language: str, timing: Timing, translate: bool = False, microphone: str = "") -> Session:
        self.stop_test()  # the user speaks now: the test gives the microphone back
        session = Session(language, timing, translate, microphone)
        self.session = session
        audio_q: queue.Queue[sr.AudioData | None] = queue.Queue()
        threading.Thread(target=self._recognise, args=(session, audio_q), name="recognise", daemon=True).start()
        threading.Thread(target=self._capture, args=(session, audio_q), name="capture", daemon=True).start()
        return session

    def finish(self) -> None:
        """Stop listening; what was already said still gets typed (Enter)."""
        if self.session and self.session.stop_mode is None:
            self.session.stop_mode = "finish"

    def cancel(self) -> None:
        """Stop and throw away anything not typed yet (Esc)."""
        if self.session:
            self.session.stop_mode = "cancel"
            self.session.cancelled.set()

    # ------------------------------------------------------------ Settings: which microphone, how well it hears
    def list_microphones(self, fresh: bool = False) -> None:
        """Post ("mics", names). ``fresh`` starts the sound system again, so a headset plugged in just now is
        in the list: only when the user wants to change the microphone, not whenever Settings opens (T1.37)."""

        def run() -> None:
            names: list[str] | None = None
            if _MIC_LOCK.acquire(timeout=LIST_WAIT):
                try:
                    if fresh:
                        _AUDIO.reset()
                    names = list(_AUDIO.microphones())
                except Exception:
                    log.exception("could not list the microphones")
                finally:
                    _MIC_LOCK.release()
            self._post(("mics", names))

        threading.Thread(target=run, name="list-mics", daemon=True).start()

    def test_microphone(self, microphone: str = "") -> None:
        """Listen for a few seconds and post how well the voice is heard. Nothing is kept or sent."""
        self.stop_test()
        stop = self._test_stop = threading.Event()

        def run() -> None:
            verdict = None
            locked = _MIC_LOCK.acquire(timeout=MIC_WAIT)
            try:
                if locked and not stop.is_set():
                    source = _AUDIO.open(microphone)
                    source.stopped = stop.is_set
                    try:
                        verdict = self._run_test(source, stop)
                    finally:
                        source.close()
            except Exception:
                log.exception("microphone test failed")
                verdict = mic_test.SILENT
            finally:
                if locked:
                    _MIC_LOCK.release()
                self._post(("mic_test", "end", None if stop.is_set() else verdict))

        threading.Thread(target=run, name="mic-test", daemon=True).start()

    def _run_test(self, source, stop: threading.Event) -> str | None:
        test = mic_test.MicTest(CHUNK / source.SAMPLE_RATE)
        clean, voice = audio_prep.HighPass(source.SAMPLE_RATE), _DETECTOR.listener()
        for i in range(round(mic_test.SECONDS * source.SAMPLE_RATE / CHUNK)):
            if stop.is_set():
                return None
            data = source.stream.read(CHUNK)
            if not data:  # stopped while waiting for sound
                return None
            data = clean.process(data)
            level = rms16(data)
            test.feed(level, voice(data))
            if i % 3 == 0:
                self._post(("mic_test", "level", test.meter(level), test.hearing))
        return test.verdict()

    def stop_test(self) -> None:
        if self._test_stop is not None:
            self._test_stop.set()

    # ------------------------------------------------------------ threads
    def _capture(self, session: Session, audio_q: queue.Queue[sr.AudioData | None]) -> None:
        reason = "error"
        locked = _MIC_LOCK.acquire(timeout=MIC_WAIT)
        try:
            if not locked:
                raise TimeoutError("the previous session did not close the microphone")
            if session.stop_mode is not None:  # cancelled or finished while waiting: don't open the mic
                reason = session.stop_mode
                return
            source = _AUDIO.open(session.microphone)
            source.stopped = lambda: session.stop_mode is not None
            stalled = False
            try:
                reason = self._listen(session, source, audio_q)
            except MicrophoneStalled as exc:
                stalled = True
                log.warning("%s (%.1f s after Ctrl + Alt)", exc, time.perf_counter() - session.started_at)
                self._post(("error", session.id, MIC_STALLED))
            finally:
                try:
                    source.close()
                except Exception:  # a device that vanished mid-session: start PortAudio afresh next time
                    log.exception("could not close the microphone")
                    stalled = True
                if stalled:
                    _AUDIO.reset()
        except Exception:  # no PyAudio, no microphone, device busy…
            log.exception("microphone capture failed")
            reason = "error"
            self._post(("error", session.id, MIC_ERROR if locked else MIC_BUSY))
        finally:
            if locked:
                _MIC_LOCK.release()
            session.capturing = False
            audio_q.put(None)
            self._post(("capture_end", session.id, reason))

    def _listen(self, session: Session, source, audio_q: queue.Queue[sr.AudioData | None]) -> str:
        """Read the microphone until the session ends; return why it ended."""
        rate, width = source.SAMPLE_RATE, source.SAMPLE_WIDTH
        seg = Segmenter(CHUNK / rate, session.timing)
        # Hum, rumble and DC offset below the voice are removed before anything else (T1.19).
        clean = audio_prep.HighPass(rate)
        voice = _DETECTOR.listener()
        heard = False  # "শুনছি…" only once the microphone really delivers sound (T1.25)
        level_tick = 0
        while True:
            if session.stop_mode == "cancel":
                return "cancel"
            if session.stop_mode == "finish":
                self._send_tail(seg, source, audio_q)
                return "finish"
            try:
                data = source.stream.read(source.CHUNK)
            except MicrophoneStalled:
                self._send_tail(seg, source, audio_q)  # what was already said still gets typed
                raise
            if not data:  # Esc or Enter while waiting for sound
                continue
            data = clean.process(data)
            if not heard:
                heard = True
                self._post(("state", session.id, "listening"))
                log.info("mic open in %.0f ms after Ctrl + Alt", (time.perf_counter() - session.started_at) * 1000)
            level = rms16(data)
            if session.noise_hits:
                session.noise_hits -= 1
                seg.noise_heard()
            for event in seg.feed(data, level, voice(data)):
                if event[0] == SPEECH:
                    self._post(("state", session.id, "hearing"))
                elif event[0] == PHRASE:
                    audio_q.put(Phrase(event[1], rate, width, event[2], seg.gate.noisy()))
                    self._post(("state", session.id, "listening"))
                elif event[0] == DISCARD:  # a click or cough: back from "hearing" to "listening"
                    self._post(("state", session.id, "listening"))
                elif event[0] == NOISY:
                    log.info("sound without a breath for a minute: ending the session")
                    self._post(("noisy", session.id))
                elif event[0] == LIMIT:
                    log.info("the session reached its time limit")
            level_tick += 1
            if level_tick % 3 == 0:
                self._post(("level", session.id, min(1.0, level / 3000.0)))
            if seg.finished:
                return "timeout"

    @staticmethod
    def _send_tail(seg: Segmenter, source, audio_q: queue.Queue[sr.AudioData | None]) -> None:
        """The phrase that was still being said goes to Google too."""
        tail = seg.flush()
        if tail:
            noisy = seg.gate.noisy()
            audio_q.put(Phrase(tail, source.SAMPLE_RATE, source.SAMPLE_WIDTH, seg.last_voiced_seconds, noisy))

    def _recognise(self, session: Session, audio_q: queue.Queue[sr.AudioData | None]) -> None:
        failed = False
        try:
            while True:
                audio = audio_q.get()
                if audio is None:
                    break
                if session.cancelled.is_set() or failed:
                    continue
                try:
                    text = self._ask_google(session, prepared(audio))
                except sr.UnknownValueError:
                    if getattr(audio, "voiced_seconds", 0.0) >= UNCLEAR_MIN_VOICED:
                        if not session.cancelled.is_set():
                            self._post(("unclear", session.id, getattr(audio, "noisy", False)))
                    else:  # a short burst nobody could understand: probably noise
                        session.noise_hits += 1
                    continue
                except Exception as exc:  # RequestError, OSError, IncompleteRead, bad JSON…
                    # Any failure must end the session cleanly; an escaped exception would
                    # kill this thread before "done" and leave Enter swallowed (fix log #5).
                    log.warning("recognition request failed: %s: %s", type(exc).__name__, exc)
                    failed = True
                    self._post(("error", session.id, NET_ERROR))
                    if session.stop_mode is None:
                        session.stop_mode = "finish"
                    continue
                if text and not session.cancelled.is_set():
                    self._post(self._final_text(session, text))
        finally:
            self._post(("done", session.id))

    def _ask_google(self, session: Session, audio: sr.AudioData) -> str:
        """Google's text for one phrase. A net hiccup is tried once more: speech must not be lost to it (T1.28)."""
        try:
            return google_speech.recognize(audio, session.language, REQUEST_TIMEOUT)
        except sr.UnknownValueError:
            raise  # an answer: nothing understood
        except Exception as exc:
            if not _worth_a_retry(exc) or session.cancelled.wait(RETRY_WAIT):
                raise
            log.info("recognition request failed (%s: %s); asking once more", type(exc).__name__, exc)
        return google_speech.recognize(audio, session.language, RETRY_TIMEOUT)

    def _final_text(self, session: Session, text: str) -> tuple:
        """The event for one phrase: English if translation is on and works, else the Bangla."""
        if session.translate:
            try:
                return ("translated", session.id, translator.translate_phrase(text, TRANSLATE_TIMEOUT))
            except Exception as exc:  # TranslationError, or anything odd: never lose what was said
                log.warning("translation failed: %s: %s", type(exc).__name__, exc)
                if not session.translate_failed:
                    session.translate_failed = True
                    self._post(("error", session.id, TRANSLATE_ERROR))
        return ("text", session.id, text)
