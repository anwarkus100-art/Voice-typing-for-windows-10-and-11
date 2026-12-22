"""T1.27 step 4: the microphone test and choice in Settings."""

from bangla_voice import mic_test
from bangla_voice.mic_test import MicTest

CHUNK_S = 512 / 16000


def _verdict(*parts, model=True):
    """``parts``: (seconds, level, chance of a voice)."""
    test = MicTest(CHUNK_S)
    for seconds, level, voice in parts:
        for _ in range(round(seconds / CHUNK_S)):
            test.feed(level, voice if model else None)
    return test.verdict()


def test_each_situation_gets_its_own_sentence():
    assert _verdict((6, 3, 0.01)) == mic_test.SILENT  # muted, or the wrong microphone
    assert _verdict((6, 300, 0.02)) == mic_test.NO_VOICE  # only a fan
    assert _verdict((2, 60, 0.02), (3, 2500, 0.95), (1, 60, 0.02)) == mic_test.GOOD
    assert _verdict((2, 60, 0.02), (3, 200, 0.9), (1, 60, 0.02)) == mic_test.WEAK
    assert _verdict((2, 900, 0.02), (3, 2000, 0.9), (1, 900, 0.02)) == mic_test.NOISY
    assert set(mic_test.TEXTS) == {"silent", "no_voice", "noisy", "weak", "good"}


def test_it_also_works_without_the_speech_model():
    assert _verdict((2, 60, 0), (3, 2500, 0), (1, 60, 0), model=False) == mic_test.GOOD


def test_the_bar_moves_with_the_sound_and_stays_inside():
    test = MicTest(CHUNK_S)
    assert test.meter(0) == 0 and test.meter(10**6) == 1
    assert 0.2 < test.meter(400) < test.meter(1500) < 1


def test_microphone_choices():
    names = ["Microsoft Sound Mapper - Input", "মাইক্রোফোন (Realtek)", "Headset"]
    assert mic_test.choices(names, "") == ["মাইক্রোফোন (Realtek)", "Headset"]
    # The chosen headset is unplugged: still shown, so the user can see and change the choice.
    assert mic_test.choices(names[:2], "Headset") == ["মাইক্রোফোন (Realtek)", "Headset"]
