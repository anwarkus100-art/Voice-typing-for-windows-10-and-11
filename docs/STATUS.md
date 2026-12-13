# Project status and how to continue (handoff)

**Last updated:** 2026-12-13 (1.3.1: T1.17 one-line bar + orange mic, T1.18 "বাং ⇄ EN" button, T1.19 microphone tuning, built on the owner's "কোড লেখা শুরু করো… ডাউনলোড লিংক দাও"; CI: see the last History line in `CLAUDE.md`). Before: 2026-12-11 (1.3.0, CI green `6dc2195`). When a new session starts, read this file first, then `CLAUDE.md` and `PLAN.md`.

## মালিকের জন্য সংক্ষেপ (বাংলা)
- নতুন নাম **বাক্‌লিপি (Baklipi)**, ভার্সন **1.3.1** (1.3.0 এর সব কিছু + এক লাইনের প্যানেল, কমলা মাইক, "বাং ⇄ EN" বোতাম, মাইক টিউনিং)। কোড লেখা শেষ, GitHub Actions Windows এ নিজে টেস্ট করে `Baklipi.exe` বানায়।
- 1.2.0 এ যা নতুন: ছোট Win+H এর মতো প্যানেল (নিচে ডান কোণে, টেনে সরানো যায়, জায়গা মনে রাখে), মসৃণ মাইক, Light/Dark থিম,
  প্যানেলে লেখা দেখায় না, ছোট এরর শব্দ + বিস্তারিত নোটিফিকেশনে, ৪ সে. চুপ থাকলে শেষ, GPL FLAC বাদ, Word এর clipboard নষ্ট হয় না।
- 1.3.1 এ যা নতুন: মাইক বাঁয়ে আর › ✕ ডানে এক লাইনে; মাইক কমলা; এক ক্লিকে অনুবাদ চালু/বন্ধ ("বাং ⇄ EN", চালু থাকলে কমলা);
  ফ্যান/AC এর গুমগুম শব্দ ছেঁকে ফেলা, একটা শব্দ বলে ভুল ঠিক করা সহজ, Google না বুঝলে "আবার বলুন", Ctrl + Alt এর সাথে সাথে বলা শব্দ আর হারায় না।
- **আপনার ল্যাপটপে আসল পরীক্ষা বাকি** (`docs/TEST-PLAN.md` §৪, A1–A56)। এটা না হলে রিলিজ হবে না।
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
| One-line bar, orange mic (T1.17, 1.3.1) | `panel.py`, `panel_layout.py` | unit tests (240 px, ‹/›, orange with a 4.5:1 white mic, typing blue); 2 mutations; smoke test (› and ✕ on one line, ✕ rightmost, gap, mic pixel orange, ‹ when open) |
| "বাং ⇄ EN" one-click button (T1.18, 1.3.1) | `panel.py`, `panel_layout.translate_click`, `app.py` | unit tests; 1 mutation; smoke test (any part toggles, whole pill orange, no effect for English speech) |
| Microphone tuning (T1.19, 1.3.1; fix log #9) | `segmenter.py`, new `audio_prep.py`, `engine.py`, `app.py`, `selftest.py` | test written first (word in the first 0.2 s); 100 Hz voice filter, boost, padding, "আবার বলুন"; 25 new unit tests; 7 mutations; CI self-test sends the filtered audio to real Google |
| › row, বাং/EN switch, settings + About (T1.16, 1.3.0) | `panel.py`, `panel_layout.py`, `about.py`, `settings_window.py`, `app.py`, `tray.py` | 25 unit tests; 5 mutations; smoke test (row opens above with the bar in place, below near the top, clicks; real `App`: switch, one settings window naming the company, ⚙ while speaking waits) |
| Formatted clipboard → type mode (T1.13) | `winapi.clipboard_state`, `inserter.must_type` | 2 unit tests; mutation #10; smoke test |
| Text insertion | `inserter.py`, `winapi.py` | Bangla pasted and typed into a real text box in CI, clipboard restored |
| Tray, settings, auto-start | `tray.py`, `settings.py`, `autostart.py` | unit tests; exe runs in CI without errors |
| CI and quality gates | `.github/workflows/build.yml` | lint, format, pip-audit, 172 unit tests, mutation 35/35, smoke, self-tests, start-up/memory budget, FLAC scan, weekly run. Last green before 1.3.1: `6dc2195` (1.3.0), cold start 1.48 s, 58 MB |
| Process docs | `ENGINEERING_PROTOCOL.md`, `docs/` | risk table, test plan, ADRs, CHANGELOG, release audit, feature notes |

## Not done / waiting for the owner
1. **Acceptance test of 1.3.1 on the owner's laptop** (`docs/TEST-PLAN.md` §4, A1–A56). It blocks the release (risk R1).
2. The bKash number for Donate: put it in `bangla_voice/support.py` `BKASH_NUMBER` (the menu item appears by itself).
3. PLAN.md 🐞 খ-4 (hold 0.4 s for Bijoy users): later, only if the owner sees the problem.
4. Release: `docs/RELEASE-AUDIT-v1.3.1.md`, PR to `main`, tag `v1.3.1` (puts `Baklipi.exe` on GitHub Releases).
   Then phase 4 (Microsoft Store + promotion, ADR-007). No Pro, no offline engine (ADR-008).
5. **The owner's website address** for Settings → About: one line, `WEBSITE_URL` in `bangla_voice/about.py` (https only;
   the line stays hidden until then).
6. Donate is already built (hidden); it appears when the bKash number is set.
7. **T1.17 + T1.18 + T1.19 built in 1.3.1** (ADR-013, ADR-014): one-line bar and orange `#CA5010` mic, "বাং ⇄ EN"
   (whole pill orange when on), microphone tuning. Defaults chosen where the owner did not answer: that orange, the whole
   pill orange, typing state blue. Laptop tests A48–A56.
8. **T1.20 (owner's idea, 2026-12-13, opinion only):** add "বাংলা ভয়েস টাইপিং" to the name so people searching for it find
   the app. Suggestion in PLAN.md 🔎 T1.20 (keep বাক্‌লিপি, add the words as a subtitle everywhere); waits for the owner.

## How to continue (for Claude)
- Follow `ENGINEERING_PROTOCOL.md`. For each task: feature note in `docs/features/<ID>.md`, task ID in the commit
  message, CI green, CHANGELOG entry, History line in `CLAUDE.md`.
- Next task ID: **T1.21**.
- Rizo Reader rules also apply (see CLAUDE.md "মালিকের নিয়ম"): plan in PLAN.md before code, code only on the
  owner's word, a fix-log entry for every fix, and CLAUDE.md, PLAN.md and STATUS.md always updated together.
- After pushing, read the CI logs. CI is the only place the Windows code runs.
