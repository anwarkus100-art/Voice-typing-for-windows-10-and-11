"""Dictation sessions: microphone capture + Google recognition in background threads.

One session = one press of Ctrl+Alt. The capture thread reads the microphone
and uses Segmenter to cut phrases. Each phrase goes to a recognition thread,
which calls Google's free web speech API in order and posts the text. The
user keeps talking meanwhile.

Events posted (all carry the session id so stale ones can be ignored):
    ("state", sid, "listening" | "hearing")
    ("level", sid, 0.0–1.0)            microphone level for the animation
    ("text", sid, raw_text)            one recognised phrase
    ("capture_end", sid, reason)       "timeout" | "finish" | "cancel" | "error"
    ("error", sid, message)            message is Bangla, shown to the user
    ("done", sid)                      all phrases recognised; session over
"""

from __future__ import annotations

import itertools
import logging
import queue
import threading
from collections.abc import Callable

import speech_recognition as sr

from .segmenter import PHRASE, SPEECH, Segmenter, Timing, rms16

log = logging.getLogger(__name__)

SAMPLE_RATE = 16000  # plenty for speech; keeps uploads small
CHUNK = 512  # 32 ms per read
REQUEST_TIMEOUT = 10  # seconds for one Google request
# speech_recognition defaults to plain http://, which would send the user's voice
# unencrypted. Always use HTTPS (risk R14, ENGINEERING_PROTOCOL B4).
GOOGLE_ENDPOINT = "https://www.google.com/speech-api/v2/recognize"

# First line = panel title, second line = detail.
MIC_ERROR = "মাইক্রোফোন পাওয়া যায়নি\nSettings → Privacy → Microphone চালু আছে কিনা দেখুন।"
NET_ERROR = "ইন্টারনেট সংযোগ নেই\nবা Google সাড়া দিচ্ছে না। একটু পরে আবার চেষ্টা করুন।"

_ids = itertools.count(1)


class Session:
    def __init__(self, language: str, timing: Timing) -> None:
        self.id = next(_ids)
        self.language = language
        self.timing = timing
        self.stop_mode: str | None = None  # None while running, else "finish" / "cancel"
        self.cancelled = threading.Event()
        self.capturing = True
        self.noise_hits = 0  # phrases Google could not understand (likely noise)


class VoiceEngine:
    def __init__(self, post: Callable[[tuple], None]) -> None:
        self._post = post
        self.session: Session | None = None

    def start(self, language: str, timing: Timing) -> Session:
        session = Session(language, timing)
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
        try:
            mic = sr.Microphone(sample_rate=SAMPLE_RATE, chunk_size=CHUNK)
            source = mic.__enter__()
            if source.stream is None:  # speech_recognition swallows PyAudio's open() error
                raise OSError("the microphone could not be opened")
            try:
                reason = self._listen(session, source, audio_q)
            finally:
                mic.__exit__(None, None, None)
        except Exception:  # no PyAudio, no microphone, device busy…
            log.exception("microphone capture failed")
            reason = "error"
            self._post(("error", session.id, MIC_ERROR))
        finally:
            session.capturing = False
            audio_q.put(None)
            self._post(("capture_end", session.id, reason))

    def _listen(self, session: Session, source, audio_q: queue.Queue[sr.AudioData | None]) -> str:
        """Read the microphone until the session ends; return why it ended."""
        rate, width = source.SAMPLE_RATE, source.SAMPLE_WIDTH
        seg = Segmenter(CHUNK / rate, session.timing)
        self._post(("state", session.id, "listening"))
        level_tick = 0
        while True:
            if session.stop_mode == "cancel":
                return "cancel"
            if session.stop_mode == "finish":
                tail = seg.flush()
                if tail:
                    audio_q.put(sr.AudioData(tail, rate, width))
                return "finish"
            data = source.stream.read(source.CHUNK)
            level = rms16(data)
            if session.noise_hits:
                session.noise_hits -= 1
                seg.bump_threshold()
            for event in seg.feed(data, level):
                if event[0] == SPEECH:
                    self._post(("state", session.id, "hearing"))
                elif event[0] == PHRASE:
                    audio_q.put(sr.AudioData(event[1], rate, width))
                    self._post(("state", session.id, "listening"))
            level_tick += 1
            if level_tick % 3 == 0:
                self._post(("level", session.id, min(1.0, level / 3000.0)))
            if seg.finished:
                return "timeout"

    def _recognise(self, session: Session, audio_q: queue.Queue[sr.AudioData | None]) -> None:
        recognizer = sr.Recognizer()
        recognizer.operation_timeout = REQUEST_TIMEOUT
        failed = False
        try:
            while True:
                audio = audio_q.get()
                if audio is None:
                    break
                if session.cancelled.is_set() or failed:
                    continue
                try:
                    text = recognizer.recognize_google(audio, language=session.language, endpoint=GOOGLE_ENDPOINT)
                except sr.UnknownValueError:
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
                    self._post(("text", session.id, text))
        finally:
            self._post(("done", session.id))
