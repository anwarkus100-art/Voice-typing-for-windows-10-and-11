# Project status and how to continue (handoff)

**Last updated:** 2026-12-22 (analysis; owner accepted T1.27–T1.32, ADR-020; no code yet; weekly CI green 2026-12-21). App code: 2026-12-15 (1.4.0: T1.20 tagline + website, T1.21 rounded বাং ⇄ EN + ✕ place, T1.22 update news every 7 days, T1.23 Donate text, T1.24 welcome window + shortcut in Settings, T1.25 "চালু হচ্ছে…" → "শুনছি…" with one PyAudio; built on the owner's "বিকাশ নাম্বার ছাড়া… তৈরি করো", ADR-018; CI green `ebb5461`, run 49485248722). Before: 2026-12-13 (1.3.1, CI green `ad03141`). When a new session starts, read this file first, then `CLAUDE.md` and `PLAN.md`.

## মালিকের জন্য সংক্ষেপ (বাংলা)
- **বাক্‌লিপি (Baklipi)** ভার্সন **1.4.0** (1.3.1 এর সব কিছু + নিচের নতুন অংশ)। GitHub Actions Windows এ নিজে টেস্ট করে `Baklipi.exe` বানায়।
- 1.4.0 এ যা নতুন: প্রথমবার চালু হলে স্বাগত জানালা (বড় কমলা Ctrl + Alt); সেটিংসের একদম উপরে "শর্টকাট: Ctrl + Alt";
  মাইক সত্যি চালু হলে তবেই "শুনছি…" (তার আগে ধূসর "চালু হচ্ছে…"), মাইক তাড়াতাড়ি চালু; "বাং ⇄ EN" এর কোণা গোল; ✕ একদম ডানে
  (সারি খোলা থাকলে উপরের ডান কোণে); নামের পাশে "বাংলা ভয়েস টাইপিং"; "সম্পর্কে" তে বোল্ড A&R Solution BD. আর ওয়েবসাইট;
  ৭ দিনে একবার নতুন ভার্সনের খবর।
- **আপনার কাজ:** (১) `docs/website/baklipi/update.json` ফাইলটা ওয়েবসাইটে `baklipi` ফোল্ডারে তুলুন, যাতে
  `https://arsolutionbd.com/baklipi/update.json` খোলে। (২) ল্যাপটপে পরীক্ষা (`docs/TEST-PLAN.md` §৪, A1–A71; নতুন A57–A71)। এটা না হলে রিলিজ হবে না।
- ডাউনলোড: GitHub → Actions → run 50780630556 (২০২৬-১২-২১, একই 1.4.0) → Artifacts → `Baklipi-windows` (২০২৭-০১-০৪ পর্যন্ত থাকবে)।
- বিকাশ নম্বর আর QR (ট্রেড লাইসেন্সের পরে) দিলে Donate অপশন চালু হবে (এখন লুকানো)।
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
| Welcome window + shortcut in Settings (T1.24, 1.4.0) | new `welcome_window.py`, `settings_window.py`, `settings.welcome_due`, `app.py` | unit tests; 1 mutation; smoke test (real `App`: window with Ctrl/Alt, Ctrl + Alt closes it and starts a session; Settings starts with "শর্টকাট:" Ctrl + Alt) |
| "চালু হচ্ছে…" → "শুনছি…", one PyAudio (T1.25, 1.4.0) | `engine.py` (`_Audio`, `_MicStream`, `warm_up`), `panel_layout.py`, `app.py` | unit tests (no "listening" before the first read, PortAudio once, restart once on failure); 4 mutations; smoke test (real `App` shows "চালু হচ্ছে…") |
| Update news every 7 days (T1.22, 1.4.0) | new `updates.py`, `app.py`, `settings.py`, `settings_window.py`; `docs/website/baklipi/update.json` | 20+ unit tests; 4 mutations; smoke test (told once, link in Settings) |
| Rounded বাং ⇄ EN, ✕ place, company + website (T1.21, T1.20, 1.4.0) | `panel_art.pill`, `panel.py`, `panel_layout.py`, `about.py`, `settings_window.py`, `__init__.py` | unit tests; 3 mutations; smoke test (pill corner pixel, ✕ ≤ 3 px from the edge, ✕ at the top-right while open, link next to the company) |
| Formatted clipboard → type mode (T1.13) | `winapi.clipboard_state`, `inserter.must_type` | 2 unit tests; mutation #10; smoke test |
| Text insertion | `inserter.py`, `winapi.py` | Bangla pasted and typed into a real text box in CI, clipboard restored |
| Tray, settings, auto-start | `tray.py`, `settings.py`, `autostart.py` | unit tests; exe runs in CI without errors |
| CI and quality gates | `.github/workflows/build.yml` | lint, format, pip-audit, 214 unit tests, mutation 47/47, smoke, self-tests, start-up/memory budget, FLAC scan, weekly run. Last green: `ebb5461` (1.4.0, run 49485248722), cold start 1.83 s, 61 MB, exe 22.1 MB |
| Process docs | `ENGINEERING_PROTOCOL.md`, `docs/` | risk table, test plan, ADRs, CHANGELOG, release audit, feature notes |

## Not done / waiting for the owner
1. **Acceptance test of 1.4.0 on the owner's laptop** (`docs/TEST-PLAN.md` §4, A1–A71; new in 1.4.0: A57–A71). It
   blocks the release (risk R1). **Start with the short list of 12** at the top of §4 (11 of them work with 1.4.0 now). Most important: A61 (first word kept 10/10), A71 (headset plugged in while running, R29).
2. **Upload `docs/website/baklipi/update.json`** to the owner's site so `https://arsolutionbd.com/baklipi/update.json`
   opens (T1.22). Until then the app's check fails silently and retries; nothing breaks. For each new release, change
   `"version"` in that file (only after the release is on GitHub Releases).
3. **bKash number and QR (T1.23):** after the owner's trade licence. Then set `BKASH_NUMBER` in `bangla_voice/support.py`
   (Donate appears by itself) and add the QR screenshot (plan in PLAN.md 💳 T1.23; never generate our own QR).
4. Release (T1.32): first release is 1.4.1 (R31 blocks 1.4.0). There is no `main` branch yet: create it with the owner's OK,
   then `docs/RELEASE-AUDIT-v1.4.1.md` and tag `v1.4.1` (puts `Baklipi.exe` on GitHub Releases). Then
   phase 4 (Microsoft Store + promotion, ADR-007). No Pro, no offline engine (ADR-008); Pro ideas in `docs/MARKET-ANALYSIS.md` §12–14.
5. **T1.26 (plan only, next version, owner: "এখন কোড লেখ না"):** only the ⚙ icon in the › row (no "সেটিংস" word); the panel
   glass-like and see-through (suggested: ~92% opacity + a light gradient and bright edge, both Windows; real acrylic blur only
   as a Windows 11 trial; solid when Windows' Transparency effects are off); "Developed by A&R Solution BD." at the very bottom
   of Settings, the name itself linking to the website (no separate address). Plan in PLAN.md 🪟 T1.26, risk R30. **Owner decided (ADR-019):**
   option 2 glass, a "সেটিংস" tooltip on ⚙, the name as the link, and the modern Settings window exactly as mockup no. 5
   (`docs/mockups/T1.26-modern-look.png`); added 2026-12-16: off-white `#F5F2EC` Settings and an orange-tinted Donate card
   above "বন্ধ করুন" with the owner's chosen text (PLAN.md 🪟 part 5). Built in 1.5.0 **after the bKash number arrives** (with T1.23); no code now.
6. **T1.27 (plan only, 2026-12-22): noise.** 🔴 Found (simulated audio, not yet on the laptop): in steady noise that starts while speaking,
   very loud rooms, or with TV/people nearby, the session never ends by itself; the mic stays open and room sound goes to Google every
   20 s until the user stops it (R31, blocks a public release). Plan in PLAN.md 🔊 T1.27: step 1 fix without a package (1.4.1,
   without the bKash number), then in 1.5.0 step 2 Silero VAD (MIT), step 3 real-Google noise A/B in CI, step 4 mic picker. One session
   listens at most 5 minutes. **Owner accepted everything (ADR-020); the code waits for "বানাও".**
   **Small corrections, also accepted (PLAN.md 🧰):** T1.28 retry once on a network failure, T1.29 "দাড়ি/কমা/কোলন" as ordinary words,
   T1.30 dictated text out of Win + V history, T1.31 pinned library versions (all four proposed for 1.4.1), T1.32 `main` branch + first release.
7. Watch only: PLAN.md 🐞 খ-4 (hold 0.4 s for Bijoy users) if the owner sees the problem; "ক্লিক করে বলুন" with "EN" uses
   97 of 98 px (falls back to a smaller font by itself; check at 125/150 %, A27); R26 if the mic tuning feels worse;
   R29 if a headset is not picked up.

## How to continue (for Claude)
- Follow `ENGINEERING_PROTOCOL.md`. For each task: feature note in `docs/features/<ID>.md`, task ID in the commit
  message, CI green, CHANGELOG entry, History line in `CLAUDE.md`.
- Next task ID: **T1.33**.
- Rizo Reader rules also apply (see CLAUDE.md "মালিকের নিয়ম"): plan in PLAN.md before code, code only on the
  owner's word, a fix-log entry for every fix, and CLAUDE.md, PLAN.md and STATUS.md always updated together.
- After pushing, read the CI logs. CI is the only place the Windows code runs.
