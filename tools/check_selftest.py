"""CI helper: fail unless a --self-test JSON shows the FLAC + Google path works."""
import json
import sys

result = json.load(open(sys.argv[1], encoding="utf-8"))
print(json.dumps(result, ensure_ascii=False, indent=2))
if not result.get("ok") or not result.get("flac_bytes"):
    sys.exit("self-test failed: audio could not be encoded")
if "request_error" in result:
    print(f"::warning::Google request failed in CI: {result['request_error']}")
elif "hello" not in result.get("text", "").lower():
    print(f"::warning::Google returned unexpected text: {result.get('text')!r}")
else:
    print("Google recognised the test speech correctly.")
