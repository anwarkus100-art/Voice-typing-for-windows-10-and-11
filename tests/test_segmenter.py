from array import array

import pytest

from bangla_voice.segmenter import DISCARD, LIMIT, NOISY, PHRASE, SPEECH, TIMEOUT, Segmenter, Timing, rms16
from bangla_voice.voice_detect import SpeechGate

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

    def feed(self, seconds: float, chunk: bytes, voice: float | None = None) -> "Run":
        level = rms16(chunk)
        for _ in range(round(seconds / CHUNK_S)):
            if self.seg.finished:
                break
            for ev in self.seg.feed(chunk, level, voice):
                self.events.append((round(self.seg.elapsed, 3), ev))
        return self

    def talk(self, seconds: float, loud: int = 3000, between: int = 100, voice: float | None = None) -> "Run":
        """Speech has a rhythm: 0.2 s syllables with short dips between them, not one steady tone."""
        for _ in range(round(seconds / (9 * CHUNK_S))):
            self.feed(6 * CHUNK_S, _chunk(loud), voice)
            self.feed(3 * CHUNK_S, _chunk(between), None if voice is None else voice * 0.6)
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
    # 0.5 s pre-roll + 1 s speech + ~0.4 s kept silence (T1.19)
    assert seconds == pytest.approx(1.9, abs=0.07)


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
    run = Run().feed(0.5, QUIET).talk(45)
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
    # User talks immediately: calibration sees speech, but what it takes for the room's noise is
    # capped, so the same speech is still detected right after calibration.
    run = Run().feed(2, LOUD).feed(3, QUIET)
    assert run.time_of(SPEECH) < 0.3
    assert PHRASE in run.kinds()


def test_custom_timing():
    run = Run(Timing(pause_seconds=0.5, silence_timeout=3.0)).feed(0.5, QUIET).feed(1, LOUD).feed(10, QUIET)
    assert run.time_of(PHRASE) == pytest.approx(2.0, abs=0.05)
    assert run.time_of(TIMEOUT) == pytest.approx(4.5, abs=0.05)


def test_noise_heard_asks_for_more_loudness_but_never_locks_the_user_out():
    needed = []
    for hits in (0, 1, 100):
        run = Run().feed(4, _chunk(200))  # a room with a steady hum
        for _ in range(hits):
            run.seg.noise_heard()
        needed.append(next(a for a in range(200, 6000, 10) if run.seg.gate.judge(a, None, False)))
        assert run.seg.gate.decide(3000, None, False)
    assert needed[0] < needed[1] < needed[2] <= needed[0] * SpeechGate.MAX_DISTRUST + 10


# ---------- T1.19: single words (fix log #9) ----------
def test_a_quick_word_spoken_during_calibration_is_not_lost():
    # The user starts at once and says one short word that ends inside the first
    # 0.2 s noise measurement. It used to be measured as "noise" and dropped.
    run = Run().feed(CHUNK_S * 5, LOUD).feed(10, QUIET)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]
    phrase = [ev for _, ev in run.events if ev[0] == PHRASE][0]
    assert len(phrase[1]) >= 5 * CHUNK * 2  # the word's audio is in the phrase
    # A quiet moment in the measurement is the room's noise, not the word.
    assert run.seg.gate.noise() < 100


def test_a_soft_quick_word_does_not_become_the_noise_level():
    # A normal-volume word filling most of the 0.2 s measurement must not be taken as the room's noise:
    # the noise comes from the quiet moment, so the word itself counts as speech.
    soft = _chunk(900)
    run = Run().feed(CHUNK_S * 4, soft).feed(CHUNK_S * 2, QUIET)
    assert run.seg.gate.noise() == pytest.approx(20)
    assert run.kinds() == [SPEECH]
    run.feed(10, QUIET)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]


def test_phrase_reports_its_voiced_seconds():
    run = Run().feed(1, QUIET).feed(0.64, LOUD).feed(2, QUIET)
    phrase = [ev for _, ev in run.events if ev[0] == PHRASE][0]
    assert phrase[2] == pytest.approx(0.64, abs=0.04)


def test_one_short_word_mid_session_keeps_room_around_it():
    # One word to correct a mistake: ~0.3 s of speech. Google needs some silence
    # around it, so the phrase keeps 0.5 s before and 0.4 s after.
    run = Run().feed(1, QUIET).feed(0.3, LOUD).feed(6, QUIET)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]
    phrase = [ev for _, ev in run.events if ev[0] == PHRASE][0][1]
    assert len(phrase) / 2 / RATE == pytest.approx(0.5 + 0.3 + 0.4, abs=0.07)


# ---------- T1.27: the voice in noise; the session always ends (risk R31, fix log #10) ----------
def _phrases(run: Run) -> list[tuple]:
    return [ev for _, ev in run.events if ev[0] == PHRASE]


def test_noise_that_starts_while_speaking_does_not_keep_the_session_open():
    # A fan switched on mid-sentence. Until 1.4.0 the noise was measured only in silence, so this never ended.
    run = Run().feed(1, QUIET).talk(4).feed(40, _chunk(700))
    assert run.kinds()[-1] == TIMEOUT
    assert run.time_of(TIMEOUT) < 1 + 4 + 12
    assert len(_phrases(run)) >= 1


def test_a_very_loud_room_does_not_keep_the_session_open():
    # Louder than the old cap (1000): every chunk counted as speech for ever.
    run = Run().feed(60, _chunk(1500))
    assert run.kinds()[-1] == TIMEOUT
    assert run.time_of(TIMEOUT) < 15


def test_speech_above_a_noisy_room_is_still_heard_without_the_model():
    run = Run().feed(4, _chunk(500)).talk(3, loud=4000, between=600).feed(10, _chunk(500))
    assert SPEECH in run.kinds() and run.time_of(SPEECH) == pytest.approx(4, abs=0.1)
    assert sum(p[2] for p in _phrases(run)) > 1.5
    assert run.kinds()[-1] == TIMEOUT


def test_loud_typing_is_not_speech_for_the_model():
    # Keys are as loud as the voice, but the speech model knows they are no voice.
    run = Run().feed(1, QUIET, 0.02).talk(3, voice=0.9)
    said = run.seg.elapsed
    for _ in range(100):
        run.feed(2 * CHUNK_S, LOUD, 0.05).feed(3 * CHUNK_S, QUIET, 0.02)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]
    assert run.time_of(TIMEOUT) == pytest.approx(said + 4, abs=0.2)


def test_a_word_said_at_once_counts_from_the_first_chunk_with_the_model():
    run = Run().feed(CHUNK_S * 6, LOUD, 0.9).feed(10, QUIET, 0.02)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]
    assert run.time_of(SPEECH) == pytest.approx(CHUNK_S, abs=0.001)
    assert _phrases(run)[0][2] == pytest.approx(6 * CHUNK_S, abs=0.001)


def test_a_television_in_the_background_does_not_keep_the_session_open():
    # A voice, but far weaker than the user's: not the user.
    run = Run().feed(1, QUIET, 0.02).talk(4, voice=0.95)
    said = run.seg.elapsed
    run.talk(60, loud=400, between=60, voice=0.95)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]
    assert run.time_of(PHRASE) == pytest.approx(said + 1, abs=0.2)  # typed after the usual pause
    assert run.time_of(TIMEOUT) == pytest.approx(said + 4, abs=0.2)


def test_a_louder_television_ends_the_session_too_and_what_was_said_is_typed():
    # A third of the user's voice: cannot be told apart in every chunk, but it never gets as strong as the user.
    run = Run().feed(1, QUIET, 0.02).talk(4, voice=0.95)
    said = run.seg.elapsed
    run.talk(60, loud=900, between=200, voice=0.95)
    assert run.kinds()[-1] == TIMEOUT
    assert run.time_of(TIMEOUT) <= said + 6
    assert sum(p[2] for p in _phrases(run)) >= 2.5


def test_the_user_speaking_softer_is_not_cut():
    # Half as loud after a while (leaning back): still the user, every word must be typed.
    run = Run().feed(1, QUIET, 0.02).talk(4, voice=0.95).talk(6, loud=1500, between=60, voice=0.95)
    run.feed(6, QUIET, 0.02)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]
    assert _phrases(run)[0][2] > 6


def test_a_knock_on_the_desk_does_not_make_the_users_voice_too_quiet():
    run = Run().feed(1, QUIET, 0.02).talk(3, loud=1000, voice=0.95)
    run.feed(3 * CHUNK_S, _chunk(25000), 0.9).talk(5, loud=1000, voice=0.95).feed(6, QUIET, 0.02)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]
    assert _phrases(run)[0][2] > 5


def test_a_crowd_without_a_breath_ends_after_a_minute_and_everything_is_typed():
    run = Run().feed(1, QUIET, 0.02).talk(200, voice=0.95)
    assert run.kinds()[-2:] == [PHRASE, NOISY]
    assert run.time_of(NOISY) == pytest.approx(61, abs=1)
    heard = sum(len(p[1]) for p in _phrases(run)) / 2 / RATE
    assert heard == pytest.approx(61, abs=1.5)  # nothing between the cuts was lost


def test_a_fast_reader_is_never_taken_for_a_crowd():
    # Real Bangla readers often go minutes without a one-second pause, but they breathe.
    run = Run().feed(0.5, QUIET, 0.02)
    for _ in range(12):
        run.talk(9, voice=0.95).feed(0.45, QUIET, 0.02)
    assert NOISY not in run.kinds() and TIMEOUT not in run.kinds()
    assert run.seg.elapsed > 100


def test_one_session_lasts_five_minutes_at_most_and_ends_at_a_pause():
    run = Run().feed(0.5, QUIET, 0.02)
    for _ in range(60):
        run.talk(8, voice=0.95).feed(1.5, QUIET, 0.02)
    assert run.kinds()[-2:] == [PHRASE, LIMIT]
    assert 300 <= run.time_of(LIMIT) < 311
    assert len(_phrases(run)) == run.kinds().count(SPEECH)  # every phrase was typed


def test_the_model_failing_mid_session_leaves_loudness_in_charge():
    run = Run().feed(1, QUIET, 0.02).talk(2, voice=0.95).talk(2).feed(6, QUIET)
    assert run.kinds() == [SPEECH, PHRASE, TIMEOUT]
    assert _phrases(run)[0][2] > 2.2


def test_gate_noisy_compares_the_voice_with_the_room():
    clear, loud = Run().feed(1, QUIET, 0.02), Run().feed(1, _chunk(900), 0.02)
    assert not clear.seg.gate.noisy()  # nobody has spoken yet: nothing to compare
    assert not clear.talk(4, between=30, voice=0.95).seg.gate.noisy()
    assert loud.talk(4, between=900, voice=0.95).seg.gate.noisy()
