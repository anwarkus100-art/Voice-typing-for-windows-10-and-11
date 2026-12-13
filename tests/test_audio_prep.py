"""T1.19: the microphone audio is cleaned before speech detection and Google."""

import math
import time
from array import array

import pytest

from bangla_voice import audio_prep
from bangla_voice.segmenter import rms16

RATE = 16000


def _tone(freq: float, seconds: float, amplitude: int = 8000, offset: int = 0) -> bytes:
    n = int(RATE * seconds)
    return array("h", (offset + int(amplitude * math.sin(2 * math.pi * freq * i / RATE)) for i in range(n))).tobytes()


def _filtered(pcm: bytes, chunk: int = 512) -> bytes:
    hp = audio_prep.HighPass(RATE)
    step = chunk * 2
    return b"".join(hp.process(pcm[i : i + step]) for i in range(0, len(pcm), step))


def _tail(pcm: bytes, seconds: float = 0.25) -> bytes:
    return pcm[-int(RATE * seconds) * 2 :]


def test_voice_frequencies_pass_unchanged():
    tone = _tone(1000, 1.0)
    assert rms16(_tail(_filtered(tone))) == pytest.approx(rms16(_tail(tone)), rel=0.03)
    low_voice = _tone(250, 1.0)  # a deep male voice's fundamental
    assert rms16(_tail(_filtered(low_voice))) == pytest.approx(rms16(_tail(low_voice)), rel=0.1)


def test_hum_and_dc_offset_are_removed():
    hum = _tone(50, 1.0)  # mains hum, fan rumble
    assert rms16(_tail(_filtered(hum))) < 0.3 * rms16(_tail(hum))
    dc = array("h", [1500] * RATE).tobytes()  # a microphone that sits off zero
    assert rms16(_tail(_filtered(dc))) < 20


def test_filter_state_carries_across_chunks():
    pcm = _tone(1000, 0.5, offset=600) + _tone(70, 0.5)
    whole = audio_prep.HighPass(RATE).process(pcm)
    assert _filtered(pcm, chunk=512) == whole
    assert _filtered(pcm, chunk=333) == whole


def test_filter_never_overflows_16_bits():
    loud = array("h", [32767, -32768] * 4000).tobytes()
    out = array("h")
    out.frombytes(audio_prep.HighPass(RATE).process(loud))
    assert max(out) <= 32767 and min(out) >= -32768


def test_filter_rejects_a_bad_cutoff():
    with pytest.raises(ValueError):
        audio_prep.HighPass(RATE, cutoff=RATE)


def test_filter_is_cheap_enough_for_the_capture_thread():
    # One 32 ms chunk must take a small fraction of 32 ms, even on a slow laptop.
    hp = audio_prep.HighPass(RATE)
    chunk = _tone(300, 512 / RATE)
    start = time.perf_counter()
    for _ in range(100):
        hp.process(chunk)
    per_chunk_ms = (time.perf_counter() - start) * 1000 / 100
    assert per_chunk_ms < 8, f"{per_chunk_ms:.2f} ms per chunk"


def _peak(pcm: bytes) -> int:
    samples = array("h")
    samples.frombytes(pcm)
    return max(max(samples), -min(samples))


def test_quiet_phrase_is_raised_without_clipping():
    quiet = _tone(400, 0.5, amplitude=8000)
    louder = audio_prep.boost_quiet(quiet)
    assert len(louder) == len(quiet)
    assert _peak(louder) == pytest.approx(audio_prep.TARGET_PEAK, rel=0.01)
    assert _peak(louder) <= 32767


def test_boost_is_capped_and_never_lowers():
    whisper = _tone(400, 0.5, amplitude=500)
    assert _peak(audio_prep.boost_quiet(whisper)) == pytest.approx(500 * audio_prep.MAX_GAIN, rel=0.01)
    loud = _tone(400, 0.5, amplitude=30000)
    assert audio_prep.boost_quiet(loud) == loud
    silence = bytes(2000)
    assert audio_prep.boost_quiet(silence) == silence
    assert audio_prep.boost_quiet(b"") == b""


def test_short_phrase_gets_silence_around_it():
    word = _tone(400, 0.3)
    padded = audio_prep.pad_short(word, RATE)
    assert len(padded) // 2 == int(RATE * audio_prep.MIN_PHRASE_SECONDS)
    start = padded.index(word)
    assert start > 0  # some silence before the word…
    assert start + len(word) < len(padded)  # …and after it
    assert set(padded[:start]) == {0} and set(padded[start + len(word) :]) == {0}


def test_long_phrase_is_not_padded():
    sentence = _tone(400, 2.0)
    assert audio_prep.pad_short(sentence, RATE) == sentence


def test_prepare_raises_and_pads():
    word = _tone(400, 0.3, amplitude=2000)
    ready = audio_prep.prepare(word, RATE)
    assert len(ready) // 2 == int(RATE * audio_prep.MIN_PHRASE_SECONDS)
    assert _peak(ready) == pytest.approx(2000 * audio_prep.MAX_GAIN, rel=0.01)
