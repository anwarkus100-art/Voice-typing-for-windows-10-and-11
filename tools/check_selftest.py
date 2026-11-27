"""CI helper: fail unless a --self-test JSON shows the FLAC + HTTPS Google path works.

Set STRICT_GOOGLE=1 (the weekly scheduled run does) to also fail when Google
does not answer correctly: early warning that the free API changed (risk R2).
"""

import json
import os
import sys

result = json.load(open(sys.argv[1], encoding="utf-8"))
print(json.dumps(result, ensure_ascii=False, indent=2))
strict = os.environ.get("STRICT_GOOGLE") == "1"

if not result.get("ok") or not result.get("flac_bytes"):
    sys.exit("self-test failed: audio could not be encoded")
if not str(result.get("endpoint", "")).startswith("https://"):
    sys.exit("self-test failed: voice would be sent without HTTPS")

if "request_error" in result:
    problem = f"Google request failed: {result['request_error']}"
elif "hello" not in result.get("text", "").lower():
    problem = f"Google returned unexpected text: {result.get('text')!r}"
else:
    print("Google recognised the test speech correctly over HTTPS.")
    sys.exit(0)

if strict:
    sys.exit(problem)
print(f"::warning::{problem}")
