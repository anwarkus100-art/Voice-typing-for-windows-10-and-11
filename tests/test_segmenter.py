from array import array

import pytest

from bangla_voice.segmenter import DISCARD, PHRASE, SPEECH, TIMEOUT, Segmenter, Timing, rms16

RATE = 16000
CHUNK = 512
CHUNK_S = CHUNK / RATE  # 32 ms


def _chunk(amplitude: int) -> bytes:
    return array("h", [amplitude if i % 2 else -amplitude for i in range(CHUNK)]).tobytes()


QUIET = _chunk(20)
LOUD = _chunk(3000)


class Run:
    """Feed a scripted sequence of (seconds, chunk) and record events with timestamps."""

    def __init__(self, timing: Timing = Timing()) -> None:
        self.seg = Segmenter(CHUNK_S, timing)
        self.events: list[tuple[float, tuple]] = []

    def feed(self, seconds: float, chunk: bytes) -> "Run":
        for _ in range(round(seconds / CHUNK_S)):
            if self.seg.finished:
                break
            for ev in self.seg.feed(chunk, rms16(chunk)):
                self.events.append((round(self.seg.elapsed, 3), ev))
        return self

    def kinds(self) -> list[str]:
        return [ev[0] for _, ev in self.events]

    def time_of(self, kind: str, nth: int = 0) -> float:
        return [t for t, ev in self.events if ev[0] == kind][nth]


def test_rms16():
    assert rms16(b"") == 0.0
    assert rms16(_chunk(1000)) == pytest.approx(1000)
    assert rms16(b"\x01") == 0.0  # odd byte ignored


def test_no_speech_times_out_after_initial_timeout():
    run = Run().feed(20, QUIET)
    assert run.kinds() == [TIMEOUT]
    assert run.time_of(TIMEOUT) == pytest.approx(8.0, abs=0.05)


def test_late_start_within_initial_wait_is_typed():
    # User starts speaking 3 s after pressing Ctrl+Alt.
    run = Run().feed(3, QUIET).feed(2, LOUD).feed(10, QUIET)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]
    # Phrase closes after the 1.0 s pause...
    assert run.time_of(PHRASE) == pytest.approx(6.0, abs=0.05)
    # ...and the session ends 4 s after the last speech (owner, 2026-12-09).
    assert run.time_of(TIMEOUT) == pytest.approx(9.0, abs=0.05)


def test_phrase_includes_pre_roll_and_trims_silence():
    run = Run().feed(1, QUIET).feed(1, LOUD).feed(2, QUIET)
    phrase = [ev for _, ev in run.events if ev[0] == PHRASE][0][1]
    seconds = len(phrase) / 2 / RATE
    # 0.3 s pre-roll + 1 s speech + ~0.25 s kept silence
    assert seconds == pytest.approx(1.55, abs=0.07)


def test_short_pause_keeps_one_phrase_long_pause_splits():
    one = Run().feed(0.5, QUIET).feed(1, LOUD).feed(0.6, QUIET).feed(1, LOUD).feed(8, QUIET)
    assert one.kinds().count(PHRASE) == 1
    two = Run().feed(0.5, QUIET).feed(1, LOUD).feed(1.5, QUIET).feed(1, LOUD).feed(8, QUIET)
    assert two.kinds().count(PHRASE) == 2
    # Listening continued between the phrases: no timeout before the 2nd phrase.
    assert two.kinds() == [SPEECH, PHRASE, SPEECH, PHRASE, TIMEOUT]


def test_click_is_discarded_and_does_not_extend_session():
    run = Run().feed(1, QUIET).feed(CHUNK_S * 2, LOUD).feed(20, QUIET)
    assert run.kinds() == [SPEECH, DISCARD, TIMEOUT]
    assert run.time_of(TIMEOUT) == pytest.approx(8.0, abs=0.05)


def test_very_long_phrase_is_cut():
    run = Run().feed(0.5, QUIET).feed(45, LOUD)
    assert run.kinds()[:4] == [SPEECH, PHRASE, SPEECH, PHRASE]


def test_flush_returns_unfinished_phrase():
    run = Run().feed(0.5, QUIET).feed(1, LOUD)
    audio = run.seg.flush()
    assert audio and len(audio) > 0
    assert run.seg.finished
    assert run.seg.feed(LOUD, rms16(LOUD)) == []


def test_flush_without_speech_returns_none():
    run = Run().feed(1, QUIET)
    assert run.seg.flush() is None


def test_calibration_while_talking_is_capped():
    # User talks immediately: calibration sees speech but threshold is capped,
    # so the same speech is still detected right after calibration.
    run = Run().feed(2, LOUD).feed(3, QUIET)
    assert run.seg.threshold < 3000
    assert PHRASE in run.kinds()


def test_custom_timing():
    run = Run(Timing(pause_seconds=0.5, silence_timeout=3.0)).feed(0.5, QUIET).feed(1, LOUD).feed(10, QUIET)
    assert run.time_of(PHRASE) == pytest.approx(2.0, abs=0.05)
    assert run.time_of(TIMEOUT) == pytest.approx(4.5, abs=0.05)


def test_bump_threshold_is_capped():
    seg = Segmenter(CHUNK_S)
    for _ in range(100):
        seg.bump_threshold()
    assert seg.threshold == Segmenter.MAX_THRESHOLD
