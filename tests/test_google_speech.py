"""T1.10: audio goes to Google as raw PCM over HTTPS; the GPL FLAC encoder is never used or bundled."""

import runpy
from pathlib import Path

import pytest
import speech_recognition as sr
from speech_recognition.recognizers import google as library_google

from bangla_voice import google_speech

ROOT = Path(__file__).resolve().parent.parent
PCM = b"\x01\x00\x02\x00\xff\x7f\x00\x80"


@pytest.fixture
def no_flac(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("FLAC encoder (GPL flac-win32.exe) must not be used")

    monkeypatch.setattr(sr.AudioData, "get_flac_data", forbidden)


def test_request_is_raw_pcm_over_https(no_flac):
    request = google_speech.build_request(sr.AudioData(PCM, 16000, 2), "bn-BD")
    assert request.full_url.startswith("https://www.google.com/speech-api/v2/recognize?")
    assert "lang=bn-BD" in request.full_url
    assert request.get_header("Content-type") == "audio/l16; rate=16000"
    assert request.data == PCM  # unchanged 16-bit little-endian samples, no compression


def test_other_sample_widths_are_converted_to_16_bit(no_flac):
    request = google_speech.build_request(sr.AudioData(b"\x00\x10\x20" * 10, 22050, 3), "en-US")
    assert request.get_header("Content-type") == "audio/l16; rate=22050"
    assert len(request.data) == 20  # 10 samples x 2 bytes


def test_recognize_parses_googles_answer(monkeypatch, no_flac):
    seen = {}

    def fake_obtain(request, timeout):
        seen["timeout"] = timeout
        return '{"result":[]}\n{"result":[{"alternative":[{"transcript":"আমি ভাত খাই"}],"final":true}]}\n'

    monkeypatch.setattr(library_google, "obtain_transcription", fake_obtain)
    assert google_speech.recognize(sr.AudioData(PCM, 16000, 2), "bn-BD", 10) == "আমি ভাত খাই"
    assert seen["timeout"] == 10


def test_empty_answer_means_not_understood(monkeypatch, no_flac):
    monkeypatch.setattr(library_google, "obtain_transcription", lambda request, timeout: '{"result":[]}\n')
    with pytest.raises(sr.UnknownValueError):
        google_speech.recognize(sr.AudioData(PCM, 16000, 2), "bn-BD", 10)


def test_app_code_never_takes_the_flac_path():
    for path in (ROOT / "bangla_voice").rglob("*.py"):
        code = path.read_text(encoding="utf-8")
        assert "recognize_google(" not in code, path.name
        assert "get_flac_data" not in code, path.name


def test_exe_bundles_only_version_txt():
    pytest.importorskip("PyInstaller")
    datas = runpy.run_path(str(ROOT / "hooks" / "hook-speech_recognition.py"))["datas"]
    assert [Path(src).name for src, _dest in datas] == ["version.txt"]
