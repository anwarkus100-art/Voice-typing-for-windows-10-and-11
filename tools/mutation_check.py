"""Mutation check: prove the tests really catch bugs (Rizo Reader practice, 2026-11-19).

Injects one deliberate bug at a time into the real code, runs pytest and expects RED,
then restores the file. Fails if any bug goes unnoticed. Run: python tools/mutation_check.py
"""

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
# Some names hold Bangla; the Windows CI console (cp1252) cannot print it and would stop the check.
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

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
        "bangla_voice/google_speech.py",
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
    (
        "GPL FLAC encoding comes back (T1.10)",
        "bangla_voice/google_speech.py",
        'return {"Content-Type": f"audio/l16; rate={rate}"}',
        'return {"Content-Type": f"audio/x-flac; rate={rate}"}',
    ),
    (
        "Word formatting on the clipboard destroyed by paste (fix log #7)",
        "bangla_voice/inserter.py",
        "(count > 0 and (has_rich or not has_text))",
        "(count > 0 and not has_text)",
    ),
    (
        "panel opens off-screen at a stale saved spot (T1.09)",
        "bangla_voice/panel_layout.py",
        "if on_screen(x + width // 2, y + height // 2):",
        "if True:",
    ),
    (
        "every click drags the panel (T1.09)",
        "bangla_voice/panel_layout.py",
        "return max(abs(dx), abs(dy)) >= threshold",
        "return max(abs(dx), abs(dy)) >= 0",
    ),
    (
        "mistyped bKash number shown to users (ADR-008)",
        "bangla_voice/support.py",
        're.compile(r"01[3-9][0-9]{8}")',
        're.compile(r"[0-9]+")',
    ),
    (
        "mic click on the waiting panel does nothing (T1.14)",
        "bangla_voice/panel_layout.py",
        '    if not session_active:\n        return "start"',
        "    if not session_active:\n        return None",
    ),
    (
        "waiting panel keeps a 50 ms timer running (T1.14, CPU)",
        "bangla_voice/panel_layout.py",
        'ANIMATED_STATES = ("listening", "hearing")',
        'ANIMATED_STATES = ("listening", "hearing", "idle", "processing")',
    ),
    (
        "failed translation loses what was said (T1.11, R22)",
        "bangla_voice/engine.py",
        "            except Exception as exc:  # TranslationError, or anything odd: never lose what was said",
        "            except ZeroDivisionError as exc:",
    ),
    (
        "spoken commands translated as words (T1.11)",
        "bangla_voice/translator.py",
        'prepared = tidy_spacing(apply_voice_commands(raw, "bn"))',
        "prepared = raw",
    ),
    (
        "text for translation sent over plain http (T1.11)",
        "bangla_voice/translator.py",
        'TRANSLATE_ENDPOINT = "https://',
        'TRANSLATE_ENDPOINT = "http://',
    ),
    (
        "two sessions open the microphone at once (fix log #8)",
        "bangla_voice/engine.py",
        "_MIC_LOCK = threading.Lock()",
        "_MIC_LOCK = threading.Semaphore(2)",
    ),
    (
        "Google's lowercase 'i eat rice' typed as is (T1.11)",
        "bangla_voice/translator.py",
        'text = _LONE_I.sub("I", english.strip())',
        "text = english.strip()",
    ),
    (
        "About link opens a plain http page (T1.16)",
        "bangla_voice/about.py",
        'return parts.scheme == "https" and',
        'return parts.scheme in ("https", "http") and',
    ),
    (
        "panel switch turns on translation for English speech (T1.16)",
        "bangla_voice/settings.py",
        'if not settings["language"].startswith("bn") or settings["translate_en"] == on:',
        'if settings["translate_en"] == on:',
    ),
    (
        "settings window opens while the user speaks: words typed into it (T1.16)",
        "bangla_voice/panel_layout.py",
        'return "after_session" if session_active else "open"',
        'return "open"',
    ),
    (
        "the › row opens above the top of the screen (T1.16)",
        "bangla_voice/panel_layout.py",
        "return bar_y - drawer_height >= area_top",
        "return True",
    ),
    (
        "the bar jumps when the › row opens (T1.16)",
        "bangla_voice/panel_layout.py",
        "return (x, y + drawer_height) if expanded and above else (x, y)",
        "return (x, y)",
    ),
    (
        "a word said at once is lost in the noise measurement (T1.19, fix log #9)",
        "bangla_voice/segmenter.py",
        "        if not any(voiced):\n            return []",
        "        if True:\n            return []",
    ),
    (
        "noise measured from the median again: a quick word raises the threshold (fix log #9)",
        "bangla_voice/segmenter.py",
        "noise = sorted(levels)[len(levels) // 4]",
        "noise = sorted(levels)[len(levels) // 2]",
    ),
    (
        "a lone short word gets no silence around it (T1.19)",
        "bangla_voice/audio_prep.py",
        "    if have >= want:\n        return pcm",
        "    if True:\n        return pcm",
    ),
    (
        "a quiet phrase is amplified without a limit (T1.19)",
        "bangla_voice/audio_prep.py",
        "gain = min(MAX_GAIN, TARGET_PEAK / peak)",
        "gain = TARGET_PEAK / peak",
    ),
    (
        "the voice filter state is lost between chunks: clicks every 32 ms (T1.19)",
        "bangla_voice/audio_prep.py",
        "        self._x1, self._x2, self._y1, self._y2 = x1, x2, y1, y2",
        "        pass",
    ),
    (
        "the microphone hears hum and rumble again: no voice filter (T1.19)",
        "bangla_voice/engine.py",
        "data = voice.process(source.stream.read(source.CHUNK))",
        "data = source.stream.read(source.CHUNK)",
    ),
    (
        "a clear word Google missed makes the mic less sensitive, no 'আবার বলুন' (T1.19)",
        "bangla_voice/engine.py",
        'if getattr(audio, "voiced_seconds", 0.0) >= UNCLEAR_MIN_VOICED:',
        "if False:",
    ),
    (
        "the arrow next to ✕ points the wrong way (T1.17)",
        "bangla_voice/panel_layout.py",
        "    return not expanded",
        "    return expanded",
    ),
    (
        "the mic is the old blue, not orange (T1.17)",
        "bangla_voice/panel_layout.py",
        'MIC_COLOR = "#ca5010"',
        'MIC_COLOR = "#0067c0"',
    ),
    (
        "বাং ⇄ EN turns on translation for English speech (T1.18)",
        "bangla_voice/panel_layout.py",
        "    if not available:\n        return None\n    return not on",
        "    return not on",
    ),
    (
        "'শুনছি…' shown before the microphone is open: the first word is lost (T1.25)",
        "bangla_voice/engine.py",
        '        heard = False  # "শুনছি…" only once the microphone really delivers sound (T1.25)',
        '        self._post(("state", session.id, "listening"))\n        heard = True',
    ),
    (
        "the mic is orange while it is still starting (T1.25)",
        "bangla_voice/panel_layout.py",
        '    if state in ("idle", "opening"):',
        '    if state == "idle":',
    ),
    (
        "the sound system restarts on every Ctrl + Alt: slow start, first word lost (T1.25)",
        "bangla_voice/engine.py",
        "                stream = pa.open(\n",
        "                self._pa = None\n                stream = pa.open(\n",
    ),
    (
        "a microphone plugged in later is never found (T1.25, R29)",
        "bangla_voice/engine.py",
        "            except Exception:\n                self.reset()\n                if attempt == 2:",
        "            except Exception:\n                if attempt in (1, 2):",
    ),
    (
        "✕ jumps into the row even when the row opens below the bar (T1.21)",
        "bangla_voice/panel_layout.py",
        "    return expanded and above",
        "    return expanded",
    ),
    (
        "the odd gap right of ✕ comes back (T1.21)",
        "bangla_voice/panel_layout.py",
        "CLOSE_RIGHT_GAP = 3",
        "CLOSE_RIGHT_GAP = 8",
    ),
    (
        "বাং ⇄ EN loses its rounded corners (T1.21)",
        "bangla_voice/panel_art.py",
        "radius=radius * s, fill=fill)",
        "radius=0, fill=fill)",
    ),
    (
        "the welcome window pops up for every user after an update (T1.24)",
        "bangla_voice/settings.py",
        '    return not settings["first_run_done"]',
        "    return True",
    ),
    (
        "update news repeated on every check (T1.22)",
        "bangla_voice/updates.py",
        "    return is_newer(update.version, local) and update.version != already_told",
        "    return is_newer(update.version, local)",
    ),
    (
        "update file read every day instead of every 7 days (T1.22)",
        "bangla_voice/updates.py",
        "CHECK_EVERY = 7 * 24 * 3600",
        "CHECK_EVERY = 24 * 3600",
    ),
    (
        "the update file can send users to any website (T1.22)",
        "bangla_voice/updates.py",
        '    return parts.scheme == "https" and parts.hostname in ALLOWED_HOSTS and parts.port is None',
        '    return parts.scheme == "https" and bool(parts.hostname)',
    ),
    (
        "versions compared as text: 1.10.0 looks older than 1.9.0 (T1.22)",
        "bangla_voice/updates.py",
        "    return version_tuple(remote) > version_tuple(local)",
        "    return remote > local",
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
