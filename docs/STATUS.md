# Project status and how to continue (handoff)

**Last updated:** 2026-11-27. When a new session starts, read this file first, then `CLAUDE.md` and `PLAN.md`.

## মালিকের জন্য সংক্ষেপ (বাংলা)
- অ্যাপের সব কোড লেখা হয়ে গেছে। প্রতিটা পরিবর্তনে GitHub Actions Windows এ নিজে টেস্ট করে আর exe বানায়।
- **আপনার ল্যাপটপে আসল পরীক্ষা বাকি।** এটা না হলে রিলিজ হবে না। কী করতে হবে তা `docs/TEST-PLAN.md` §৪ এ আছে, ১৯টা ধাপ।
- নতুন সেশনে Claude কে শুধু বলবেন: "`docs/STATUS.md` পড়ে কাজ শুরু করো।"

## Done (branch `ccr-66e784ce-yc8ypn`, CI green)
| Area | Where | Proof |
|---|---|---|
| Ctrl+Alt hotkey | `chord.py`, `winhook.py` | 7 unit tests; Windows smoke test |
| Dictation (VAD, 1 s / 5 s / 8 s) | `segmenter.py`, `engine.py` | 12 unit tests; no-mic smoke test; exe self-test with real Google answer over HTTPS |
| Floating panel | `panel.py` | smoke test |
| Text insertion | `inserter.py`, `winapi.py` | Bangla pasted and typed into a real text box in CI |
| Tray, settings, auto-start | `tray.py`, `settings.py`, `autostart.py` | 5 unit tests; exe runs in CI without errors |
| CI and quality gates | `.github/workflows/build.yml` | lint, format, pip-audit, tests, smoke, self-tests, start-up/memory budget, weekly run |
| Process docs | `ENGINEERING_PROTOCOL.md`, `docs/` | risk table, test plan, ADRs, CHANGELOG, release audit, feature notes |

## Not done / waiting for the owner
1. **Acceptance test on the owner's laptop** (`docs/TEST-PLAN.md` §4). It blocks the release (risk R1).
2. Confirm the timings (1 s / 5 s / 8 s) and the Enter behaviour (ADR-003, ADR-006) after using it.
3. Merge to `main` through a pull request, then tag `v1.1.0`. The tag puts the exe on the GitHub Releases page.
4. Later, if needed: code signing (R7), installer, Google Cloud engine (R2 plan B).

## How to continue (for Claude)
- Follow `ENGINEERING_PROTOCOL.md`. For each task: feature note in `docs/features/<ID>.md`, task ID in the commit
  message, CI green, CHANGELOG entry, History line in `CLAUDE.md`.
- Next task ID: **T1.08**.
- After pushing, read the CI logs. CI is the only place the Windows code runs.
