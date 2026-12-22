"""CI helper: fail unless a --self-test JSON shows the raw-PCM + HTTPS Google path works.

Always fails if the voice detector does not work (T1.27), if the audio is not sent as raw
PCM over HTTPS, or if Google rejects the request format ("Bad Request") or answers but hears
nothing in a clear test sentence: that would mean the T1.10 change (no FLAC) is broken.
Set STRICT_GOOGLE=1 (the weekly scheduled run does) to also fail when Google does not
answer correctly: early warning that the free API changed (risk R2).
Translation (T1.11, experimental) only ever warns: Google may refuse cloud servers, and
the app types the Bangla when translation fails (risk R22).
"""

import json
import os
import sys

result = json.load(open(sys.argv[1], encoding="utf-8"))
print(json.dumps(result, ensure_ascii=False, indent=2))
strict = os.environ.get("STRICT_GOOGLE") == "1"

if not result.get("ok") or not result.get("audio_bytes"):
    sys.exit("self-test failed: audio could not be prepared")
if not result.get("voice_filter"):
    sys.exit("self-test failed: the audio did not go through the app's voice filter (T1.19)")
detector = result.get("voice_detector", {})
if detector.get("speech", 0) < 0.4 or detector.get("noise", 1) > 0.05:
    # In the exe this usually means the DLL or the model file was not bundled (hooks/hook-silero_vad_lite.py).
    sys.exit(f"self-test failed: the voice detector does not work in this build (T1.27): {detector}")
if not str(result.get("endpoint", "")).startswith("https://"):
    sys.exit("self-test failed: voice would be sent without HTTPS")
if not str(result.get("content_type", "")).startswith("audio/l16"):
    sys.exit(f"self-test failed: audio is not sent as raw PCM: {result.get('content_type')!r}")
if "bad request" in result.get("request_error", "").lower():
    sys.exit("self-test failed: Google rejected the raw PCM (audio/l16) request format")
if "request_error" not in result and not result.get("text"):
    # Google answered but heard nothing in a clear recorded sentence: the audio format is wrong
    # (for example wrong byte order). A network problem would show up as request_error instead.
    sys.exit("self-test failed: Google answered but understood nothing; check the audio format")

if not str(result.get("translate_endpoint", "")).startswith("https://"):
    sys.exit("self-test failed: text for translation would be sent without HTTPS")
if "translation_error" in result:
    print(f"::warning::translation failed (the app would type Bangla): {result['translation_error']}")
elif "rice" not in result.get("translation", "").lower():
    print(f"::warning::unexpected translation: {result.get('translation')!r}")
else:
    print("Google translated the Bangla test sentence to English over HTTPS.")

if "request_error" in result:
    problem = f"Google request failed: {result['request_error']}"
elif "hello" not in result.get("text", "").lower():
    problem = f"Google returned unexpected text: {result.get('text')!r}"
else:
    print("Google recognised the test speech correctly over HTTPS (raw PCM, no FLAC).")
    sys.exit(0)

if strict:
    sys.exit(problem)
print(f"::warning::{problem}")
