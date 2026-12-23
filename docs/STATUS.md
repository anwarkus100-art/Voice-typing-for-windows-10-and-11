# Project status and how to continue (handoff)

**Last updated:** 2026-12-22 (1.5.0 built on the owner's word: everything except the bKash number, T1.26–T1.31, ADR-021; CI green `2ea4460`, run 51098653564). Before: 2026-12-15 (1.4.0, CI green `ebb5461`). When a new session starts, read this file first, then `CLAUDE.md` and `PLAN.md`.

## মালিকের জন্য সংক্ষেপ (বাংলা)
- **বাক্‌লিপি (Baklipi)** ভার্সন **1.5.0** (1.4.0 এর সব কিছু + নিচের নতুন অংশ)। GitHub Actions Windows এ নিজে টেস্ট করে `Baklipi.exe` বানায়।
- 1.5.0 এ যা নতুন: ফ্যান, পানি, বাসন, কীবোর্ডের শব্দ আর মানুষের গলা আলাদা করে, তাই শব্দের মধ্যেও শোনা নিজে থামে; সেটিংসে কোন মাইক আর
  "মাইক পরীক্ষা"; নেট এক মুহূর্ত কাটলে আরেকবার চেষ্টা; "মুখে দাড়ি আছে" ঠিক লেখা; বলা কথা Win + V এ জমে না; কাঁচের মতো প্যানেল, নতুন সাজের
  সেটিংস, সবার নিচে "Developed by A&R Solution BD."।
- **যা বদলায়নি:** লেখা বানায় Google, তাই শান্ত ঘরে লেখার ভুল আগের মতোই। টিভি আপনার গলার সমান জোরে হলে অ্যাপ আলাদা করতে পারে না।
- **আপনার কাজ:** (১) ল্যাপটপে আগে ছোট তালিকার ১২টা পরীক্ষা (`docs/TEST-PLAN.md` §৪), পরে A72–A91। (২) `docs/website/baklipi/update.json`
  রিলিজের পরে ওয়েবসাইটে তুলুন, যাতে `https://arsolutionbd.com/baklipi/update.json` খোলে। (৩) প্রথম রিলিজের অনুমতি (T1.32)।
- ডাউনলোড: GitHub → Actions → সবচেয়ে উপরের সবুজ "Test and build Windows exe" → Artifacts → `Baklipi-windows` (১৪ দিন থাকে)।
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
| Voice, not noise; session always ends (T1.27, 1.5.0; fix log #10) | new `voice_detect.py`, `mic_test.py`; `segmenter.py`, `engine.py`, `settings_window.py`, `selftest.py`, `hooks/hook-silero_vad_lite.py` | measured on real Bangla speech (`docs/features/T1.27.md`); segmenter/engine/mic tests; 13 mutations; smoke test; exe self-test needs the model |
| Glass panel, modern Settings (T1.26, 1.5.0) | `panel.py`, `panel_layout.py`, `panel_art.py`, new `look.py`, `ui_kit.py`; `settings_window.py` | unit tests (contrast on glass, no overlaps); 3 mutations; smoke test; pictures in the CI artifact "screenshots" |
| Retry, ordinary words, private clipboard, pinned versions, one-step save (T1.28–T1.31, 1.5.0) | `engine.py`, `text_processing.py`, `winapi.py`, `inserter.py`, `requirements*.txt`, `settings.py` | unit tests; 8 mutations; smoke test with the real clipboard |
| Formatted clipboard → type mode (T1.13) | `winapi.clipboard_state`, `inserter.must_type` | 2 unit tests; mutation #10; smoke test |
| Text insertion | `inserter.py`, `winapi.py` | Bangla pasted and typed into a real text box in CI, clipboard restored |
| Tray, settings, auto-start | `tray.py`, `settings.py`, `autostart.py` | unit tests; exe runs in CI without errors |
| CI and quality gates | `.github/workflows/build.yml` | lint, format, pip-audit (one exception, ADR-022), 315 unit tests, mutation 71/71, smoke, pictures, self-tests, start-up/memory budget, FLAC scan, weekly run. Last green: `2ea4460` (1.5.0, run 51098653564), cold start 2.29 s (budget 10 s; target < 2 s, watch: A18), 86.9 MB, exe 28.4 MB |
| Process docs | `ENGINEERING_PROTOCOL.md`, `docs/` | risk table, test plan, ADRs, CHANGELOG, release audit, feature notes |

## Not done / waiting for the owner
1. **Acceptance test of 1.5.0 on the owner's laptop** (`docs/TEST-PLAN.md` §4). It blocks the release (risk R1). **Start with the short list of
   12**, then A72–A91 (new). Most important: A73 (fan mid-sentence), A75 (television), A61 (first word kept), A84 (glass readable).
2. **Release (T1.32):** first release is 1.5.0. There is no `main` branch yet: create it with the owner's OK, then `docs/RELEASE-AUDIT-v1.5.0.md`
   and tag `v1.5.0`. Then phase 4 (Microsoft Store + promotion, ADR-007). No Pro, no offline engine (ADR-008).
3. **Upload `docs/website/baklipi/update.json`** to the owner's site after the release (T1.22). Until then the app's check fails silently.
   For each new release, change `"version"` in that file.
4. **bKash number and QR (T1.23):** after the owner's trade licence. Then set `BKASH_NUMBER` in `bangla_voice/support.py` (the Donate card in Settings
   and the tray item appear by themselves) and add the QR screenshot (PLAN.md 💳 T1.23; never generate our own QR).
   - **T1.33 (next version, owner 2026-12-22):** the company name loses its final dot: "A&R Solution BD" (`about.py`, its test, README; ADR-023). Not coded yet.
   - **T1.34 (next version, owner 2026-12-23):** one click on › must open the row. Likely cause in `panel.py`: ≥ 4 px of movement makes the click a drag. Not coded.
   - **T1.35 (next version):** the "?" help as our own modern, off-white window instead of the Windows message box (ADR-024), with much less text.
     **Owner picked option 1** of `docs/mockups/T1.35-help.png` (2026-12-23): build it like that in the next version. Not coded.
5. **Pillow exception (ADR-022, R34):** CI ignores CVE-2026-137940 only. When a fixed Pillow is out, upgrade and remove `--ignore-vuln` from `build.yml`.
6. Watch only: PLAN.md 🐞 খ-4 (hold 0.4 s for Bijoy users) if the owner sees the problem; "ক্লিক করে বলুন" with "EN" uses
   97 of 98 px (falls back to a smaller font by itself; check at 125/150 %, A27); R26 if the mic tuning feels worse;
   R29 if a headset is not picked up; R33 if soft speech is dropped after a loud start; R32 if `app.log` says "no voice detector".

## How to continue (for Claude)
- Follow `ENGINEERING_PROTOCOL.md`. For each task: feature note in `docs/features/<ID>.md`, task ID in the commit
  message, CI green, CHANGELOG entry, History line in `CLAUDE.md`.
- Next task ID: **T1.36**.
- Rizo Reader rules also apply (see CLAUDE.md "মালিকের নিয়ম"): plan in PLAN.md before code, code only on the
  owner's word, a fix-log entry for every fix, and CLAUDE.md, PLAN.md and STATUS.md always updated together.
- After pushing, read the CI logs. CI is the only place the Windows code runs.
