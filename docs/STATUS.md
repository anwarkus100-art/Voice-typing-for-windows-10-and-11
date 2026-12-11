# Project status and how to continue (handoff)

**Last updated:** 2026-12-10 (1.2.0 with T1.14 panel-stays and T1.11 translation built on the owner's "বানাও"). When a new session starts, read this file first, then `CLAUDE.md` and `PLAN.md`.

## মালিকের জন্য সংক্ষেপ (বাংলা)
- নতুন নাম **বাক্‌লিপি (Baklipi)**, ভার্সন **1.2.0**। কোড লেখা শেষ, GitHub Actions Windows এ নিজে টেস্ট করে `Baklipi.exe` বানায়।
- 1.2.0 এ যা নতুন: ছোট Win+H এর মতো প্যানেল (নিচে ডান কোণে, টেনে সরানো যায়, জায়গা মনে রাখে), মসৃণ মাইক, Light/Dark থিম,
  প্যানেলে লেখা দেখায় না, ছোট এরর শব্দ + বিস্তারিত নোটিফিকেশনে, ৪ সে. চুপ থাকলে শেষ, GPL FLAC বাদ, Word এর clipboard নষ্ট হয় না।
- **আপনার ল্যাপটপে আসল পরীক্ষা বাকি** (`docs/TEST-PLAN.md` §৪, A1–A39)। এটা না হলে রিলিজ হবে না।
- বিকাশ নম্বর দিলে Donate অপশন চালু হবে (এখন লুকানো)।
- নতুন যোগ (আপনার "বানাও" এর পরে): প্যানেল স্ক্রিনে থেকে যায়, মাইকে ক্লিক বা Ctrl + Alt এ আবার শোনে, শুধু ✕ এ সরে (T1.14);
  বাংলা বলে ইংরেজি লেখা, মেনু থেকে চালু (পরীক্ষামূলক, T1.11)।
- নতুন সেশনে Claude কে শুধু বলবেন: "`docs/STATUS.md` পড়ে কাজ শুরু করো।"

## Done (branch `ccr-66e784ce-yc8ypn`)
| Area | Where | Proof |
|---|---|---|
| Ctrl+Alt hotkey | `chord.py`, `winhook.py` | 7 unit tests; Windows smoke test |
| Dictation (VAD, 1 s / 4 s / 8 s) | `segmenter.py`, `engine.py` | unit tests; no-mic smoke test |
| Google request without FLAC (T1.10) | `google_speech.py`, `hooks/` | 6 unit tests; CI self-test of source and exe with real Google (raw PCM over HTTPS); CI fails if "flac" is inside the exe |
| Win+H-style panel (T1.09) | `panel.py`, `panel_layout.py`, `panel_art.py` | 26 unit tests; smoke test (size, corner, drag, click, off-screen fallback, error word) |
| bKash Donate (hidden) | `support.py`, `donate.py`, `tray.py` | 4 unit tests; smoke test opens the window |
| Name বাক্‌লিপি / Baklipi.exe (T1.12) | `__init__.py`, CI, `.bat`, docs | internal ids unchanged; version test |
| Panel stays until ✕ (T1.14) | `panel.py`, `panel_layout.py`, `app.py` | unit tests; 3 mutations; smoke test with the real `App` (idle after a session, mic click, Esc, ✕); crash fix #8 |
| Bangla → English translation (T1.11) | `translator.py`, `engine.py`, `tray.py` | 17 + 4 unit tests; 4 mutations; live translation in the CI self-test: "I eat rice." |
| Formatted clipboard → type mode (T1.13) | `winapi.clipboard_state`, `inserter.must_type` | 2 unit tests; mutation #10; smoke test |
| Text insertion | `inserter.py`, `winapi.py` | Bangla pasted and typed into a real text box in CI, clipboard restored |
| Tray, settings, auto-start | `tray.py`, `settings.py`, `autostart.py` | unit tests; exe runs in CI without errors |
| CI and quality gates | `.github/workflows/build.yml` | lint, format, pip-audit, 121 tests, mutation 20/20, smoke, self-tests, start-up/memory budget, FLAC scan, weekly run |
| Process docs | `ENGINEERING_PROTOCOL.md`, `docs/` | risk table, test plan, ADRs, CHANGELOG, release audit, feature notes |

## Not done / waiting for the owner
0. **Paused by the owner until after 2027-01-01** (2026-12-11). Resume from the items below.
1. **Acceptance test of 1.2.0 on the owner's laptop** (`docs/TEST-PLAN.md` §4, A1–A39). It blocks the release (risk R1).
2. The bKash number for Donate: put it in `bangla_voice/support.py` `BKASH_NUMBER` (the menu item appears by itself).
3. PLAN.md 🐞 খ-4 (hold 0.4 s for Bijoy users): later, only if the owner sees the problem.
4. Release: `docs/RELEASE-AUDIT-v1.2.0.md`, PR to `main`, tag `v1.2.0` (puts `Baklipi.exe` on GitHub Releases).
   Then phase 4 (Microsoft Store + promotion, ADR-007). No Pro, no offline engine (ADR-008).
5. **T1.15 + T1.16 (planned for 1.3.0, no code yet; owner's design of 2026-12-11):** the panel keeps its size; a › arrow
   on the right opens an extra row above it with a translation on/off button, ⚙ Settings and help. Settings holds the
   options plus About ("A&R Solution BD.", version, website link, privacy) and Donate. Plan in PLAN.md 🔁 T1.16.
   Waiting for the owner's answers (row above the panel? settings list? website address).
6. Donate is already built (hidden); it appears when the bKash number is set.

## How to continue (for Claude)
- Follow `ENGINEERING_PROTOCOL.md`. For each task: feature note in `docs/features/<ID>.md`, task ID in the commit
  message, CI green, CHANGELOG entry, History line in `CLAUDE.md`.
- Next task ID: **T1.17**.
- Rizo Reader rules also apply (see CLAUDE.md "মালিকের নিয়ম"): plan in PLAN.md before code, code only on the
  owner's word, a fix-log entry for every fix, and CLAUDE.md, PLAN.md and STATUS.md always updated together.
- After pushing, read the CI logs. CI is the only place the Windows code runs.
