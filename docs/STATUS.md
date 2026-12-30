# Project status and how to continue (handoff)

**Last updated:** 2026-12-30 (search on Google, T1.49, docs only; 1.8.0 built: T1.45, T1.46, T1.48; CI green `03d2460`; not released). 2026-12-29 (Microsoft Store plan refreshed, why Windows warns, T1.47 noted; no code). 2026-12-27 (T1.45 and T1.46 planned for the next version, no code). 2026-12-25 (1.7.0: the smaller panel, T1.39, and the app updates itself, T1.40, ADR-027; CI green `207ed9f`; then "server" instead of "Google", T1.41, ADR-028; spelling checked, T1.43; long texts drawn whole, T1.44; CI green `ba5d433`; **released 2026-12-25**, tag `v1.7.0` = `b4e00ba`, ADR-029). Before: 2026-12-24 (1.6.0, CI green `2397757`). When a new session starts, read this file first, then `CLAUDE.md` and `PLAN.md`.

## মালিকের জন্য সংক্ষেপ (বাংলা)
- **নতুন: ভার্সন 1.8.0 তৈরি, এখনো প্রকাশ হয়নি।** কথা শেষে প্যানেল নিজে লুকানোর সুইচ (শুরুতে বন্ধ), আপডেট বন্ধ করার সুইচ নেই, Esc/Enter আর দুই মনিটরের ভুল ঠিক, কমলা আইকন, স্বাগত জানালার নতুন চেহারা।
  আপনার কাজ: ল্যাপটপে A105–A111 (`docs/TEST-PLAN.md`) → Publish release → ওয়েবসাইট (`docs/website/README.md` "এবার: 1.8.0")।
- **Google এ খোঁজা (T1.49):** নাম ধরে খুঁজলে আসে, "Bengali voice typing in Windows" লিখলে আসে না। ওয়েবসাইটের দুটো পাতা (বাংলা, ইংরেজি) তৈরি, 1.8.0 এর সাথে একসাথে সাইটে যাবে। আপনার ধাপ: `docs/website/SEO.md` (২)।
- সবার কাছে যেটা আছে: **বাক্‌লিপি (Baklipi)** ভার্সন **1.7.0** (1.6.0 এর সব কিছু + ছোট আর চিকন প্যানেল + অ্যাপ নিজে নিজে আপডেট হয়)। GitHub Actions Windows এ নিজে টেস্ট করে `Baklipi.exe` বানায়।
- 1.6.0 এ যা নতুন: "?" এর নতুন জানালা (আপনার বাছা ১ নম্বর ছবি), তীরে এক ক্লিকেই খোলা, "A&R Solution BD" (ডট ছাড়া), মাইক খুলে গেলে বা ল্যাপটপ ঘুমালে
  অ্যাপ আর আটকে থাকে না, মাইকের লাইব্রেরি সাউন্ড ড্রাইভারের সাথে সরাসরি কথা বলে না, বসে থাকলে প্রায় কোনো CPU নেয় না।
- **যা বদলায়নি:** লেখা বানায় Google, তাই লেখার ভুল আগের মতোই। টিভি আপনার গলার সমান জোরে হলে অ্যাপ আলাদা করতে পারে না।
- **ব্লু স্ক্রিন (R38):** কারণ এখনো জানা যায়নি। Start → "reliability" → View reliability history → লাল ✕ এর ছবি দরকার।
- **হয়ে গেছে (২০২৬-১২-২৫):** ওয়েবসাইটে পাতা `https://arsolutionbd.com/baklipi/`, ডাউনলোড বোতাম আর `update.json` (তিনটাই মিলিয়ে দেখা); GitHub এ দুই ধাপের লগইন (2FA)।
- **আপনার কাজ:** (১) ল্যাপটপের 1.7.0 একবার ওয়েবসাইটেরটা দিয়ে বদলানো (আগেরটা পরীক্ষার বিল্ড), তারপর সেটিংসে "এখনই দেখুন" চেপে দেখা। (২) চাইলে ওয়েবসাইটের পাতায়
  "বিস্তারিত প্রাইভেসি" লিংকটা বসানো (`docs/website/WEBSITE-AI.md`)। (৩) সময় পেলে: হেডসেট খোলা, sleep, ফ্যানের শব্দ (`docs/TEST-PLAN.md` §৪)।
- ডাউনলোড: `https://github.com/anwarkus100-art/voice-typing-for-windows-10-and-11/releases/latest/download/Baklipi.exe` (সবসময় সবচেয়ে নতুন, লগইন লাগে না)।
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
| Update news (T1.22, 1.4.0; daily and installing since T1.40) | new `updates.py`, `app.py`, `settings.py`, `settings_window.py`; `docs/website/baklipi/update.json` | 20+ unit tests; 4 mutations; smoke test (told once, link in Settings) |
| Rounded বাং ⇄ EN, ✕ place, company + website (T1.21, T1.20, 1.4.0) | `panel_art.pill`, `panel.py`, `panel_layout.py`, `about.py`, `settings_window.py`, `__init__.py` | unit tests; 3 mutations; smoke test (pill corner pixel, ✕ ≤ 3 px from the edge, ✕ at the top-right while open, link next to the company) |
| Voice, not noise; session always ends (T1.27, 1.5.0; fix log #10) | new `voice_detect.py`, `mic_test.py`; `segmenter.py`, `engine.py`, `settings_window.py`, `selftest.py`, `hooks/hook-silero_vad_lite.py` | measured on real Bangla speech (`docs/features/T1.27.md`); segmenter/engine/mic tests; 13 mutations; smoke test; exe self-test needs the model |
| Glass panel, modern Settings (T1.26, 1.5.0) | `panel.py`, `panel_layout.py`, `panel_art.py`, new `look.py`, `ui_kit.py`; `settings_window.py` | unit tests (contrast on glass, no overlaps); 3 mutations; smoke test; pictures in the CI artifact "screenshots" |
| Retry, ordinary words, private clipboard, pinned versions, one-step save (T1.28–T1.31, 1.5.0) | `engine.py`, `text_processing.py`, `winapi.py`, `inserter.py`, `requirements*.txt`, `settings.py` | unit tests; 8 mutations; smoke test with the real clipboard |
| Help window, one-click ›, no dot (T1.33–T1.35, 1.6.0; fix log #13) | new `help_window.py`; `about.py`, `ui_kit.py`, `panel_layout.py`, `panel.py` | unit tests; 4 mutations; smoke test with the real `App`; pictures |
| Silent microphone, own microphone library, idle rest (T1.36–T1.38, 1.6.0; fix log #12) | `engine.py`, `app.py`, new `wake.py`, `tools/build_pyaudio.py`, `winapi.microphones_now` | unit tests; 10 mutations; smoke test in the real main loop; `mic-test.yml` with a virtual microphone; exe checked for driver access |
| Long texts drawn whole (T1.44, 1.7.0; fix log #14) | `look.fit_lines`, `ui_kit.py`, `settings_window.py`, `welcome_window.py` | unit tests with Tk's cutting rule; 1 mutation; smoke test compares the drawn word with the word alone |
| Spelling and wording checked (T1.43, 1.7.0) | `about.py`, `tray.py`, `settings_window.py`, `updates.py`, README, INSTALL | unit test over every Bangla text |
| "Server" instead of "Google" in the app (T1.41, 1.7.0, ADR-028) | `about.py`, `engine.py` | unit tests (no Bangla text names Google, README does); 1 mutation |
| The app updates itself (T1.40, 1.7.0) | new `self_update.py`, `updates.py`, `app.py`, `settings_window.py`, `build.yml`, `tools/self_update_test.py`, `tools/make_update_json.py` | unit tests; 13 mutations; smoke test; the shipped exe updates itself on Windows CI (5 cases) |
| Smaller, thinner panel (T1.39, 1.7.0) | `panel_layout.py` | unit tests (size, longest word fits); 2 mutations; smoke test measures every word |
| Panel hides after speaking, if wanted (T1.46, 1.8.0) | `panel_layout.HideWhenDone`, `app.py`, `panel.py`, `settings_window.py` | 8 unit tests; 5 mutations; smoke test with the real `App` through every ending |
| No update switch (T1.45, 1.8.0) | `settings.py`, `self_update.py`, `updates.py`, `about.py`, README | unit tests; 2 mutations |
| Review: Esc/Enter, two screens, one look (T1.48, 1.8.0; fix log #15, #16) | `winhook.py`, `panel.py`, `winapi.work_area`, `icon.py`, `ui_kit.set_window_icon`, `welcome_window.py` | new `tests/test_winhook.py`; 3 mutations; smoke test (held Esc, a pretended second screen, icon in the title bar) |
| Formatted clipboard → type mode (T1.13) | `winapi.clipboard_state`, `inserter.must_type` | 2 unit tests; mutation #10; smoke test |
| Text insertion | `inserter.py`, `winapi.py` | Bangla pasted and typed into a real text box in CI, clipboard restored |
| Tray, settings, auto-start | `tray.py`, `settings.py`, `autostart.py` | unit tests; exe runs in CI without errors |
| CI and quality gates | `.github/workflows/build.yml` | lint, format, pip-audit (one exception, ADR-022), 457 unit tests + 1 skipped, mutation 109/109, smoke, pictures, self-tests, start-up/memory budget, FLAC scan, weekly run. Last green: `03d2460` (1.8.0, run 52667145332), cold start 2.26 s (budget 10 s; target < 2 s, watch: A18), 86.4 MB, exe 28.4 MB |
| Process docs | `ENGINEERING_PROTOCOL.md`, `docs/` | risk table, test plan, ADRs, CHANGELOG, release audit, feature notes |

## Not done / waiting for the owner
1. ✅ **Website (T1.32), done 2026-12-25:** 1.7.0 is public (run 51758441913 green, exe SHA-256 `1ac4bb96…`). `https://arsolutionbd.com/baklipi/` opens, its button
   (`/api/download/baklipi`, a redirect to `releases/latest/download/Baklipi.exe`) gives the same exe, and `baklipi/update.json` equals the release's file. Only the "বিস্তারিত প্রাইভেসি"
   link is missing on the page. Not seen yet: "এখনই দেখুন" on the laptop, and a real self-update (possible only with the next version). For later releases: a cloud session cannot push tags (403), so the owner
   presses "Publish release" on `releases/new?tag=vX.Y.Z&target=ccr-66e784ce-yc8ypn`; the tag's run adds the files in ~15 minutes.
2. **Laptop tests not ticked one by one:** headset out (A95), sleep (A96), fan mid-sentence (A73), one click (A92). Then phase 4 (Microsoft Store, plan T1.42
   in PLAN.md 🏪, + promotion, ADR-007). No Pro, no offline engine (ADR-008).
3. **For every later release:** the owner's website AI replaces `baklipi/update.json` with the release's file, last of all (T1.40, `docs/website/README.md`); the
   version number written on the page (1.7.0, twice) changes too; the download link never does. Before each new release, change `"version"` in `docs/website/baklipi/update.json`; CI adds the SHA-256.
4. **bKash number and QR (T1.23):** after the owner's trade licence. Then set `BKASH_NUMBER` in `bangla_voice/support.py` (the Donate card in Settings
   and the tray item appear by themselves) and add the QR screenshot (PLAN.md 💳 T1.23; never generate our own QR).
5. **Pillow exception (ADR-022, R34):** CI ignores CVE-2026-137940 only. When a fixed Pillow is out, upgrade and remove `--ignore-vuln` from `build.yml`.
6. **Release 1.8.0 (T1.45, T1.46, T1.48 are built):** ✅ laptop test (owner, 2026-12-30, ADR-033) and audit; now the owner presses "Publish release". Then Claude (owner: "ওয়েবসাইটে তুলে দাও"): check the tag's run and the exe's SHA-256,
   put the release's `update.json` and 1.8.0 on both pages of the website's branch `claude/baklipi-search-1.8.0`, run its tests, merge to its `main`, check the live site
   (link in `docs/website/README.md`), last the website's AI gets the 1.8.0 text. The first real self-update of 1.7.0 users: watch it (A104, R40).
7. **Microsoft Store (T1.42, PLAN.md 🏪), the owner wants to start on 2026-12-30 or 31:** first the owner's choice of account (company suggested, needs the trade licence and an e-mail on their
   own domain; cannot be changed later). Then, on "বানাও": read the policy page in full (`learn.microsoft.com` must be allowed for the session, ask then), MSIX package, consent window, no self-update and no Donate in that copy.
8. **Windows' warning (R7, PLAN.md ⚠️):** no signature + new file; only the Store removes it for free. The website still lacks the words for the browser's own warning (text in `docs/website/WEBSITE-AI.md`).
9. **T1.47 (PLAN.md 🎙️):** understand speech better; waits for 4–5 examples from the owner.
10. Watch only: PLAN.md 🐞 খ-4 (hold 0.4 s for Bijoy users) if the owner sees the problem; "ক্লিক করে বলুন" with "EN" is
   written a little smaller on the small panel (check at 125/150 %, A27, A100); R26 if the mic tuning feels worse;
   R29 if a headset is not picked up; R33 if soft speech is dropped after a loud start; R32 if `app.log` says "no voice detector".

## How to continue (for Claude)
- Follow `ENGINEERING_PROTOCOL.md`. For each task: feature note in `docs/features/<ID>.md`, task ID in the commit
  message, CI green, CHANGELOG entry, History line in `CLAUDE.md`.
- Next task ID: **T1.50**.
- Rizo Reader rules also apply (see CLAUDE.md "মালিকের নিয়ম"): plan in PLAN.md before code, code only on the
  owner's word, a fix-log entry for every fix, and CLAUDE.md, PLAN.md and STATUS.md always updated together.
- After pushing, read the CI logs. CI is the only place the Windows code runs.
