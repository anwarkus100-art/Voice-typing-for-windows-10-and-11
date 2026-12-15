"""Dictation sessions: microphone capture + Google recognition in background threads.

One session = one press of Ctrl+Alt. The capture thread reads the microphone
and uses Segmenter to cut phrases. Each phrase goes to a recognition thread,
which calls Google's free web speech API (``google_speech``: raw PCM over HTTPS)
in order and posts the text. The user keeps talking meanwhile.

The microphone (T1.25): one PortAudio instance (``_AUDIO``) lives as long as the app, so a
session only opens the microphone stream instead of scanning every sound device first. The
stream itself is open only while the user speaks. "listening" is posted when the first audio
really arrives; until then the panel says "চালু হচ্ছে…" and nobody is invited to speak.

Events posted (all carry the session id so stale ones can be ignored):
    ("state", sid, "listening" | "hearing")   "listening" first comes with the first audio
    ("level", sid, 0.0–1.0)            microphone level for the animation
    ("text", sid, raw_text)            one recognised phrase
    ("translated", sid, english)       the same, translated (translation on, T1.11)
    ("unclear", sid)                   Google understood nothing in clear speech: "say it again" (T1.19)
    ("capture_end", sid, reason)       "timeout" | "finish" | "cancel" | "error"
    ("error", sid, message)            message is Bangla, shown to the user
    ("done", sid)                      all phrases recognised; session over
"""

from __future__ import annotations

import itertools
import logging
import queue
import threading
import time
from collections.abc import Callable

import speech_recognition as sr

from . import audio_prep, google_speech, translator
from .segmenter import DISCARD, PHRASE, SPEECH, Segmenter, Timing, rms16

log = logging.getLogger(__name__)

SAMPLE_RATE = 16000  # plenty for speech; keeps uploads small
CHUNK = 512  # 32 ms per read
REQUEST_TIMEOUT = 10  # seconds for one Google request
TRANSLATE_TIMEOUT = 5  # seconds for one translation; on failure the Bangla is typed
MIC_WAIT = 5.0  # seconds a new session waits for the previous one to close the microphone
# A phrase with at least this much speech that Google could not understand was a real word said
# unclearly, not noise: ask the user to say it again and don't make the microphone less sensitive.
UNCLEAR_MIN_VOICED = 0.3

# First line = the short word on the panel; the rest = detail for a Windows notification.
MIC_ERROR = "মাইক নেই\nমাইক্রোফোন পাওয়া যায়নি। Settings → Privacy → Microphone চালু আছে কিনা দেখুন।"
NET_ERROR = "নেট নেই\nইন্টারনেট সংযোগ নেই, বা Google সাড়া দিচ্ছে না। একটু পরে আবার চেষ্টা করুন।"
MIC_BUSY = "মাইক ব্যস্ত\nআগের শোনা এখনো বন্ধ হচ্ছে। একটু পরে আবার চেষ্টা করুন।"
TRANSLATE_ERROR = (
    "অনুবাদ হয়নি\nইংরেজিতে অনুবাদ করা গেল না, তাই বাংলাতেই লেখা হলো। নেট দেখুন, অথবা মাইক আইকনের মেনু থেকে অনুবাদ বন্ধ করুন।"
)

_ids = itertools.count(1)
# PortAudio (under PyAudio) is not thread-safe. After Esc the old capture thread may still be closing
# the microphone when a click on the waiting panel starts the next session (fix log #8), so only one
# capture thread may use it at a time.
_MIC_LOCK = threading.Lock()


class _MicStream:
    """An open microphone stream with the attributes ``_listen`` reads (like speech_recognition's source)."""

    SAMPLE_RATE, SAMPLE_WIDTH, CHUNK = SAMPLE_RATE, 2, CHUNK

    def __init__(self, pyaudio_stream) -> None:
        self._stream = pyaudio_stream
        self.stream = self

    def read(self, size: int) -> bytes:
        return self._stream.read(size, exception_on_overflow=False)

    def close(self) -> None:
        try:
            if not self._stream.is_stopped():
                self._stream.stop_stream()
        finally:
            self._stream.close()


class _Audio:
    """One PortAudio (PyAudio) instance for the app's life (T1.25, ADR-017).

    ``speech_recognition.Microphone`` started PortAudio twice per session (each start scans every
    sound device), so words said right after Ctrl + Alt were lost. Now it starts once; a session
    only opens the stream. Every call must hold ``_MIC_LOCK`` (PortAudio is not thread-safe, fix
    log #8). If opening fails (a headset was unplugged, no microphone yet), PortAudio is started
    again once and the open retried, so a newly plugged microphone is found (risk R29).
    """

    def __init__(self) -> None:
        self._pa = None

    def _start(self):
        if self._pa is None:
            import pyaudio  # imported here: the pure tests run without it

            began = time.perf_counter()
            self._pa = pyaudio.PyAudio()
            log.info("sound system ready in %.0f ms", (time.perf_counter() - began) * 1000)
        return self._pa

    def warm(self) -> None:
        """Start PortAudio ahead of the first Ctrl + Alt (called once, soon after the app starts)."""
        self._start()

    def open(self) -> _MicStream:
        import pyaudio

        for attempt in (1, 2):
            pa = self._start()
            try:
                stream = pa.open(
                    format=pyaudio.paInt16, channels=1, rate=SAMPLE_RATE, input=True, frames_per_buffer=CHUNK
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
    """Start the sound system in the background, so the first Ctrl + Alt opens the mic quickly."""

    def run() -> None:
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
    """One phrase of microphone audio, with how many seconds of it were speech."""

    def __init__(self, frame_data: bytes, sample_rate: int, sample_width: int, voiced_seconds: float) -> None:
        super().__init__(frame_data, sample_rate, sample_width)
        self.voiced_seconds = voiced_seconds


def prepared(audio: sr.AudioData) -> sr.AudioData:
    """The audio Google gets: a quiet phrase raised, a very short one padded with silence (T1.19)."""
    if audio.sample_width != 2:
        return audio
    return sr.AudioData(audio_prep.prepare(audio.frame_data, audio.sample_rate), audio.sample_rate, 2)


class Session:
    def __init__(self, language: str, timing: Timing, translate: bool = False) -> None:
        self.id = next(_ids)
        self.language = language
        self.timing = timing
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

    def start(self, language: str, timing: Timing, translate: bool = False) -> Session:
        session = Session(language, timing, translate)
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
            source = _AUDIO.open()
            try:
                reason = self._listen(session, source, audio_q)
            finally:
                try:
                    source.close()
                except Exception:  # a device that vanished mid-session: start PortAudio afresh next time
                    log.exception("could not close the microphone")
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
        voice = audio_prep.HighPass(rate)
        heard = False  # "শুনছি…" only once the microphone really delivers sound (T1.25)
        level_tick = 0
        while True:
            if session.stop_mode == "cancel":
                return "cancel"
            if session.stop_mode == "finish":
                tail = seg.flush()
                if tail:
                    audio_q.put(Phrase(tail, rate, width, seg.last_voiced_seconds))
                return "finish"
            data = voice.process(source.stream.read(source.CHUNK))
            if not heard:
                heard = True
                self._post(("state", session.id, "listening"))
                log.info("mic open in %.0f ms after Ctrl + Alt", (time.perf_counter() - session.started_at) * 1000)
            level = rms16(data)
            if session.noise_hits:
                session.noise_hits -= 1
                seg.bump_threshold()
            for event in seg.feed(data, level):
                if event[0] == SPEECH:
                    self._post(("state", session.id, "hearing"))
                elif event[0] == PHRASE:
                    audio_q.put(Phrase(event[1], rate, width, event[2]))
                    self._post(("state", session.id, "listening"))
                elif event[0] == DISCARD:  # a click or cough: back from "hearing" to "listening"
                    self._post(("state", session.id, "listening"))
            level_tick += 1
            if level_tick % 3 == 0:
                self._post(("level", session.id, min(1.0, level / 3000.0)))
            if seg.finished:
                return "timeout"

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
                    text = google_speech.recognize(prepared(audio), session.language, REQUEST_TIMEOUT)
                except sr.UnknownValueError:
                    if getattr(audio, "voiced_seconds", 0.0) >= UNCLEAR_MIN_VOICED:
                        if not session.cancelled.is_set():
                            self._post(("unclear", session.id))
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
