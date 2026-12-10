# Project status and how to continue (handoff)

**Last updated:** 2026-12-10 (repo made public, ADR-009). When a new session starts, read this file first, then `CLAUDE.md` and `PLAN.md`.

## মালিকের জন্য সংক্ষেপ (বাংলা)
- অ্যাপের সব কোড লেখা হয়ে গেছে। প্রতিটা পরিবর্তনে GitHub Actions Windows এ নিজে টেস্ট করে আর exe বানায়।
- **আপনার ল্যাপটপে আসল পরীক্ষা বাকি।** এটা না হলে রিলিজ হবে না। কী করতে হবে তা `docs/TEST-PLAN.md` §৪ এ আছে, ২২টা ধাপ।
- নতুন সেশনে Claude কে শুধু বলবেন: "`docs/STATUS.md` পড়ে কাজ শুরু করো।"
- ২০২৬-১২-১০: রিপো **Public** (ADR-009)। এই রিপোর বিল্ডের মিনিট আর জায়গা এখন ফ্রি। Rizo আর RxHisab Private ই আছে।
- আপনার ৩টা সিদ্ধান্ত বাকি: `PLAN.md` এর "🐞 ✅ মালিকের সিদ্ধান্ত লাগবে" টেবিল।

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
| Rizo Reader practices (T1.08) | CLAUDE.md owner rules + fix log, PLAN.md 🐞 review, `tools/mutation_check.py`, `docs/THIRD-PARTY-LICENSES.md` | 8/8 deliberate bugs caught; 2 review bugs fixed with tests first |

## Not done / waiting for the owner
1. **Acceptance test on the owner's laptop** (`docs/TEST-PLAN.md` §4). It blocks the release (risk R1).
   2026-12-09: first real use OK (Ctrl+Alt, Bangla dictation into Notepad works well). The full checklist is still to come.
   Owner's next-version notes: T1.09 in PLAN.md (Win+H-style small panel, draggable anywhere and remembered,
   smooth mic drawing, no text inside the panel). Owner decided: first position bottom-right, follow Light/Dark. Owner is collecting more fixes; code only
   after the list is final and the owner says "বানাও".
2. Confirm the timings (1 s / 5 s / 8 s) and the Enter behaviour (ADR-003, ADR-006) after using it.
3. Decide PLAN.md 🐞 ক-২ (Word formatting on clipboard), খ-4 (hold 0.4 s for Bijoy users) and গ-11 (drop the GPL
   FLAC encoder, task T1.10).
4. Merge to `main` through a pull request, then tag `v1.1.0`. The tag puts the exe on the GitHub Releases page.
5. Next phases (ADR-007, owner agreed): phase 4 free release on the Microsoft Store + promotion; phase 5 Pro is
   cancelled (ADR-008: fully free, bKash donations; no offline engine). Each starts only on the owner's "বানাও".

## How to continue (for Claude)
- Follow `ENGINEERING_PROTOCOL.md`. For each task: feature note in `docs/features/<ID>.md`, task ID in the commit
  message, CI green, CHANGELOG entry, History line in `CLAUDE.md`.
- Waiting for the owner: a new bKash number for the Donate option (T1.09 list item 5); the owner will open it and send it.
- Next task ID: **T1.09** (small corner panel, planned in PLAN.md; wait for the owner's "বানাও"). Then T1.10 (drop GPL FLAC; owner approved the change, plan in PLAN.md, code waits for "বানাও").
- Rizo Reader rules also apply (see CLAUDE.md "মালিকের নিয়ম"): plan in PLAN.md before code, code only on the
  owner's word, a fix-log entry for every fix, and CLAUDE.md, PLAN.md and STATUS.md always updated together.
- After pushing, read the CI logs. CI is the only place the Windows code runs.
