# CLAUDE.md

Guidance for Claude working in this repository.

## Project

**Bangla Voice Typing for Windows 10/11.** Windows' built-in voice typing (`Win+H`) has no Bangla,
so this app fills that gap. It runs in the system tray; **Ctrl + Alt** opens a small floating panel.
The user speaks, each phrase is typed into the focused app after a ~1 s pause, and the session ends
after 5 s of silence, or on Enter (finish) or Esc (cancel). It behaves like Gboard voice typing.
Engine: Google's free web speech API. The roadmap and the reasoning behind the timings are in
`PLAN.md`; keep its checkboxes up to date when you finish a phase item.

The owner communicates in **Bangla**. Reply in Bangla unless asked otherwise. Code, identifiers and
commit messages stay in English. User-facing UI strings are Bangla, with English in parentheses
where helpful.

## Layout

| Path | Role |
|---|---|
| `bangla_voice/app.py` | Controller: Tk main loop, event dispatch, session lifecycle, `--self-test` entry |
| `bangla_voice/segmenter.py` | **Pure.** VAD and phrase cutting, initial/silence timeouts (`Timing`) |
| `bangla_voice/chord.py` | **Pure.** Ctrl+Alt chord state machine |
| `bangla_voice/text_processing.py` | **Pure.** Spoken punctuation commands, spacing, Bangla digits |
| `bangla_voice/settings.py` | **Pure.** `settings.json` load/sanitize/save, `timing_from()` |
| `bangla_voice/engine.py` | Capture thread (mic → Segmenter) and recognition thread (Google) per session |
| `bangla_voice/winhook.py` | `WH_KEYBOARD_LL` hook: chord detection, swallows Enter/Esc during a session |
| `bangla_voice/winapi.py` | ctypes Win32 wrappers (SendInput, window styles, mutex…); no-ops off Windows |
| `bangla_voice/inserter.py` | `Typist` thread: clipboard paste or Unicode typing; `ForegroundTracker` |
| `bangla_voice/panel.py` | Floating no-focus Tk panel |
| `bangla_voice/tray.py`, `icon.py`, `autostart.py` | pystray menu, Pillow icon, HKCU Run key |
| `bangla_voice/selftest.py` | `--self-test in.wav out.json`: FLAC + Google path check used by CI |
| `hooks/hook-speech_recognition.py` | PyInstaller hook: bundle only `flac-win32.exe` and `version.txt` |
| `tools/windows_smoke_test.py` | Windows-only smoke test run in CI |
| `.github/workflows/build.yml` | Windows CI: tests, smoke test, self-test of source and exe, startup check, artifact, release on `v*` tags |

## Commands

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests          # pure modules + struct layouts; runs on Linux
python tools/windows_smoke_test.py # Windows only
python -m bangla_voice             # run the app (Windows only)
```

After pushing, check the Windows CI run (GitHub Actions) and its logs. CI is the only place the
Windows-specific code actually executes.

## Constraints and gotchas

- **The dev container is Linux with no tkinter, microphone or display.** GUI, hook, audio and
  insertion code cannot run here. Put logic in the pure modules and unit-test it. Verify the rest
  through Windows CI. Tell the owner plainly what has not been tested on a real laptop with a real
  microphone.
- **Threads:** only the Tk thread touches widgets. The hook, tray, capture, recognition and typist
  threads only `put` tuples on `App.events`. Engine events carry a session id; drop stale ones.
- **The keyboard hook callback must return fast.** Windows silently unhooks slow hooks. Never block
  or call SendInput inside it; use another thread. Ignore `LLKHF_INJECTED` events, which include
  our own Ctrl+V and mask key.
- **Hotkey:** Ctrl+Alt fires on hold (0.25 s) or tap, never when another key joins in. Avoid
  `Ctrl+Shift` and `Alt+Shift`, which switch layouts for Avro/Bijoy users. Keep the `VK 0xE8` mask
  key so releasing Alt doesn't open menus.
- **SendInput:** `INPUT` must include the `MOUSEINPUT` union member (sizeof 40 on x64), or
  SendInput silently fails.
- **Normalise Bangla text with NFC** before comparing. Don't use `\b` for Bangla, because vowel
  signs aren't `\w`; use the `(?<!\S)…(?!\S)` boundaries in `text_processing.py`.
- **Prefer clipboard paste** for Bangla. Restore the previous clipboard text, and never destroy
  non-text clipboard content (fall back to typing).
- **Google free API:** unofficial, so always set `operation_timeout`. It is the only engine for now;
  keep it behind `engine.py` so it can be swapped out.
- **Packaging:** the stock PyInstaller hook bundles 38 MB of pocketsphinx data. Our hook in
  `hooks/` must stay, and must keep `version.txt` (speech_recognition reads it at import) and
  `flac-win32.exe`.
- **Windowed exe has no stdout/stderr.** Log to `%APPDATA%\BanglaVoiceTyping\app.log`; never `print`.
- **Elevated apps** can't receive input from a non-elevated process (UIPI). Expected, not a bug.
- **Never commit API keys.**

## Conventions

- Keep pure modules free of OS-specific imports, and add tests for every behaviour change (timings,
  chord rules, voice commands).
- New runtime dependencies go in `requirements.txt`; dev/build-only ones go in `requirements-dev.txt`.
- Keep `.bat` files with CRLF line endings.
