"""Clean microphone audio before speech detection and before Google (T1.19).

Pure: standard library only, no audio devices, so every step is unit-tested.

* ``HighPass`` removes sound below the voice range (fan and air-conditioner hum,
  knocks on the desk, the microphone's DC offset). Speech detection then reacts
  to the user's voice, not to the room, and Google gets cleaner audio. It runs in
  the capture thread on every 32 ms chunk and keeps its state between chunks.
* ``boost_quiet`` raises a quiet phrase to a healthy level. It never lowers a
  phrase and never clips.
* ``pad_short`` adds silence around a very short phrase. Google often returns
  nothing for a lone word with no room around it (the owner's "single word"
  corrections).

The filter is a 2nd-order Butterworth high-pass computed with the standard
biquad formulas (R. Bristow-Johnson, "Audio EQ Cookbook").
"""

from __future__ import annotations

import math
from array import array

CUTOFF_HZ = 100.0  # the voice starts above ~100 Hz; hum and rumble live below it
TARGET_PEAK = int(0.7 * 32767)  # a quiet phrase is raised until its loudest sample is here
MAX_GAIN = 4.0  # never amplify more than this (it would also amplify the room)
MIN_PHRASE_SECONDS = 1.2  # shorter phrases get silence added around them
PAD_BEFORE = 0.4  # share of the added silence that goes before the speech


def _samples(pcm: bytes) -> array:
    samples = array("h")
    samples.frombytes(pcm[: len(pcm) - len(pcm) % 2])
    return samples


class HighPass:
    """High-pass filter for 16-bit mono PCM that keeps its state across chunks."""

    def __init__(self, rate: int, cutoff: float = CUTOFF_HZ) -> None:
        if not 0 < cutoff < rate / 2:
            raise ValueError("cutoff must be between 0 and half the sample rate")
        w0 = 2 * math.pi * cutoff / rate
        alpha = math.sin(w0) / (2 * math.sqrt(0.5))  # Q = 1/sqrt(2): Butterworth, no peak
        cos_w0 = math.cos(w0)
        a0 = 1 + alpha
        self._b0 = (1 + cos_w0) / 2 / a0
        self._b1 = -(1 + cos_w0) / a0
        self._b2 = self._b0
        self._a1 = -2 * cos_w0 / a0
        self._a2 = (1 - alpha) / a0
        self._x1 = self._x2 = self._y1 = self._y2 = 0.0

    def process(self, pcm: bytes) -> bytes:
        samples = _samples(pcm)
        b0, b1, b2, a1, a2 = self._b0, self._b1, self._b2, self._a1, self._a2
        x1, x2, y1, y2 = self._x1, self._x2, self._y1, self._y2
        for i, x in enumerate(samples):
            y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            x2, x1 = x1, x
            y2, y1 = y1, y
            samples[i] = 32767 if y > 32767 else -32768 if y < -32768 else int(y)
        self._x1, self._x2, self._y1, self._y2 = x1, x2, y1, y2
        return samples.tobytes()


def boost_quiet(pcm: bytes) -> bytes:
    """Raise a quiet phrase so its peak reaches TARGET_PEAK (gain at most MAX_GAIN)."""
    samples = _samples(pcm)
    if not samples:
        return pcm
    peak = max(max(samples), -min(samples))
    if peak == 0:
        return pcm
    gain = min(MAX_GAIN, TARGET_PEAK / peak)
    if gain <= 1.0:
        return pcm
    return array("h", (int(s * gain) for s in samples)).tobytes()


def pad_short(pcm: bytes, rate: int, min_seconds: float = MIN_PHRASE_SECONDS) -> bytes:
    """Add silence so the phrase lasts at least ``min_seconds``."""
    have = len(pcm) // 2
    want = int(rate * min_seconds)
    if have >= want:
        return pcm
    missing = want - have
    before = int(missing * PAD_BEFORE)
    return bytes(2 * before) + pcm + bytes(2 * (missing - before))


def prepare(pcm: bytes, rate: int) -> bytes:
    """What Google gets for one phrase: raised if quiet, padded if very short."""
    return pad_short(boost_quiet(pcm), rate)
