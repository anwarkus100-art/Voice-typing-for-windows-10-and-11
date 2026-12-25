"""Make the ``update.json`` that belongs to an exe (T1.40): python tools/make_update_json.py dist/Baklipi.exe out.json

It is ``docs/website/baklipi/update.json`` with the exe's SHA-256. CI makes it together with the exe, so the
fingerprint always fits. The owner uploads it to https://arsolutionbd.com/baklipi/update.json *after* the exe is in
the GitHub Release of that version.
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bangla_voice import __version__, self_update, updates


def make(exe: pathlib.Path, out: pathlib.Path) -> updates.Update:
    source = ROOT / "docs" / "website" / "baklipi" / "update.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    data["sha256"] = self_update.sha256_of(exe)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    update = updates.parse(text)
    if update is None or update.version != __version__ or not update.sha256:
        raise SystemExit(f"{source} is not a good update file for version {__version__}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return update


if __name__ == "__main__":
    print(make(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])))
