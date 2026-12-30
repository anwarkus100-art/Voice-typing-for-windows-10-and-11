"""Mutation check: prove the tests really catch bugs (Rizo Reader practice, 2026-11-19).

Injects one deliberate bug at a time into a copy of the code, runs pytest there and expects RED.
Fails if any bug goes unnoticed. Each processor works on its own copy, so the real files are never
touched and the check stays quick. Run: python tools/mutation_check.py [words]
With words, only the bugs whose name holds one of them (while working on them; CI always runs all).
"""

import os
import pathlib
import queue
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
# Some names hold Bangla; the Windows CI console (cp1252) cannot print it and would stop the check.
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

MUTATIONS = [
    (
        "Tk tears a word of a long line again (T1.44, fix log #14)",
        "bangla_voice/look.py",
        "len(longer.encode()) > TK_PIECE or measure(longer) > width",
        "measure(longer) > width",
    ),
    (
        "the app hides that translated text leaves the computer (T1.41)",
        "bangla_voice/about.py",
        "অনুবাদ চালু থাকলে লেখাটাও সার্ভারে যায়। ",
        "",
    ),
    (
        "phrase pause ignored",
        "bangla_voice/segmenter.py",
        "self._silent_run * self.chunk_seconds >= self.timing.pause_seconds - 1e-9",
        "self._silent_run * self.chunk_seconds > self.timing.pause_seconds + 1.0",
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
        "(BUTTON_DRAG_THRESHOLD if on_button else DRAG_THRESHOLD) * scale",
        "0",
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
        "a quick word is measured as noise and raises the threshold (fix log #9)",
        "bangla_voice/voice_detect.py",
        "NOISE_SECONDS, NOISE_SHARE = 3.0, 0.10",
        "NOISE_SECONDS, NOISE_SHARE = 3.0, 0.60",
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
        "            data = clean.process(data)\n            if not heard:",
        "            if not heard:",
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
        "the panel is as big as before (T1.39)",
        "bangla_voice/panel_layout.py",
        "WIDTH, HEIGHT = 204, 42",
        "WIDTH, HEIGHT = 240, 56",
    ),
    (
        "the longest word no longer fits next to EN (T1.39)",
        "bangla_voice/panel_layout.py",
        "BUTTON_WIDTH, BUTTON_HEIGHT = 24, 28",
        "BUTTON_WIDTH, BUTTON_HEIGHT = 30, 28",
    ),
    (
        "the app looks for a new version only once a week (T1.40)",
        "bangla_voice/updates.py",
        "CHECK_EVERY = 24 * 3600",
        "CHECK_EVERY = 7 * 24 * 3600",
    ),
    (
        "news from anybody's GitHub page is believed (T1.40)",
        "bangla_voice/updates.py",
        'return path.startswith(f"/{REPOSITORY}/") and ".." not in path',
        "return True",
    ),
    (
        "a changed or foreign program is installed (T1.40, R39)",
        "bangla_voice/self_update.py",
        "    if digest.hexdigest() != sha256:",
        "    if False:",
    ),
    (
        "a file changed on the computer after the download is installed (T1.40)",
        "bangla_voice/self_update.py",
        "        if sha256_of(new) != ready.sha256:",
        "        if False:",
    ),
    (
        "the download may come from any site (T1.40)",
        "bangla_voice/self_update.py",
        "        if not _is_source(newurl):",
        "        if False:",
    ),
    (
        "a program of another version is installed (T1.40)",
        "bangla_voice/self_update.py",
        ' or said.get("version") != version:',
        ":",
    ),
    (
        "an old version replaces a newer one (T1.40)",
        "bangla_voice/self_update.py",
        "if not update.sha256 or not updates.is_newer(update.version):",
        "if not update.sha256:",
    ),
    (
        "a version that does not work here is downloaded every day (T1.40)",
        "bangla_voice/self_update.py",
        'return asked or settings["update_failed"] != update.version',
        "return True",
    ),
    (
        "who switched updates off in 1.7.0 never gets a new version again (T1.45)",
        "bangla_voice/settings.py",
        '    "update_last_check": 0,',
        '    "update_check": True,\n    "update_last_check": 0,',
    ),
    (
        "the panel leaves the screen although nobody asked for it (T1.46, ADR-031)",
        "bangla_voice/settings.py",
        '    "hide_when_done": False,',
        '    "hide_when_done": True,',
    ),
    (
        "the panel hides although the switch is off (T1.46)",
        "bangla_voice/panel_layout.py",
        "        if not enabled:\n",
        "        if False:\n",
    ),
    (
        "the panel hides while the user already speaks again (T1.46)",
        "bangla_voice/panel_layout.py",
        "    def session_started(self) -> None:\n        self._at = None",
        "    def session_started(self) -> None:\n        pass",
    ),
    (
        "the panel slips away from under the mouse (T1.46)",
        "bangla_voice/panel_layout.py",
        "if self._at is None or mouse_on_panel or",
        "if self._at is None or",
    ),
    (
        "the panel hides before the error word was read (T1.46)",
        "bangla_voice/panel_layout.py",
        "}.get(ended, flash_left)",
        "}.get(ended, 0.0)",
    ),
    (
        "Esc held a moment too long reaches the user's app (T1.48, fix log #15)",
        "bangla_voice/winhook.py",
        "if repeat or self.capture_keys:",
        "if self.capture_keys:",
    ),
    (
        "after a lost key release the next Enter does nothing (T1.48, fix log #15)",
        "bangla_voice/winhook.py",
        "repeat = last is not None and now - last < HELD_SECONDS",
        "repeat = last is not None",
    ),
    (
        "the tray icon has another colour than the app (T1.48)",
        "bangla_voice/icon.py",
        "fill=MIC_COLOR)",
        'fill="#1a7f55")',
    ),
    (
        "the app goes away for an update while the user speaks (T1.40)",
        "bangla_voice/self_update.py",
        "return not speaking and not window_open and",
        "return not window_open and",
    ),
    (
        "the new version takes itself for a part of the old one and ends (T1.40)",
        "bangla_voice/self_update.py",
        '    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"\n',
        "",
    ),
    (
        "the app is gone when the new version does not start (T1.40)",
        "bangla_voice/self_update.py",
        'going back to %s", ready.version, __version__)\n    _put_back(exe)',
        'going back to %s", ready.version, __version__)',
    ),
    (
        "half an update stays behind when the exe is locked (T1.40)",
        "bangla_voice/self_update.py",
        "        except OSError:\n            _rename(old, exe)\n            raise",
        "        except OSError:\n            raise",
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
        "radius=radius * s, fill=255)",
        "radius=0, fill=255)",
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
        "the update file can send users to any website (T1.22)",
        "bangla_voice/updates.py",
        "or parts.hostname not in ALLOWED_HOSTS or",
        "or",
    ),
    (
        "versions compared as text: 1.10.0 looks older than 1.9.0 (T1.22)",
        "bangla_voice/updates.py",
        "    return version_tuple(remote) > version_tuple(local)",
        "    return remote > local",
    ),
    (
        "noise that starts while the user speaks keeps the session open for ever (T1.27, fix log #10)",
        "bangla_voice/voice_detect.py",
        "        self._levels.append(level)",
        "        if not self._on:\n            self._levels.append(level)",
    ),
    (
        "the speech model is ignored: a fan counts as speech (T1.27)",
        "bangla_voice/voice_detect.py",
        "        if voice is None:\n            ratio",
        "        if True:\n            ratio",
    ),
    (
        "a television in the background counts as the user (T1.27)",
        "bangla_voice/voice_detect.py",
        "speech = self._on and level > own",
        "speech = self._on",
    ),
    (
        "one knock on the desk makes the user's own voice 'too quiet' (T1.27)",
        "bangla_voice/voice_detect.py",
        "OWN_SECONDS, OWN_SHARE, OWN_MIN_SECONDS = 8.0, 0.90, 0.5",
        "OWN_SECONDS, OWN_SHARE, OWN_MIN_SECONDS = 8.0, 1.0, 0.5",
    ),
    (
        "voices all around without a pause keep the microphone open (T1.27)",
        "bangla_voice/segmenter.py",
        "if self.elapsed - self._last_breath_at >= self.timing.breathless_limit - 1e-9:",
        "if False:",
    ),
    (
        "only a weaker voice goes on, and the session with it (T1.27)",
        "bangla_voice/segmenter.py",
        "if self.elapsed - self._last_strong_at >= self.timing.silence_timeout - 1e-9:",
        "if False:",
    ),
    (
        "no 5-minute limit (owner, ADR-020)",
        "bangla_voice/segmenter.py",
        "if self.elapsed >= self.timing.session_limit - 1e-9:",
        "if False:",
    ),
    (
        "words said just before the session's end are thrown away (T1.27)",
        "bangla_voice/segmenter.py",
        "return [self._close_phrase(), (kind,)]",
        "return [(kind,)]",
    ),
    (
        "the app stops working when the speech model fails (T1.27, R32)",
        "bangla_voice/engine.py",
        "            except Exception:  # never lose the session over it",
        "            except ZeroDivisionError:",
    ),
    (
        "the microphone chosen in Settings is not used (T1.27)",
        "bangla_voice/engine.py",
        'return {"input_device_index": index}',
        "return {}",
    ),
    (
        "an unplugged chosen microphone means no dictation at all (T1.27)",
        "bangla_voice/engine.py",
        "        if index is None:\n",
        '        if index is None:\n            raise OSError("no such microphone")\n',
    ),
    (
        "Ctrl + Alt waits for the microphone test to end (T1.27)",
        "bangla_voice/engine.py",
        "        self.stop_test()  # the user speaks now: the test gives the microphone back\n",
        "",
    ),
    (
        "a net hiccup loses the phrase (T1.28)",
        "bangla_voice/engine.py",
        "        return google_speech.recognize(audio, session.language, RETRY_TIMEOUT)",
        '        raise sr.RequestError("no second try")',
    ),
    (
        "a refusal by Google is asked again (T1.28)",
        "bangla_voice/engine.py",
        "return not (isinstance(code, int) and 400 <= code < 500)",
        "return True",
    ),
    (
        "Esc waits for the second try (T1.28)",
        "bangla_voice/engine.py",
        "session.cancelled.wait(RETRY_WAIT)",
        "time.sleep(RETRY_WAIT)",
    ),
    (
        "'মুখে দাড়ি আছে' typed as 'মুখে। আছে' (T1.29, fix log #11)",
        "bangla_voice/text_processing.py",
        "return bool(after) and (_starts(before, _BEARD_BEFORE) or _starts(after, _BEARD_AFTER))",
        "return False",
    ),
    (
        "a full stop said as দাড়ি at the end becomes a word (T1.29)",
        "bangla_voice/text_processing.py",
        "return bool(after) and (",
        "return (",
    ),
    (
        "dictated text is kept in Win + V (T1.30)",
        "bangla_voice/inserter.py",
        'winapi.set_private_clipboard(text.replace("\\n", "\\r\\n"))',
        "pyperclip.copy(text)",
    ),
    (
        "a crash while saving empties the settings",
        "bangla_voice/settings.py",
        'new = path.with_name(path.name + ".new")',
        "new = path",
    ),
    ("a library version is not pinned (T1.31)", "requirements.txt", "PyAudio==", "PyAudio>="),
    (
        "glass although Windows' transparency effects are off (T1.26, R30)",
        "bangla_voice/panel_layout.py",
        "return GLASS_ALPHA if transparency_effects else 1.0",
        "return GLASS_ALPHA",
    ),
    (
        "the glass is so clear that words are hard to read (T1.26)",
        "bangla_voice/panel_layout.py",
        "GLASS_ALPHA = 0.86",
        "GLASS_ALPHA = 0.7",
    ),
    (
        "the panel's word can be clicked, so the panel cannot be dragged (T1.26)",
        "bangla_voice/panel_layout.py",
        'if name not in ("word", "badge") and left',
        "if left",
    ),
    (
        "'not heard' and 'too soft' told apart wrongly in the microphone test (T1.27)",
        "bangla_voice/mic_test.py",
        "if self.gate.own_level < WEAK_VOICE:",
        "if False:",
    ),
    (
        "a microphone that stops delivering sound hangs the session (T1.36, fix log #12)",
        "bangla_voice/engine.py",
        "            elif time.monotonic() - last_sound > (STALL_SECONDS if self._heard else FIRST_SOUND_SECONDS):",
        "            elif False:",
    ),
    (
        "asking PortAudio for more sound than it has (T1.36)",
        "bangla_voice/engine.py",
        "parts.append(self._stream.read(min(ready, size), exception_on_overflow=False))",
        "parts.append(self._stream.read(size, exception_on_overflow=False))",
    ),
    (
        "words said before the microphone went silent are lost (T1.36)",
        "bangla_voice/engine.py",
        "                self._send_tail(seg, source, audio_q)  # what was already said still gets typed\n",
        "",
    ),
    (
        "words are lost when Windows reports that the microphone is gone (T1.36)",
        "bangla_voice/engine.py",
        "        except OSError as exc:  # Windows says so itself",
        "        except ZeroDivisionError as exc:  # Windows says so itself",
    ),
    (
        "Esc and Enter wait for a silent microphone (T1.36)",
        "bangla_voice/engine.py",
        "            elif self.stopped():",
        "            elif False:",
    ),
    (
        "opening Settings restarts the sound system (T1.37)",
        "bangla_voice/engine.py",
        "                    if fresh:\n",
        "                    if True:\n",
    ),
    (
        "a microphone plugged in meanwhile is not noticed (T1.37)",
        "bangla_voice/engine.py",
        "if self._pa is not None and now != self._known:",
        "if False:",
    ),
    (
        "the microphone library talks to the sound drivers (T1.37)",
        "tools/build_pyaudio.py",
        '"PA_USE_WDMKS": "OFF"',
        '"PA_USE_WDMKS": "ON"',
    ),
    (
        "an event that comes while the window is being woken is forgotten (T1.38)",
        "bangla_voice/wake.py",
        "                self._wake()\n",
        "                self._wake()\n                self._events.arrived.clear()\n",
    ),
    (
        "events before the window is ready are dropped (T1.38)",
        "bangla_voice/wake.py",
        "                self._events.arrived.set()\n            except Exception",
        "            except Exception",
    ),
    (
        "a slightly shaky click on › is lost (T1.34, fix log #13)",
        "bangla_voice/panel_layout.py",
        "BUTTON_DRAG_THRESHOLD = 12",
        "BUTTON_DRAG_THRESHOLD = 4",
    ),
    (
        "a double click opens the row and closes it again (T1.34)",
        "bangla_voice/panel_layout.py",
        "return name == last and seconds < DOUBLE_CLICK_SECONDS",
        "return False",
    ),
    (
        "the help promises a sign that is not typed (T1.35)",
        "bangla_voice/about.py",
        '("বিস্ময়সূচক", "!"),',
        '("বিস্ময়সূচক", "‼"),',
    ),
    (
        "the dot after BD is back (T1.33)",
        "bangla_voice/about.py",
        'COMPANY = "A&R Solution BD"',
        'COMPANY = "A&R Solution BD."',
    ),
]


def run_one(name: str, rel: str, old: str, new: str, copies: "queue.Queue[pathlib.Path]") -> tuple[str, bool]:
    copy = copies.get()
    path = copy / rel
    original = path.read_text(encoding="utf-8")
    try:
        path.write_text(original.replace(old, new, 1), encoding="utf-8")
        # The module's own tests first: they usually stop at the bug at once. Then all the others.
        own = f"tests/test_{pathlib.Path(rel).stem}.py"
        first = [own] if (copy / own).exists() else []
        command = [sys.executable, "-B", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *first, "tests"]
        try:
            caught = subprocess.run(command, cwd=copy, capture_output=True, timeout=90).returncode != 0  # noqa: S603
        except subprocess.TimeoutExpired:  # e.g. a session that never ends: the tests hang, so it is noticed
            caught = True
        return f"{'RED (caught)' if caught else 'GREEN (MISSED)':15} {name}", caught
    finally:
        path.write_text(original, encoding="utf-8")
        copies.put(copy)


def main() -> int:
    words = sys.argv[1:]
    bugs = [bug for bug in MUTATIONS if not words or any(word in bug[0] for word in words)]
    gone = [(name, rel) for name, rel, old, _new in MUTATIONS if old not in (ROOT / rel).read_text(encoding="utf-8")]
    if gone:  # said at once, not after all the others have run
        print(*(f"ANCHOR MISSING  {name} ({rel}) - update tools/mutation_check.py" for name, rel in gone), sep="\n")
        return 1
    workers = min(os.cpu_count() or 1, 8)
    with tempfile.TemporaryDirectory() as folder:
        copies: queue.Queue[pathlib.Path] = queue.Queue()
        skip = shutil.ignore_patterns(".git", "__pycache__", "build", "dist", ".*_cache", ".venv", "venv")
        for i in range(workers):
            shutil.copytree(ROOT, pathlib.Path(folder) / str(i), ignore=skip)
            copies.put(pathlib.Path(folder) / str(i))
        clean = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
            cwd=pathlib.Path(folder) / "0",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if clean.returncode != 0:  # otherwise every bug would seem to be caught
            print(clean.stdout[-3000:])
            print("The tests fail even without a deliberate bug.")
            return 1
        with ThreadPoolExecutor(workers) as pool:
            results = []
            for line, caught in pool.map(lambda bug: run_one(*bug, copies), bugs):
                print(line, flush=True)
                results.append(caught)
    print(f"\n{sum(results)}/{len(bugs)} deliberate bugs caught by the tests.")
    return 0 if results and all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
