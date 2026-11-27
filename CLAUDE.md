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

## Start here in a new session
Read `docs/STATUS.md` (done / not done / next task ID), then this file and `PLAN.md`.

## Engineering protocol (owner's standard, same as RxHisab, D20)
`ENGINEERING_PROTOCOL.md` is the owner's company-wide standard. Follow it for every task:
1. **Research → Plan → Design → Risk analysis → Execute → Test & Review → Deliver.** Never skip a step silently;
   write the reason if one doesn't apply (`N/A` + reason).
2. Write a 5–15 line note per task in `docs/features/<ID>.md` (what/why, scope, out of scope, risks, tests,
   result). Commit messages start with the task ID (`T1.08: ...`). Next ID is in `docs/STATUS.md`.
3. Update `docs/RISKS.md` when a task adds or changes a risk (P×I score, mitigation, trigger → plan B).
4. Tests: new logic gets unit tests. When you fix a bug, write the test for it first. Never skip or disable a test
   to get CI green. The levels and the owner's acceptance checklist are in `docs/TEST-PLAN.md`.
5. CI must be green before calling anything done: ruff lint and format, pip-audit, pytest, Windows smoke test,
   self-test of the exe, start-up and memory budget.
6. Branch → PR → owner review → merge. Never push to `main`. Semantic versioning: bump `pyproject.toml`
   and `bangla_voice/__init__.py` together (a test checks this), add a `CHANGELOG.md` entry (English + Bangla),
   and tag `vX.Y.Z` to release.
7. Before a release, fill in a `docs/RELEASE-AUDIT-vX.Y.Z.md` (Part A–E). An open CRITICAL or HIGH item blocks
   the release.
8. Owner decisions go in `docs/DECISIONS.md` as an ADR. Ask the owner before any feature, UI or dependency change.
9. Add a line to **History** at the end of this file after every task.

## Working with the owner
Read `docs/owner/ABOUT-ME.md`. In short:
- Reply in short, simple Bangla, with a one-line explanation for any technical word.
- The owner often uses voice typing, so infer the meaning of misspelled words; if unsure, ask in one line.
- "আগে বুঝাও" means explain only, no code. Build only when asked.
- Builds happen only in GitHub Actions. The owner tests this app on their own Windows laptop.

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
| `.github/workflows/build.yml` | Windows CI: lint, audit, tests, smoke test, self-test of source and exe, start-up/memory budget, artifact, release on `v*` tags, weekly run |
| `docs/` | `STATUS.md`, `RISKS.md`, `TEST-PLAN.md`, `DECISIONS.md`, `RELEASE-AUDIT-*.md`, `features/`, `owner/` |

## Commands

```bash
pip install -r requirements-dev.txt
python -m ruff check . && python -m ruff format --check .
python -m pip_audit -r requirements.txt
python -m pytest -q tests          # pure modules, struct layouts, security, version; runs on Linux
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
- **Google free API:** always pass `endpoint=GOOGLE_ENDPOINT` (HTTPS). The library's default is plain http, which
  would send the user's voice unencrypted (risk R14). Unofficial, so always set `operation_timeout`. It is the only engine for now;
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

## History
- 2026-11-27: T0.01 first version (Ctrl+Shift+B, settings window). PLAN.md and CLAUDE.md added.
- 2026-11-27: T1.01–T1.06: Ctrl+Alt hold/tap hotkey, Gboard-style dictation (1 s phrase pause, 5 s auto-stop, 8 s
  initial wait, Enter/Esc), floating no-focus panel, tray and auto-start, own Win32 hook and SendInput, Windows CI
  with smoke test and real-Google self-test of the exe. CI found and fixed an unopenable-microphone crash path.
- 2026-11-27: T1.07: adopted the owner's `ENGINEERING_PROTOCOL.md` (copied from RxHisab) with a risk table, test
  plan, ADRs, CHANGELOG, STATUS, release audit and feature notes, plus CI gates for lint, audit, security and
  performance. Risk analysis found that voice went to Google over plain HTTP; it now always uses HTTPS. Version
  1.1.0 waits for the owner's acceptance test.
