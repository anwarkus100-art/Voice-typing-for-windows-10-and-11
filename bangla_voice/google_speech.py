"""Google's free web speech API, sending raw 16-bit PCM (``audio/l16``) over HTTPS.

speech_recognition's ``recognize_google`` first compresses audio to FLAC by running
``flac-win32.exe``, a GPL-2.0 program that the owner's licence rule keeps out of the
app (T1.10, risk R15). Here only the audio format changes: the URL (with the
library's built-in key) and the answer parser are the library's own BSD-licensed
code, so no key lives in this repository.
"""

from __future__ import annotations

import speech_recognition as sr
from speech_recognition.recognizers import google as _google

# speech_recognition defaults to plain http://, which would send the user's voice
# unencrypted. Always use HTTPS (risk R14, ENGINEERING_PROTOCOL B4).
GOOGLE_ENDPOINT = "https://www.google.com/speech-api/v2/recognize"
MIN_RATE = 8000  # the API needs at least 8 kHz


class PcmRequestBuilder(_google.RequestBuilder):
    """The library's request builder, but with raw little-endian PCM instead of FLAC."""

    def build_headers(self, audio_data: sr.AudioData) -> dict[str, str]:
        rate = max(audio_data.sample_rate, MIN_RATE)
        return {"Content-Type": f"audio/l16; rate={rate}"}

    def build_data(self, audio_data: sr.AudioData) -> bytes:
        convert_rate = MIN_RATE if audio_data.sample_rate < MIN_RATE else None
        return audio_data.get_raw_data(convert_rate=convert_rate, convert_width=2)  # 16-bit samples


def build_request(audio: sr.AudioData, language: str):
    """The HTTPS request for one phrase (exposed for tests and the self-test)."""
    default = _google.create_request_builder(endpoint=GOOGLE_ENDPOINT, language=language)
    builder = PcmRequestBuilder(
        endpoint=GOOGLE_ENDPOINT, key=default.key, language=language, filter_level=default.filter_level
    )
    return builder.build(audio)


def recognize(audio: sr.AudioData, language: str, timeout: float) -> str:
    """Text for one phrase.

    Raises ``sr.UnknownValueError`` when nothing was understood and
    ``sr.RequestError`` when the network or Google fails.
    """
    request = build_request(audio, language)
    response_text = _google.obtain_transcription(request, timeout=timeout)
    return _google.OutputParser(show_all=False, with_confidence=False).parse(response_text)
