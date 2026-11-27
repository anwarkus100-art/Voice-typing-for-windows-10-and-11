# CLAUDE.md

Guidance for Claude working in this repository.

## Project

**Bangla Voice Typing for Windows 10/11.** Windows' built-in voice typing (`Win+H`) has no Bangla,
so this app fills that gap. A hotkey opens a small voice typing panel. The user speaks Bangla or
English, and the recognised text is inserted into whichever app has focus. The roadmap is in
`PLAN.md`; keep its checkboxes up to date when you finish a phase item.

The owner communicates in **Bangla**. Reply in Bangla unless asked otherwise. Code, identifiers and
commit messages stay in English. User-facing UI strings are Bangla, with English in parentheses
where helpful.

## Layout

| Path | Role |
|---|---|
| `bangla_voice/text_processing.py` | Pure functions: spoken punctuation commands, spacing, Bangla digits. No Windows imports; fully unit-tested |
| `bangla_voice/engine.py` | Microphone capture (`listen_in_background`) plus a worker thread calling Google's free web speech API (`recognize_google`) |
| `bangla_voice/inserter.py` | Puts text into the focused window: clipboard + Ctrl+V (default) or Unicode keystrokes. `ForegroundTracker` restores the target window |
| `bangla_voice/app.py` | Tkinter UI, global hotkey (`keyboard` lib), settings in `%APPDATA%\BanglaVoiceTyping\settings.json` |
| `run.pyw` | Entry point for double-click use and PyInstaller |
| `*.bat` | Windows install / run / build helpers (CRLF line endings) |
| `.github/workflows/build.yml` | Runs tests and builds `BanglaVoiceTyping.exe` on `windows-latest` |

## Commands

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests          # works on Linux; only text_processing is tested here
python -m bangla_voice             # run the app (Windows only)
```

## Constraints and gotchas

- **The dev container is Linux with no tkinter, microphone or display.** GUI, hotkey, audio and
  insertion code cannot be run here. Verify it through the Windows CI job, and say plainly to the
  owner what was not tested on a real machine.
- **Tkinter is not thread-safe.** Background threads (audio, recognition, hotkey callbacks) must
  only push events onto `App.events`; the UI thread drains it in `_pump()`.
- **Normalise Bangla text with NFC** before comparing (e.g. `ড়` can be U+09DC or `ড` + nukta).
  Python's `\b` is unreliable for Bangla because vowel signs aren't `\w`; use the `(?<!\S)…(?!\S)`
  boundary pattern used in `text_processing.py`.
- **Prefer clipboard paste** for inserting Bangla; per-key typing can break conjuncts in some apps.
  Always restore the previous clipboard.
- **Hotkeys:** avoid `Ctrl+Shift` and `Alt+Shift` holds, because they switch keyboard layouts
  (Avro/Bijoy users). When Alt is part of a hold hotkey, send a mask key (`VK 0xE8`) before release
  so apps don't activate their menu bar.
- **Elevated apps:** apps running as administrator cannot receive input from a non-elevated process
  (UIPI). This is expected behaviour, not a bug.
- **Google free web speech API** is unofficial and may be rate-limited. Keep engines behind a common
  interface (see PLAN.md §4.4) so Google Cloud Speech-to-Text or an offline engine can be swapped in.
- **Never commit API keys or service-account JSON.** Store user credentials in Windows Credential
  Manager (e.g. the `keyring` package).

## Conventions

- Keep `text_processing.py` free of OS-specific imports, and add tests for every new voice command.
- New runtime dependencies go in `requirements.txt`; dev/build-only ones go in `requirements-dev.txt`.
- Keep `.bat` files with CRLF line endings.
