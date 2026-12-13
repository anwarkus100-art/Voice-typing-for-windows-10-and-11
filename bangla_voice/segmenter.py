"""Split a microphone stream into phrases and decide when dictation ends.

This is the Gboard-style behaviour:

* After the hotkey, wait up to ``initial_timeout`` seconds for the user to
  start speaking (they may start immediately or a few seconds later).
* While they speak, every pause of ``pause_seconds`` closes a phrase. The
  phrase is sent for recognition and typed while listening continues.
* After ``silence_timeout`` seconds without speech, the session ends.

Pure logic with no audio or OS imports. Time is measured in audio, not on the
wall clock, so behaviour is deterministic and unit-testable.
"""

from __future__ import annotations

import math
from array import array
from collections import deque
from dataclasses import dataclass

# Event kinds returned by Segmenter.feed()
SPEECH = "speech"  # speech started (for the UI)
PHRASE = "phrase"  # payload: raw PCM bytes of one complete phrase, seconds of speech in it
DISCARD = "discard"  # a too-short noise burst (click, cough) was dropped
TIMEOUT = "timeout"  # nobody spoke for long enough: end the session


@dataclass(frozen=True)
class Timing:
    pause_seconds: float = 1.0  # silence that ends a phrase (then it gets typed)
    silence_timeout: float = 4.0  # silence after the last speech that ends the session
    initial_timeout: float = 8.0  # how long to wait for the first word
    max_phrase_seconds: float = 20.0  # force-cut very long phrases (API limit)
    pre_roll_seconds: float = 0.5  # audio kept from before speech start (soft first sounds; T1.19)
    min_speech_seconds: float = 0.12  # shorter voiced bursts are noise
    calibration_seconds: float = 0.2  # measure background noise at the start
    trailing_silence_kept: float = 0.4  # silence kept at the end of a phrase (soft last sounds; T1.19)


def rms16(data: bytes) -> float:
    """Root-mean-square level of little-endian 16-bit mono PCM."""
    samples = array("h")
    samples.frombytes(data[: len(data) - len(data) % 2])
    if not samples:
        return 0.0
    return math.sqrt(sum(s * s for s in samples) / len(samples))


class Segmenter:
    ENERGY_FLOOR = 150.0  # never treat anything quieter than this as speech
    CALIBRATION_CAP = 1000.0  # in case the user talks during calibration
    MAX_THRESHOLD = 6000.0
    RATIO = 1.5  # speech must be this much louder than background noise
    DAMPING = 0.15  # per-second damping of the dynamic threshold

    def __init__(self, chunk_seconds: float, timing: Timing = Timing()) -> None:
        if chunk_seconds <= 0:
            raise ValueError("chunk_seconds must be positive")
        self.chunk_seconds = chunk_seconds
        self.timing = timing
        self.threshold = 300.0  # replaced after calibration
        self.elapsed = 0.0
        self.finished = False
        self.heard_speech = False
        self.last_voiced_seconds = 0.0  # speech in the last phrase that was closed

        self._calibration_chunks = max(1, round(timing.calibration_seconds / chunk_seconds))
        self._calibration: list[float] = []
        self._pre_roll: deque[bytes] = deque(maxlen=max(1, math.ceil(timing.pre_roll_seconds / chunk_seconds)))
        self._phrase: list[bytes] | None = None
        self._phrase_chunks = 0
        self._voiced = 0
        self._silent_run = 0
        self._last_speech_at: float | None = None
        self._damping = self.DAMPING**chunk_seconds

    @property
    def in_phrase(self) -> bool:
        return self._phrase is not None

    def feed(self, chunk: bytes, level: float) -> list[tuple]:
        """Process one audio chunk and its RMS level; return events."""
        if self.finished:
            return []
        self.elapsed += self.chunk_seconds

        if len(self._calibration) < self._calibration_chunks:
            self._calibration.append(level)
            self._pre_roll.append(chunk)
            if len(self._calibration) == self._calibration_chunks:
                return self._end_calibration()
            return []

        speech = level > self.threshold

        if self._phrase is None:
            if speech:
                self._phrase = list(self._pre_roll)
                self._pre_roll.clear()
                self._phrase.append(chunk)
                self._phrase_chunks = 1
                self._voiced = 1
                self._silent_run = 0
                return [(SPEECH,)]
            self._pre_roll.append(chunk)
            self._adapt(level)
            return self._check_timeout()

        self._phrase.append(chunk)
        self._phrase_chunks += 1
        if speech:
            self._voiced += 1
            self._silent_run = 0
        else:
            self._silent_run += 1

        if self._silent_run * self.chunk_seconds >= self.timing.pause_seconds - 1e-9:
            return [self._close_phrase()]
        if self._phrase_chunks * self.chunk_seconds >= self.timing.max_phrase_seconds - 1e-9:
            return [self._close_phrase()]
        return []

    def flush(self) -> bytes | None:
        """End the session now (Enter pressed); return the unfinished phrase, if any."""
        self.finished = True
        if self._phrase is None:
            return None
        event = self._close_phrase()
        return event[1] if event[0] == PHRASE else None

    def bump_threshold(self, factor: float = 1.3) -> None:
        """Called when a 'phrase' turned out to be unrecognisable noise."""
        self.threshold = min(self.threshold * factor, self.MAX_THRESHOLD)

    # ---------- internals ----------
    def _end_calibration(self) -> list[tuple]:
        levels = self._calibration
        # A quiet moment (lower quarter), not the median: a word said at once
        # must not be measured as background noise (fix log #9). Capped in case
        # the user talks through the whole measurement.
        noise = sorted(levels)[len(levels) // 4]
        self.threshold = max(self.ENERGY_FLOOR, min(noise * self.RATIO, self.CALIBRATION_CAP))
        voiced = [level > self.threshold for level in levels]
        if not any(voiced):
            return []
        # The user already spoke: the phrase starts with the measured audio.
        self._phrase = list(self._pre_roll)
        self._pre_roll.clear()
        self._phrase_chunks = len(self._phrase)
        self._voiced = sum(voiced)
        self._silent_run = len(voiced) - 1 - max(i for i, v in enumerate(voiced) if v)
        return [(SPEECH,)]

    def _adapt(self, level: float) -> None:
        target = level * self.RATIO
        self.threshold = self.threshold * self._damping + target * (1 - self._damping)
        self.threshold = max(self.threshold, self.ENERGY_FLOOR)

    def _check_timeout(self) -> list[tuple]:
        if self._last_speech_at is None:
            expired = self.elapsed >= self.timing.initial_timeout - 1e-9
        else:
            expired = self.elapsed - self._last_speech_at >= self.timing.silence_timeout - 1e-9
        if expired:
            self.finished = True
            return [(TIMEOUT,)]
        return []

    def _close_phrase(self) -> tuple:
        chunks = self._phrase or []
        keep = math.ceil(self.timing.trailing_silence_kept / self.chunk_seconds)
        drop = max(0, self._silent_run - keep)
        if drop:
            chunks = chunks[: len(chunks) - drop]
        voiced_seconds = self._voiced * self.chunk_seconds
        self.last_voiced_seconds = voiced_seconds
        silent_seconds = self._silent_run * self.chunk_seconds
        self._phrase = None
        self._phrase_chunks = self._voiced = self._silent_run = 0
        if voiced_seconds + 1e-9 < self.timing.min_speech_seconds:
            return (DISCARD,)
        self._last_speech_at = self.elapsed - silent_seconds
        self.heard_speech = True
        return (PHRASE, b"".join(chunks), voiced_seconds)
