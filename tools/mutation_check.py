"""Mutation check: prove the tests really catch bugs (Rizo Reader practice, 2026-11-19).

Injects one deliberate bug at a time into the real code, runs pytest and expects RED,
then restores the file. Fails if any bug goes unnoticed. Run: python tools/mutation_check.py
"""

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

MUTATIONS = [
    (
        "phrase pause ignored",
        "bangla_voice/segmenter.py",
        "if self._silent_run * self.chunk_seconds >= self.timing.pause_seconds - 1e-9:",
        "if self._silent_run * self.chunk_seconds > self.timing.pause_seconds + 1.0:",
    ),
    (
        "auto-stop never fires",
        "bangla_voice/segmenter.py",
        "expired = self.elapsed - self._last_speech_at >= self.timing.silence_timeout - 1e-9",
        "expired = False",
    ),
    (
        "Ctrl+Alt+Del starts dictation",
        "bangla_voice/chord.py",
        "            if self._active and not self._spoiled:\n                self._spoiled = True",
        "            if False:\n                self._spoiled = True",
    ),
    (
        "Bangla NFC normalisation removed",
        "bangla_voice/text_processing.py",
        'return unicodedata.normalize("NFC", text)',
        "return text",
    ),
    (
        "voice sent over plain http",
        "bangla_voice/engine.py",
        'GOOGLE_ENDPOINT = "https://www.google.com',
        'GOOGLE_ENDPOINT = "http://www.google.com',
    ),
    (
        "bad settings not clamped",
        "bangla_voice/settings.py",
        "result[key] = float(min(max(value, low), high))",
        "result[key] = float(value)",
    ),
    (
        "unexpected error leaves session stuck (fix log #5)",
        "bangla_voice/engine.py",
        "                except Exception as exc:  # RequestError, OSError, IncompleteRead, bad JSON…",
        "                except (sr.RequestError, OSError) as exc:",
    ),
    (
        "Esc does not stop queued text (fix log #6)",
        "bangla_voice/inserter.py",
        "if not is_cancelled():",
        "if True:",
    ),
]


def main() -> int:
    missed = []
    for name, rel, old, new in MUTATIONS:
        path = ROOT / rel
        original = path.read_text(encoding="utf-8")
        if old not in original:
            print(f"ANCHOR MISSING  {name} ({rel}) - update tools/mutation_check.py")
            missed.append(name)
            continue
        path.write_text(original.replace(old, new, 1), encoding="utf-8")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
        finally:
            path.write_text(original, encoding="utf-8")
        caught = result.returncode != 0
        print(f"{'RED (caught)' if caught else 'GREEN (MISSED)':15} {name}")
        if not caught:
            missed.append(name)
    print(f"\n{len(MUTATIONS) - len(missed)}/{len(MUTATIONS)} deliberate bugs caught by the tests.")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
