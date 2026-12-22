"""Is the user speaking into this microphone right now? (T1.27)

Until 1.4.0 "loud" meant "speech", so a fan that started mid-sentence, a noisy room or a
television kept the session open for ever (risk R31). Two parts answer the question now:

* ``SileroDetector``: a small speech model (Silero VAD, MIT licence) that runs on this
  computer and tells a human voice from fans, typing or dishes. Nothing it hears leaves the
  computer. If it cannot be loaded or fails, the app works on with loudness alone.
* ``SpeechGate`` (pure): decides for every 32 ms chunk. With the model: is this a voice, and
  strong enough to be *the user's*, close to the microphone? Without it: is this clearly
  louder than the room, whose noise is measured all the time, also while the user speaks?

The numbers were chosen on real Bangla speech (240 FLEURS recordings mixed with fan, tap,
dishes, machine, typing, television and crowd noise). A television further away is told
apart only by its strength: a speaker's own voice stays above a quarter of its usual level
in practically every one-second stretch. Results: docs/features/T1.27.md.
"""

from __future__ import annotations

import logging
import time
from array import array
from collections import deque

log = logging.getLogger(__name__)


def percentile(values, share: float) -> float:
    """The value that ``share`` (0–1) of ``values`` lie below (no interpolation)."""
    ordered = sorted(values)
    return ordered[min(int(len(ordered) * share), len(ordered) - 1)]


class SpeechGate:
    """Decides chunk by chunk whether the user speaks. Pure; one per session."""

    # With the speech model: its probability (0–1) that this chunk is a voice.
    VOICE_START, VOICE_KEEP = 0.4, 0.25  # lower than Silero's 0.5: soft single words count too
    VOICE_FLOOR = 40.0  # below this there is nothing to recognise, whatever the model says
    # Without the model: how much louder than the room.
    ENERGY_FLOOR = 150.0  # never treat anything quieter than this as speech
    NOISE_START, NOISE_KEEP = 2.2, 1.6
    EARLY_NOISE_CAP = 450.0  # until the room is known (3 s): the user may be talking all the time
    NOISE_SECONDS, NOISE_SHARE = 3.0, 0.10  # the room = the quietest tenth of the last 3 s
    MAX_DISTRUST = 2.0
    CLEAR_RATIO = 4.0  # the user's voice should be this much louder than the room
    # The user's own voice: 90 % level of the last ~8 s of it (not the peak: a knock on the desk
    # must not make the user's normal voice count as "too quiet").
    OWN_SECONDS, OWN_SHARE, OWN_MIN_SECONDS = 8.0, 0.90, 0.5
    OWN_START, OWN_KEEP = 0.30, 0.20  # weaker than this share of it = somebody further away
    OWN_STRONG = 0.4  # the user's voice reaches this again and again; a television's seldom does

    def __init__(self, chunk_seconds: float) -> None:
        self._levels: deque[float] = deque(maxlen=round(self.NOISE_SECONDS / chunk_seconds))
        self._own: deque[float] = deque(maxlen=round(self.OWN_SECONDS / chunk_seconds))
        self._own_min = round(self.OWN_MIN_SECONDS / chunk_seconds)
        self._on = False
        self._distrust = 1.0
        self.own_level = 0.0  # 0 until the user has spoken for half a second
        self.strong = False  # the last chunk was clearly the user, not a voice further away

    def noise(self) -> float:
        """The room's noise level, measured from the quietest moments of the last 3 s."""
        if not self._levels:
            return 0.0
        noise = percentile(self._levels, self.NOISE_SHARE)
        if len(self._levels) < self._levels.maxlen:
            return min(noise, self.EARLY_NOISE_CAP)
        return noise

    def decide(self, level: float, voice: float | None, in_phrase: bool) -> bool:
        """True if this chunk is the user speaking. ``voice`` is the model's answer (None = no model)."""
        self.measure(level)
        return self.judge(level, voice, in_phrase)

    def measure(self, level: float) -> None:
        """Follow the room's noise: every chunk counts, also while the user speaks (R31)."""
        self._levels.append(level)

    def judge(self, level: float, voice: float | None, in_phrase: bool) -> bool:
        own = self.own_level * (self.OWN_KEEP if in_phrase else self.OWN_START)
        if voice is None:
            ratio = (self.NOISE_KEEP if self._on else self.NOISE_START) * self._distrust
            self._on = level > max(self.ENERGY_FLOOR, self.noise() * ratio)
        else:
            self._on = voice > (self.VOICE_KEEP if self._on else self.VOICE_START) and level > self.VOICE_FLOOR
        speech = self._on and level > own
        self.strong = speech and level >= self.own_level * self.OWN_STRONG
        if speech:
            self._own.append(level)
            if len(self._own) >= self._own_min:
                self.own_level = percentile(self._own, self.OWN_SHARE)
        return speech

    def noisy(self) -> bool:
        """The room is so loud that the user's voice hardly stands out (less than 12 dB above it)."""
        return self.own_level > 0 and self.noise() * self.CLEAR_RATIO > self.own_level

    def distrust(self, factor: float = 1.3) -> None:
        """A short "phrase" was only noise: without the model, ask for a bit more loudness from now on."""
        self._distrust = min(self._distrust * factor, self.MAX_DISTRUST)


class SileroDetector:
    """Silero VAD (MIT) through silero-vad-lite: the chance (0–1) that a 32 ms chunk is a voice.

    One for the app's life (loading takes a moment); ``reset`` before every session. Only one
    session uses the microphone at a time (``engine._MIC_LOCK``), so it is never shared.
    """

    SAMPLES = 512  # 32 ms at 16 kHz, the size of the engine's chunks

    def __init__(self, sample_rate: int = 16000) -> None:
        from silero_vad_lite import SileroVAD  # here, so the app also starts without it

        started = time.perf_counter()
        self._vad = SileroVAD(sample_rate)
        if self._vad.window_size_samples != self.SAMPLES:
            raise RuntimeError(f"unexpected window: {self._vad.window_size_samples}")
        log.info("voice detector ready in %.0f ms", (time.perf_counter() - started) * 1000)

    def reset(self) -> None:
        self._vad.reset()

    def voice(self, chunk: bytes) -> float:
        samples = array("h", chunk)
        return float(self._vad.process(array("f", [s / 32768 for s in samples])))
