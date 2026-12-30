# CLAUDE.md

Guidance for Claude working in this repository.

## Project

**বাক্‌লিপি (Baklipi), Bangla voice typing for Windows 10/11** (named Bangla Voice Typing until 1.1.0;
ADR-010). Windows' built-in voice typing (`Win+H`) has no Bangla, so this app fills that gap. It runs in
the system tray; **Ctrl + Alt** opens a small Win+H-style panel (bottom-right, draggable). The user
speaks, each phrase is typed into the focused app after a ~1 s pause, and the session ends after 4 s of
silence, or on Enter (finish) or Esc (cancel). The panel then stays on screen, waiting: a click on its mic
or Ctrl + Alt speaks again; only ✕ hides it (T1.14). Optional, experimental: Bangla speech → English text
(T1.11). The bar is one line: orange mic, word, › and ✕ (T1.17). The › opens one row: the "বাং ⇄ EN" translation
button (one click on/off, orange when on, T1.18), ⚙ Settings (all options + About with "A&R Solution BD") and ? Help
(T1.16; our own window since 1.6.0, T1.35). The microphone audio is filtered so the app follows the voice, not the room (T1.19, 1.3.1). After Ctrl + Alt
the panel says "চালু হচ্ছে…" (grey mic) until the microphone delivers sound, then "শুনছি…" (T1.25). A new user's first
launch shows a welcome window with the orange Ctrl + Alt keys; Settings starts with the same shortcut (T1.24). Once
a day the app reads `https://arsolutionbd.com/baklipi/update.json` and installs a new version by itself (T1.22, T1.40).
Since 1.5.0 a small speech model on the user's computer (Silero VAD) tells the voice from noise, so listening ends by itself in a
noisy room too (T1.27); the panel is see-through glass and Settings has cards, a microphone choice and a microphone test (T1.26).
Since 1.8.0 the user may let the panel hide by itself when speaking is over (off by default, T1.46), and the self-update cannot be switched off (T1.45).
Tagline: "বাক্‌লিপি — বাংলা ভয়েস টাইপিং" (T1.20). It behaves like Gboard voice typing.
Engine: Google's free web speech API. The roadmap and the reasoning behind the timings are in
`PLAN.md`; keep its checkboxes up to date when you finish a phase item.

The owner communicates in **Bangla**. Reply in Bangla unless asked otherwise. Code, identifiers and
commit messages stay in English. User-facing UI strings are Bangla, with English in parentheses
where helpful.

## Start here in a new session
Read `docs/STATUS.md` (done / not done / next task ID), then this file and `PLAN.md`.
Version **1.8.0** is built (2026-12-30): T1.45 (ADR-030, no switch for the self-update), T1.46 (ADR-031, the panel can hide by itself), T1.48 (review: fix log #15, #16, orange icon,
welcome window in the look of Settings, ADR-032). It is **released** (2026-12-30, tag `v1.8.0`, ADR-033) and on the website (`/baklipi/` Bangla, `/en/baklipi/` English;
put there by Claude, the owner allowed it). It is the first real self-update of 1.7.0 users (R40): wait for what the owner sees on the laptop (A104).
1.7.0 (T1.39, ADR-026: the smaller panel) was built on top of 1.6.0. T1.40 (ADR-027): the app updates itself
once a day; how to release and what goes on the website: `docs/website/README.md` (exe on GitHub first, `update.json` last). 1.6.0 (T1.33–T1.38, ADR-025) brought: the new "?" window, one click on ›, no dot after BD, and the five findings of the review of
2026-12-23 (silent microphone, own build of the microphone library, Settings, idle CPU, Ctrl + Alt with the help open). Still open: the laptop
test (short list of 12 first, then A92–A104, A72–A91), 1.7.0 is released (2026-12-25, T1.32, ADR-029) and the website is up and checked
(`https://arsolutionbd.com/baklipi/`; made by the owner's website AI, not from here); the bKash number + QR (T1.23, after the owner's trade licence; the Donate card is built but hidden).
The owner's laptop had two blue screens on 2026-12-23 (R38): the cause is unknown until they send the picture of Windows' Reliability history.
T1.42 (PLAN.md 🏪): the owner wants the Microsoft Store next (said 2026-12-29); first their choice of account, code on "বানাও". Why Windows warns about the exe: PLAN.md ⚠️ (R7).
T1.47 (PLAN.md 🎙️): understand speech better; waits for the owner's examples.
T1.49 (PLAN.md 🔎): being found on Google; the text for the website's AI and the owner's steps are in `docs/website/SEO.md`.
Business numbers are in `docs/MARKET-ANALYSIS.md` §12–14.

## Engineering protocol (owner's standard, same as RxHisab, D20)
`ENGINEERING_PROTOCOL.md` is the owner's company-wide standard. Follow it for every task:
1. **Research → Plan → Design → Risk analysis → Execute → Test & Review → Deliver.** Never skip a step silently;
   write the reason if one doesn't apply (`N/A` + reason).
2. Write a 5–15 line note per task in `docs/features/<ID>.md` (what/why, scope, out of scope, risks, tests,
   result). Commit messages start with the task ID (`T1.08: ...`). Next ID is in `docs/STATUS.md`.
3. Update `docs/RISKS.md` when a task adds or changes a risk (P×I score, mitigation, trigger → plan B).
4. Tests: new logic gets unit tests. When you fix a bug, write the test for it first. Never skip or disable a test
   to get CI green. The levels and the owner's acceptance checklist are in `docs/TEST-PLAN.md`.
5. CI must be green before calling anything done: ruff lint and format, pip-audit, pytest, **mutation check**
   (`tools/mutation_check.py`: the tests must catch every deliberate bug), Windows smoke test, self-test of the
   exe, start-up and memory budget. When you add an important rule or fix a bug, add a mutation for it too.
6. Branch → PR → owner review → merge. Never push to `main`. Semantic versioning: bump `pyproject.toml`
   and `bangla_voice/__init__.py` together (a test checks this), add a `CHANGELOG.md` entry (English + Bangla),
   and tag `vX.Y.Z` to release.
7. Before a release, fill in a `docs/RELEASE-AUDIT-vX.Y.Z.md` (Part A–E). An open CRITICAL or HIGH item blocks
   the release.
8. Owner decisions go in `docs/DECISIONS.md` as an ADR. Ask the owner before any feature, UI or dependency change.
9. Add a line to **History** at the end of this file after every task.

## মালিকের নিয়ম (Rizo Reader থেকে নেওয়া, সবসময় মানতে হবে)
- **অগ্রাধিকার:** (১) বিল্ড কখনো ভাঙবে না → (২) ক্র্যাশ বা ফ্রিজ নয় (এখানে Enter বা কীবোর্ড আটকে যাওয়াও "ফ্রিজ") → (৩) কম CPU, RAM আর ব্যাটারি → (৪) প্রতিটা ফিচার ঠিক।
- **Claude = system architect:** কাজ শুরুর আগে `PLAN.md` এ পরিকল্পনা লেখা: কী, কেন, কোন ফাইল, ঝুঁকি, কীভাবে যাচাই, আকার। মালিককে জানানো। মালিক "বানাও" বা "কোড লেখো" বললে তবেই কোড।
- **কোড শুধু মালিকের কথায়:** নির্দেশনা পেলে আগে বলা "কী বুঝেছি"। মতামত চাইলে মতামত, সাথে একটা পরামর্শ।
- **তথ্য সবসময় দুই জায়গায়:** নতুন সিদ্ধান্ত বা কাজ শেষ হলে **CLAUDE.md** (সংশ্লিষ্ট অংশ + History) আর **PLAN.md** (অবস্থা) দুটোই আপডেট, তারপর `docs/STATUS.md`, তারপর commit + push।
- **সংশোধনের খাতা:** প্রতিটা ভুল ঠিক করলে নিচের "সংশোধনের খাতা"-য় এন্ট্রি:
  - মালিকের নির্দেশ (পারলে মালিকের নিজের শব্দে)
  - আসল কারণ, আর কীভাবে পাওয়া গেল
  - কীভাবে ঠিক হলো (ফাইল/ফাংশন)
  - কীভাবে যাচাই হলো, আর ল্যাপটপে পরীক্ষার অবস্থা
  - আগের কোনো সংশোধনের সাথে সম্পর্ক
- **কোড রিভিউ:** Rizo এর `PLAN.md` "🐞" ফরম্যাটে: ক. নিশ্চিত ভুল (মাত্রা, কোথায়, কখন, কী ভুল, সংশোধন, যাচাই) / খ. ঝুঁকি (আগে ডিভাইসে যাচাই, সমস্যা পেলে তবেই ঠিক) / গ. আগে থেকেই ছিল / ঘ. দেখা হয়েছে, ভুল পাওয়া যায়নি। PR এর আগে নিজের কোড রিভিউ, তারপর ব্রাঞ্চ বিল্ড, তারপর PR।
- **লাইসেন্স:** GPL বা AGPL কিছু অ্যাপে নয়। কোথাও থেকে কোড কপি নয়। নতুন লাইব্রেরির লাইসেন্স `docs/THIRD-PARTY-LICENSES.md` এ লেখা।
- **ছোট আর নির্দিষ্ট পরিবর্তন।** অপ্রয়োজনে নতুন package নয়; package ভার্সন না বলে আপগ্রেড নয়; UI বা ফিচার নিজে থেকে বদলানো নয়।
- **GitHub Actions এর খরচ:**
  - প্রাইভেট রিপোতে মাসে ২,০০০ মিনিট আর ৫০০ MB জায়গা, মালিকের সব রিপো মিলিয়ে।
  - Windows runner এর মিনিট সাধারণত ২ গুণ গোনা হয়।
  - শুধু MD বা docs বদলালে বিল্ড চলে না। পুরনো রান বাতিল হয়। artifact ১৪ দিন থাকে।
  - ঠিক হিসাব: GitHub → Settings → Billing।
  - ২০২৬-১২-১০ থেকে **এই রিপো Public** (ADR-009): এর মিনিট আর জায়গা ফ্রি, উপরের সীমা শুধু মালিকের প্রাইভেট রিপোতে (Rizo, RxHisab)। Public বলে কোনো চাবি বা ব্যক্তিগত তথ্য কখনো commit নয়।

### Rizo Reader (Android) থেকে কী নেওয়া হয়েছে, কী হয়নি (মালিক, 2026-11-27: "শুধু উইন্ডোজের জন্য যেগুলো লাগবে")
| Rizo এর নিয়ম | এখানে |
|---|---|
| অগ্রাধিকার, আগে প্ল্যান, কোড শুধু মালিকের কথায়, দুই জায়গায় তথ্য, সংশোধনের খাতা, 🐞 রিভিউ, mutation দিয়ে টেস্ট যাচাই, GPL নয়, ছোট পরিবর্তন, Actions এর খরচ | ✅ নেওয়া (উপরে) |
| Play Store policy চেকলিস্ট, Data safety, Trader status, AAB, keystore, Play pre-launch report, Play vitals | ❌ Android/Play-only। Windows সমতুল্য: SmartScreen/Defender (R7), code-signing সার্টিফিকেট (নিলে ব্যাকআপ বাধ্যতামূলক), README এর প্রাইভেসি লাইন, CI এর exe চালু হওয়ার টেস্ট আর `app.log` |
| "অ্যাপের সব লেখা শুধু ইংরেজিতে" | ❌ এখানে উল্টো: UI বাংলা (মালিকের মূল চাওয়া) |
| "কোড কমেন্ট বাংলায়" | ❌ কমেন্ট ইংরেজি (RxHisab এ মালিকের নিশ্চিত করা নিয়ম) |
| ৪ GB RAM ফোন, Android 10–15, ব্যাটারি/তাপ | Windows সমতুল্য: কম দামি ল্যাপটপ। CI তে চালু হওয়ার সময় ≤ ১০ সে আর মেমরি ≤ ২৫০ MB এর বাজেট, acceptance A18 |
| ফোনে পরীক্ষা ("মালিকের ফোনে পরীক্ষা বাকি") | মালিকের ল্যাপটপে পরীক্ষা (`docs/TEST-PLAN.md` §৪)। Windows 10 আর 11 দুটোতে পারলে ভালো |
| ZIP দিয়ে ফোন থেকে আপলোড | N/A: এই সেশন সরাসরি push করতে পারে |
| মালিককে মনে করানোর তারিখ (Trader ইত্যাদি) | N/A এখনো। দরকার হলে `docs/STATUS.md` এ লেখা |

## Working with the owner
Read `docs/owner/ABOUT-ME.md` (written for the Android app Rizo Reader; where it disagrees with this file, this file wins). In short:
- Reply in short, simple Bangla, with a one-line explanation for any technical word.
- The owner often uses voice typing, so infer the meaning of misspelled words; if unsure, ask in one line.
- "আগে বুঝাও" means explain only, no code. Build only when asked.
- Builds happen only in GitHub Actions. The owner tests this app on their own Windows laptop.

## Layout

| Path | Role |
|---|---|
| `bangla_voice/app.py` | Controller: Tk main loop, event dispatch, session lifecycle, `--self-test` entry |
| `bangla_voice/voice_detect.py` | **Pure** `SpeechGate`: is this 32 ms chunk the user speaking? (room noise, own voice level); `SileroDetector`: the speech model (T1.27) |
| `bangla_voice/segmenter.py` | **Pure.** Phrase cutting, initial/silence timeouts, breath and 5-minute limits (`Timing`) |
| `bangla_voice/mic_test.py` | **Pure.** The microphone test in Settings: verdicts, texts, which microphones to offer (T1.27) |
| `bangla_voice/chord.py` | **Pure.** Ctrl+Alt chord state machine |
| `bangla_voice/text_processing.py` | **Pure.** Spoken punctuation commands, spacing, Bangla digits |
| `bangla_voice/settings.py` | **Pure.** `settings.json` load/sanitize/save, `timing_from()` |
| `bangla_voice/engine.py` | `_AUDIO`: one PyAudio for the app's life, `_DETECTOR`: the speech model; capture thread (mic → voice filter → model → Segmenter) and recognition thread (prepared phrase → Google) per session |
| `bangla_voice/audio_prep.py` | **Pure.** 100 Hz high-pass voice filter (every chunk), quiet-phrase boost, short-phrase padding (T1.19) |
| `bangla_voice/google_speech.py` | Google free API request: raw PCM `audio/l16` over HTTPS, library's URL builder and parser (no FLAC) |
| `bangla_voice/translator.py` | Bangla → English via Google Translate's free endpoint (HTTPS, stdlib `urllib`); commands applied in Bangla first |
| `bangla_voice/winhook.py` | `WH_KEYBOARD_LL` hook: chord detection, swallows Enter/Esc during a session |
| `bangla_voice/winapi.py` | ctypes Win32 wrappers (SendInput, window styles, mutex…); no-ops off Windows |
| `bangla_voice/inserter.py` | `Typist` thread: clipboard paste or Unicode typing; `ForegroundTracker` |
| `bangla_voice/panel.py` | Floating no-focus glass panel: two Tk canvases (bar, › row), clicks by spot name; only the Tk thread calls it |
| `bangla_voice/panel_layout.py` | **Pure.** Panel position (corner, off-screen fallback), where every button sits (`bar_spots`, `row_spots`), glass alpha, click vs drag, mic/⚙/⇄ click rules, `HideWhenDone` (T1.46), colours, words |
| `bangla_voice/about.py` | **Pure.** About texts: "A&R Solution BD.", version, privacy, shortcut and welcome texts; `WEBSITE_URL` (https only) |
| `bangla_voice/updates.py` | Is there a new version? (T1.22): pure parsing/limits/rules and the words in Settings + `fetch()` (stdlib `urllib`, allowed https hosts only) |
| `bangla_voice/self_update.py` | Installs it (T1.40): download, SHA-256, `--start-check`, quiet moment, swap of the exe, way back |
| `bangla_voice/help_window.py` | The "?" window: three step cards, spoken signs, how to end (T1.35); its words are in `about.py` |
| `bangla_voice/wake.py` | **Pure.** `Events` queue and `Waker`: wakes the Tk thread when something arrives (T1.38) |
| `bangla_voice/welcome_window.py` | First-launch welcome window with the orange [Ctrl] + [Alt] keys, in the look of Settings (T1.24, T1.48) |
| `bangla_voice/look.py` | **Pure.** Colours and sizes of the Settings window, light and dark (T1.26) |
| `bangla_voice/ui_kit.py` | Cards, switches, side-by-side buttons, links, scroller, tooltip for the app's windows (T1.26) |
| `bangla_voice/settings_window.py` | Settings window (tray options, microphone, About, Donate, "Developed by" link last); posts the tray's events; takes focus |
| `bangla_voice/panel_art.py` | **Pure.** Pillow 4× supersampled pictures: microphone button, glass, rounded cards, pill, keys, switches |
| `bangla_voice/support.py`, `donate.py` | bKash Donate: number + texts (pure), and the Tk window; hidden until `BKASH_NUMBER` set |
| `bangla_voice/tray.py`, `icon.py`, `autostart.py` | pystray menu, Pillow icon, HKCU Run key |
| `bangla_voice/selftest.py` | `--self-test in.wav out.json`: raw PCM + HTTPS Google path check used by CI |
| `hooks/hook-speech_recognition.py` | PyInstaller hook: bundle only `version.txt` (no pocketsphinx, no GPL FLAC) |
| `hooks/hook-silero_vad_lite.py` | PyInstaller hook: the speech model's DLL, `.onnx` and licence |
| `tools/windows_smoke_test.py` | Windows-only smoke test run in CI |
| `tools/mutation_check.py`, `tools/screenshots.py` | Deliberate bugs the tests must catch (in parallel, on copies); pictures of the real windows (CI artifact "screenshots") |
| `tools/build_pyaudio.py` | Builds PortAudio (MME only) and PyAudio from source in CI; `--check` finds driver access (T1.37) |
| `tools/real_mic_test.py`, `mic-test.yml` | The real microphone code on Windows with a virtual sound device; stops the sound service on purpose (T1.36) |
| `tools/self_update_test.py`, `tools/make_update_json.py` | CI: the real exe updates itself from a pretend website and GitHub (T1.40); `update.json` with the exe's SHA-256 |
| `tools/google_noise_test.py`, `noise-test.yml` | Manual workflow: real Google on Bangla speech in noise (T1.27) |
| `.github/workflows/build.yml` | Windows CI: lint, audit, tests, smoke test, self-test of source and exe, start-up/memory budget, artifact, release on `v*` tags, weekly run |
| `docs/` | `STATUS.md`, `RISKS.md`, `TEST-PLAN.md`, `DECISIONS.md`, `RELEASE-AUDIT-*.md`, `features/`, `owner/`, `website/` (files for arsolutionbd.com) |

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
- **Events (T1.38):** put them only through `App.events.put`; the `Waker` wakes Tk. No polling timers while idle: `App._tick` (0.5 s) is the only
  one. Never open a modal window (`messagebox`) from an event: it stops Ctrl + Alt. After closing a window call `ui_kit.free_pictures`. Every window gets our icon through `ui_kit.set_window_icon(top)` (never Tk's `-default`).
- **Hotkey:** Ctrl+Alt fires on hold (0.25 s) or tap, never when another key joins in. Avoid
  `Ctrl+Shift` and `Alt+Shift`, which switch layouts for Avro/Bijoy users. Keep the `VK 0xE8` mask
  key so releasing Alt doesn't open menus.
- **Enter/Esc (fix log #15):** a key taken while speaking stays ours until its release, also when the session is over meanwhile; a gap of 1.5 s is a new press.
- **More than one screen (fix log #16):** ask `winapi.work_area(point)` for the screen the panel is on; without a point it is the main screen.
- **SendInput:** `INPUT` must include the `MOUSEINPUT` union member (sizeof 40 on x64), or
  SendInput silently fails.
- **Normalise Bangla text with NFC** before comparing. Don't use `\b` for Bangla, because vowel
  signs aren't `\w`; use the `(?<!\S)…(?!\S)` boundaries in `text_processing.py`.
- **Prefer clipboard paste** for Bangla. Restore the previous clipboard text, and never destroy
  non-text clipboard content (fall back to typing).
- **Google free API:** only through `google_speech.recognize()`: HTTPS (`GOOGLE_ENDPOINT`; the library default is
  plain http, risk R14), raw PCM `audio/l16` (never `recognize_google`/`get_flac_data`, which run the GPL
  `flac-win32.exe`, T1.10), and a timeout. Unofficial; the only engine; keep it behind `engine.py`.
- **Packaging:** the stock PyInstaller hook bundles 38 MB of pocketsphinx data and the FLAC programs. Our hook in
  `hooks/` must stay and keep only `version.txt` (speech_recognition reads it at import). CI fails if "flac"
  appears inside the exe.
- **Name:** users see `APP_NAME` (বাক্‌লিপি) / `APP_NAME_EN` (Baklipi) from `bangla_voice/__init__.py`; the exe is
  `Baklipi.exe`. Never rename the internal ids (`%APPDATA%\BanglaVoiceTyping`, mutex, Run value): settings and
  auto-start of existing users depend on them.
- **Panel:** recognised text is never shown in the panel (owner). Errors are "short word\ndetail": the word flashes
  on the panel for 3 s, the detail goes in a tray notification. After a session the panel stays (`idle`) until ✕
  (owner, T1.14), unless "কথা শেষে প্যানেল লুকাবে" is on (`hide_when_done`, off by default; `HideWhenDone` decides, `_tick` asks it, T1.46): while idle the microphone must be closed, `hook.capture_keys` off and no animation timer running.
  The bar's size never changes (owner, T1.16): the › row grows the window above the bar (below near the top of the
  screen) and `saved_pos` is always the bar's corner. The bar is one line, 204×42 (T1.39): mic · word · (EN) · › · ✕, with a
  gap between › and ✕; the arrow is ‹ while the row is open (owner, T1.17). The mic is always `MIC_COLOR` orange
  (not the Windows accent); typing is blue, waiting and "opening" grey. Settings and help take focus, so while a session
  runs they open only after it ends (`window_click_action`); the panel itself never takes focus. "শুনছি…" only after the
  microphone's first chunk (`engine._listen` posts "listening"); never invite speech before the app can hear (T1.25).
  ✕ is 3 px from the bar's right edge; while the row is open above, ✕ is only at the row's top-right (`close_top`) and
  the bar's ✕ place stays empty so ‹ does not move (T1.21, R24).
- **Microphone device (T1.25):** only `engine._AUDIO` touches PyAudio, always under `_MIC_LOCK` (fix log #8). It is
  created once (warmed 1.5 s after start), each session opens and closes one stream; the mic stays closed while idle.
  A failed open re-creates PyAudio once (R29). Never go back to `sr.Microphone` (it started PortAudio twice per session).
  Never call a blocking `stream.read` for more than `get_read_available()`: PortAudio waits for ever (fix log #12). Limits that must hold
  whatever happens go by the clock, not by the sound that arrived.
- **Microphone library (T1.37, ADR-025):** the exe holds our own build with MME only. Never ship the ready-made PyAudio wheel: it talks to the
  sound drivers (WDM-KS). `tools/build_pyaudio.py` runs before `pip install`; CI checks the library inside the exe.
- **Voice or noise (T1.27):** `SpeechGate` decides, not a fixed threshold. Measure the room on every chunk, also while the user speaks
  (fix log #10). The model may be missing or fail at any time: `voice=None` must always work. Its numbers were tuned on real Bangla speech
  (`docs/features/T1.27.md`); don't change them by feel. No noise removal before Google: measured, it does not help reliably. The microphone test
  and a session never run together (`engine.start` stops the test); nothing of the test is kept or sent.
- **Long texts (T1.44):** a Tk text line of more than 200 bytes (~70 Bangla letters) is cut inside a word on Windows. Wrapping texts only through `Kit.label`,
  `Kit.write` or `look.fit_lines`; Linux does not show the fault.
- **Glass (T1.26):** transparency only through `winapi.set_alpha` (Tk's `-alpha` may recreate the window and lose the no-focus styles); solid when
  Windows' transparency effects are off. Every word on the glass keeps 4.5:1 over any background (a test checks it).
- **Clipboard (T1.30):** write only through `winapi.set_private_clipboard` when typing, so dictated text stays out of Win + V.
- **Updates (T1.22, T1.40):** only `updates.fetch()` and `self_update.download()` go to the network, from a background thread; https and allowed
  hosts only, no personal data. The exe comes only from `updates.download_url()` (never an address from the file) and only with the right SHA-256.
  There is no switch for it (owner, T1.45); the description is in the README's privacy part. Never install while the user speaks or a window is open. The words between two versions (`--start-check`, `--updated`, `--update-failed`,
  `--show-panel`, `started.txt`) must never change: installed apps use them on versions that don't exist yet. After the exe is renamed nothing
  may be imported. The bKash number never goes into `update.json`. Its source is `docs/website/baklipi/update.json`; CI adds the SHA-256.
- **Microphone audio (T1.19):** every 32 ms chunk goes through `audio_prep.HighPass` before the level and the
  `Segmenter`; keep it cheap (pure Python, ~0.1 ms per chunk). Phrases go to Google through `engine.prepared`
  (boost, padding). A clear phrase (≥ 0.3 s speech) that Google can't understand shows "আবার বলুন" and must not raise
  the threshold; only short bursts count as noise. Don't change the owner's 1 s / 4 s / 8 s timings for tuning.
- **Translation (T1.11):** only through `translator.py`, HTTPS, short timeout, off by default. Any failure types the
  Bangla (never lose speech). Apply Bangla voice commands *before* translating; don't run English commands on the
  translation ("trial period" must not become "trial .").
- **Windowed exe has no stdout/stderr.** Log to `%APPDATA%\BanglaVoiceTyping\app.log`; never `print`.
- **Elevated apps** can't receive input from a non-elevated process (UIPI). Expected, not a bug.
- **pip-audit has one exception (ADR-022):** CVE-2026-137940 in Pillow's `ImageMath`. Never use `ImageMath` or open picture files; remove the
  exception when a fixed Pillow is out. Any other exception needs the owner's decision.
- **Words about Google (T1.41, ADR-028):** the app's Bangla texts say "সার্ভার", never "Google" (a test checks it), but must keep saying that the voice
  leaves the computer. The README names Google. A Microsoft Store copy needs more: the user's yes in the app (T1.42).
- **Never commit API keys.**

## Conventions

- Keep pure modules free of OS-specific imports, and add tests for every behaviour change (timings,
  chord rules, voice commands).
- New runtime dependencies go in `requirements.txt`; dev/build-only ones go in `requirements-dev.txt`. Exact versions (`==`) only (T1.31).
- Keep `.bat` files with CRLF line endings.

## সংশোধনের খাতা (মালিকের নির্দেশ → কারণ → কীভাবে ঠিক → যাচাই)

### #1 · 2026-11-27 · exe তে FLAC encoder থাকত না (T1.06)
- নির্দেশ: "কোড লেখা কমপ্লিট হলেও কোডটা আরেকবার চেক করো কথা ভুল আছে কিনা"
- কারণ: speech_recognition অডিও পাঠানোর আগে `flac-win32.exe` চালায়। PyInstaller এর হুক সেটা তুলত, সাথে ৩৮ MB অপ্রয়োজনীয় ডেটাও। নিজের হুক লেখার সময় দেখা গেল `version.txt`-ও লাগে (import এর সময় পড়ে)।
- ঠিক: `hooks/hook-speech_recognition.py`। এটা শুধু `flac-win32.exe` আর `version.txt` রাখে।
- যাচাই: CI তে exe এর self-test। Windows TTS এর অডিও থেকে Google ঠিক লেখা দিয়েছে। ল্যাপটপে: বাকি (A3)।

### #2 · 2026-11-27 · মাইক খোলা না গেলে অদ্ভুত এরর (T1.02)
- নির্দেশ: একই (কোড আবার চেক)
- কারণ: CI এর smoke test এর লগে `'NoneType' object has no attribute 'close'`। speech_recognition PyAudio এর `open()` এরর গিলে ফেলে `stream=None` রাখে।
- ঠিক: `engine._capture` এ `source.stream is None` দেখে পরিষ্কার এরর দেওয়া, তখন `__exit__` না ডাকা। প্যানেলে দুই লাইনের বাংলা বার্তা।
- যাচাই: smoke test এখন ঠিক `MIC_ERROR` লেখাটাই আশা করে। ল্যাপটপে: A13।

### #3 · 2026-11-27 · সেশনের মাঝে ভাষা বদলালে ভুল ভাষার কমান্ড (T1.02)
- কারণ: কোড পড়ে পাওয়া। `_type` মেনুর এখনকার ভাষা নিত, সেশনের ভাষা নয়।
- ঠিক: `app._type` এখন `session.language` নেয়।
- যাচাই: কোড রিভিউ। ল্যাপটপে: A15।

### #4 · 2026-11-27 · কণ্ঠ এনক্রিপশন ছাড়া (http) Google এ যেত (T1.07, CRITICAL, R14)
- নির্দেশ: "প্রথমে প্লান… তারপরে রিক্সানালাইসিস… প্রফেশনাল ডেভেলপার যেভাবে"
- কারণ: রিস্ক অ্যানালাইসিসের সময় লাইব্রেরির সোর্স পড়ে পাওয়া। `ENDPOINT = "http://www.google.com/speech-api/v2/recognize"`।
- ঠিক: `engine.GOOGLE_ENDPOINT` (https), প্রতিটা কলে `endpoint=` দেওয়া।
- যাচাই: `test_security.py`, mutation #5, CI self-test ("recognised correctly over HTTPS")।

### #5 · 2026-11-27 · অপ্রত্যাশিত এররে সেশন আটকে যেত, Enter কাজ করত না (T1.08, HIGH)
- নির্দেশ: "Rizo Reader… প্রটোকল মেইনটেইন করে… ইঞ্জিনিয়ার হিসেবে সেইভাবে তুমি কাজটা কর"
- কারণ: কোড রিভিউ (Rizo ফরম্যাট)। recognition থ্রেড শুধু `RequestError`/`OSError` ধরত। `http.client.IncompleteRead` বা ভাঙা JSON (`ValueError`) এলে থ্রেড মরে যেত, "done" আসত না। তখন প্যানেল "লিখছি…" এ আটকে থাকত, আর Enter ধরে রাখা থাকত যতক্ষণ না Esc চাপা হয়।
- ঠিক: `engine._recognise` এখন সব এরর ধরে, আর `finally` তে সবসময় "done" পাঠায়। দ্বিতীয় পাহারা: `app._watchdog` ক্যাপচার শেষের ৬০ সেকেন্ড পরে সেশন জোর করে শেষ করে।
- যাচাই: আগে টেস্ট লিখে লাল দেখা (`test_unexpected_error_still_finishes_session`), তারপর ঠিক করে সবুজ। mutation #7।

### #6 · 2026-11-27 · Esc এর পরেও লাইনে থাকা লেখা টাইপ হতো (T1.08)
- কারণ: কোড রিভিউ। কোড বলে "Esc = যা টাইপ হয়নি তা বাদ", কিন্তু `Typist` এর লাইনে থাকা লেখা সেটা দেখত না।
- ঠিক: `Typist.submit(..., is_cancelled=session.cancelled.is_set)`। টাইপের ঠিক আগে যাচাই হয়।
- যাচাই: আগে টেস্ট লিখে লাল দেখা (`test_typist.py`), তারপর ঠিক। mutation #8। ল্যাপটপে: A8।

### #7 · 2026-12-10 · Word বা ব্রাউজার থেকে কপি করা লেখার ফরম্যাট হারাত (T1.13, review ক-২)
- নির্দেশ: "তোমার সব পরামর্শ মেনে নিলাম কোড লেখা শুরু করো" (ক-২ এর পরামর্শ: ফরম্যাট থাকলে টাইপ মোড)
- কারণ: T1.08 এর কোড রিভিউতে পাওয়া। পেস্ট মোড আগের clipboard এর শুধু সাধারণ লেখা ফিরিয়ে দিত। Word/ব্রাউজারের HTML, RTF বা ছবি হারিয়ে যেত।
- ঠিক: `winapi.clipboard_state()` (HTML Format, Rich Text Format, ছবি, ফাইল আছে কিনা; clipboard না খুলে), pure `inserter.must_type()`। থাকলে সেবার টাইপ মোড।
- যাচাই: আগে টেস্ট লেখা (`test_typist.py`, ২টা), mutation #10, smoke test (non-fatal)। ল্যাপটপে: A22।
- সম্পর্ক: T1.04 এর "ছবি বা ফাইল থাকলে টাইপ" নিয়মের বিস্তার।

### #8 · 2026-12-10 · Esc এর পরপরই আবার বলা শুরু করলে অ্যাপ বন্ধ হয়ে যেত (T1.14, HIGH)
- নির্দেশ: "বানাও" (T1.14: মাইকে ক্লিক বা Ctrl + Alt এ আবার বলা, "দুইটা অপশনই রাখতে হবে")
- কারণ: CI এর নতুন smoke test (আসল `App`: Esc, তারপর সাথে সাথে মাইক ক্লিক আর Ctrl + Alt) কোনো লেখা ছাড়াই বন্ধ হচ্ছিল।
  faulthandler চালু করে দেখা গেল "Windows fatal exception: access violation": দুটো থ্রেড একসাথে `pyaudio.PyAudio()`
  এর ভেতরে। আগের সেশনের মাইক থ্রেড তখনো মাইক বন্ধ করছিল, নতুনটা খুলছিল; PortAudio থ্রেড-নিরাপদ নয়। আগেও Esc এর
  পরপর Ctrl + Alt চাপলে হতে পারত; T1.14 এর পরে (অপেক্ষার প্যানেলে এক ক্লিক) অনেক সহজে হয়।
- ঠিক: `engine._MIC_LOCK`: এক সময়ে একটাই সেশন মাইক ব্যবহার করে। নতুন সেশন আগেরটা মাইক বন্ধ করা পর্যন্ত অপেক্ষা করে
  (সর্বোচ্চ ৫ সে, তারপর "মাইক ব্যস্ত"); অপেক্ষার মধ্যে বাতিল হলে মাইক খোলেই না।
- যাচাই: আগে টেস্ট লিখে লাল দেখা (`test_a_new_session_waits_until_the_last_one_closed_the_microphone`: একসাথে ২টা
  মাইক), তারপর ঠিক করে সবুজ। mutation #19। CI smoke test (আসল `App`)। ল্যাপটপে: A39।
- সম্পর্ক: #5 এর মতোই অগ্রাধিকার ২ (ক্র্যাশ বা ফ্রিজ নয়)। smoke test এ এখন faulthandler আর line buffering থাকে।

### #9 · 2026-12-13 · Ctrl + Alt এর সাথে সাথে বলা শব্দ হারাত, মাইক কম সংবেদনশীল হতো (T1.19)
- নির্দেশ: "কিছু সিঙ্গেল শব্দ… ওই ভুলটা আমি এডিট করে শুধু একটা সিঙ্গেল শব্দ এডিট করবো, এটা আসতে চায় না, এগুলো ঠিক করা যায় কিনা দেখো"
- কারণ: কোড পড়ে পাওয়া। প্রথম ০.২ সেকেন্ড (৬ টুকরা) শুধু ঘরের শব্দ মাপার জন্য, কথা আছে কিনা দেখাই হতো না। একটা শব্দ বলে
  ঠিক করতে গেলে মানুষ Ctrl + Alt চেপেই বলে, তাই শব্দটা ওই সময়ে পড়ে হারাত। মাপটা median ছিল, তাই শব্দটাই "ঘরের শব্দ" হয়ে
  threshold বাড়িয়ে দিত, পরের কথাও ধরা কঠিন হতো।
- ঠিক: `segmenter._end_calibration`: শান্ত মুহূর্ত (নিচের চতুর্থাংশ) থেকে মাপা, আর মাপার টুকরায় কথা থাকলে সেখান থেকেই phrase শুরু।
  সাথে T1.19 এর বাকি টিউনিং (ছাঁকনি, আগে-পরে বেশি অডিও, ছোট শব্দে নীরবতা, "আবার বলুন")।
- যাচাই: আগে টেস্ট লিখে লাল দেখা (`test_a_quick_word_spoken_during_calibration_is_not_lost`: শুধু "timeout"), তারপর ঠিক করে
  সবুজ; আস্তে বলা শব্দের টেস্ট (median এর mutation এটা ধরে)। mutation ২টা। ল্যাপটপে: A52, A53।
- সম্পর্ক: R4 (কথা শুরু/শেষ ভুল বোঝা)। নতুন ঝুঁকি R26।

### #10 · 2026-12-22 · কথার মাঝে ফ্যান বা অন্য শব্দ শুরু হলে শোনা আর নিজে থামত না, মাইক খোলা থাকত (T1.27, HIGH, R31)
- নির্দেশ: "স্পেশালি শব্দের মধ্যে যেন মানুষের গলা ভালোভাবে চিনতে পারে"
- কারণ: নকল অডিও দিয়ে `segmenter.py` চালিয়ে পাওয়া। "জোরে" মানেই "কথা" ধরা হতো, আর ঘরের শব্দ মাপা হতো শুধু চুপ থাকার সময়। কথার মাঝে শব্দ
  শুরু হলে চুপ থাকার সময়টা আর আসত না। T1.19 এর পরে লম্বা অস্পষ্ট শব্দে threshold ও বাড়ত না।
- ঠিক: `voice_detect.SpeechGate` (ঘর সবসময় মাপা, নিজের গলার চেয়ে অনেক দুর্বল গলা বাদ) + Silero মডেল; `segmenter.py`: ৬০ সেকেন্ড দম না পেলে "শব্দ বেশি"
  বলে শেষ, সর্বোচ্চ ৫ মিনিট।
- যাচাই: আগে টেস্ট লিখে পুরনো কোডে ১২টা লাল দেখা, তারপর সবুজ। আসল বাংলা কথা + শব্দের ৩৪৪টা মিশ্রণে: নিজে শেষ ৪৬% → ৮৯%, কথা থাকে ১০০%।
  mutation ১৩টা। ল্যাপটপে: A72–A76। সীমা: নিজের গলার সমান জোরের টিভি আলাদা করা যায় না।
- সম্পর্ক: #9 (শব্দ মাপা), R4, R26।

### #11 · 2026-12-22 · "মুখে দাড়ি আছে" লেখা হতো "মুখে। আছে" (T1.29)
- নির্দেশ: "তোমার সবগুলো পরিকল্পনা গ্রহণ করলাম"
- কারণ: বিশ্লেষণের সময় আসল `process_transcript` চালিয়ে পাওয়া। "দাড়ি", "কমা", "কোলন" সবসময় চিহ্ন হতো, সাধারণ শব্দ হলেও।
- ঠিক: `text_processing._is_ordinary_word`: শুধু পরিষ্কার পাশের শব্দ থাকলে শব্দ থাকে, বাকি সব আগের মতো চিহ্ন। বাক্যের শেষের "দাড়ি" সবসময় "।"।
- যাচাই: ২৮টা বাক্যের টেস্ট (আগে ১২টা লাল), mutation ২টা। ল্যাপটপে: A82।

### #12 · 2026-12-24 · মাইক থেকে শব্দ আসা বন্ধ হলে অ্যাপ আটকে থাকত (T1.36, HIGH, R35)
- নির্দেশ: "তোমার কোড পর্যালোচনা করবা… কোন জায়গায় যদি কোন ফল পাও আমাকে জানাবা তারপরে সংশোধন করবা"; পরে "তৈরি করো সব সমস্যার ঠিক করে"
- কারণ: PortAudio এর `ReadStream` শব্দ না এলে চিরকাল অপেক্ষা করে (সোর্স পড়ে আর নকল মাইকে চালিয়ে পাওয়া)। হেডসেট খুললে বা ল্যাপটপ ঘুমালে প্যানেল
  "শুনছি…" তে আটকে থাকত, Enter কাজ করত না, আর `_MIC_LOCK` ছাড়ত না বলে পরে সবসময় "মাইক ব্যস্ত"। সব সময়সীমা শব্দ গুনত, ঘড়ি নয়।
- ঠিক: `engine._MicStream.read` আগে দেখে কতটা শব্দ এসেছে; ৩ সে. (প্রথমবার ১০ সে.) কিছু না এলে `MicrophoneStalled`: বলা অংশ লেখা হয়, "মাইক চুপ", মাইক
  বন্ধ, PortAudio নতুন করে। দ্বিতীয় পাহারা `App._watch` (ঘড়ি ধরে)।
- যাচাই: আগে ৯টা টেস্ট লিখে লাল দেখা, তারপর সবুজ; mutation ৫টা; CI তে ভার্চুয়াল মাইকে আসল Windows সাউন্ড সার্ভিস বন্ধ করে (`mic-test.yml`):
  সেখানে Windows চুপ না থেকে error দেয়, তাই error ও একই পথে (বলা অংশ লেখা হয়)। ল্যাপটপে: A95, A96।
- সম্পর্ক: #5 (আটকে থাকা সেশন), #8 (`_MIC_LOCK`)।

### #13 · 2026-12-24 · তীরে (›) এক ক্লিকে সারি খুলত না (T1.34)
- নির্দেশ: "এক ক্লিকেই উপরের বাংলা টু ইংলিশ সেটিংস এবং অন্যান্য অপশন ওপেন হবে"
- কারণ: কোড পড়ে পাওয়া (ল্যাপটপে মাপা নয়)। ক্লিকের সময় আঙুল ৪ পিক্সেল নড়লেই "প্যানেল টানা" ধরা হতো, ক্লিক বাদ যেত; স্ক্রিনের স্কেলও ধরা হতো না।
  ডাবল-ক্লিক করলে খুলে সাথে সাথে বন্ধ হতো।
- ঠিক: `panel_layout.is_drag` (বোতামে ১২ পিক্সেল, স্কেল সহ), যে বোতামে চাপা শুরু সেটাই ক্লিক, বোতামের জায়গা বারের পুরো উচ্চতা, ডাবল-ক্লিক একবার গোনা।
- যাচাই: আগে টেস্ট লিখে তারপর কোড; mutation ২টা; smoke test এ ৮ পিক্সেল নড়া ক্লিক। ল্যাপটপে: A92।
- সম্পর্ক: R24 (বোতাম ভুলে চাপা)।

### #14 · 2026-12-25 · লম্বা লেখায় "সার্ভারে" এর এ-কার আলাদা হয়ে গোল দাগে বসত (T1.44)
- নির্দেশ: "এনক্রিপ্টেড হয়ে সার্ভারে র এ কার হবে এই বানানটা ভুল… স্ক্রীনশটে দেখো শুধু এই একটা বানান ঠিক করো"
- কারণ: বানান ঠিক ছিল, আঁকা ভুল ছিল। Windows এ Tk এক লাইন ২০০ বাইটের (~৭০ অক্ষর) টুকরায় আঁকে আর শব্দের মাঝেও কাটে (`tkWinFont.c`, সোর্স পড়ে; হিসাবের কাটা
  আর মালিকের ছবির কাটা একই জায়গায়)। T1.43 এ শুধু অক্ষর মেলানো হয়েছিল, আঁকা নয়।
- ঠিক: `look.fit_lines`: লাইন শব্দের ফাঁকে ভাঙা হয়, কোনো লাইন ২০০ বাইট ছাড়ায় না। `ui_kit.Kit.label`/`write`, `WarmCard.words`, স্বাগতম জানালা এটা ব্যবহার করে।
- যাচাই: আগে টেস্ট লিখে লাল দেখা (৪৫টা), তারপর সবুজ; mutation ১টা; CI তে আসল Windows এ শব্দটার ছবি একা আঁকা শব্দের সাথে পিক্সেল ধরে মেলানো।
- সম্পর্ক: T1.41, T1.43।

### #15 · 2026-12-30 · Esc একটু বেশি চেপে রাখলে সেটা মালিকের লেখার অ্যাপেও চলে যেত; মাঝে মাঝে Enter কাজ করত না (T1.48)
- নির্দেশ: "কোড যদি সংশোধন করা লাগে কোথাও… সংশোধন করো"
- কারণ: কোড রিভিউতে পাওয়া (ল্যাপটপে কেউ জানায়নি)। Esc চাপলেই সেশন শেষ হয়, আর Windows চেপে ধরা বোতাম সেকেন্ডে ~৩০ বার আবার পাঠায়; সেশন শেষ বলে সেগুলো আর আটকানো হতো না, তাই ফর্ম বা ডায়ালগ
  বন্ধ হতে পারত। আবার Win + L বা UAC এর সময় বোতাম ছাড়ার খবর না এলে পরের Enter কে "একই চাপা" ধরে বাদ দেওয়া হতো।
- ঠিক: `winhook._handle`: কথা বলার সময় চাপা বোতাম ছাড়া পর্যন্ত আমাদের; ১.৫ সেকেন্ডের বেশি ফাঁক মানে নতুন চাপ।
- যাচাই: আগে টেস্ট লিখে ২টা লাল দেখা (`tests/test_winhook.py`), তারপর সবুজ; mutation ২টা; smoke test। ল্যাপটপে: A109।
- সম্পর্ক: #5, #6 (Enter আর Esc)।

### #16 · 2026-12-30 · দ্বিতীয় মনিটরে তীরের সারি স্ক্রিনের বাইরে খুলতে পারত; মনিটর খুলে নিলে প্যানেল হারাত (T1.48)
- নির্দেশ: একই (কোড রিভিউ)
- কারণ: কোড পড়ে পাওয়া। সারি উপরে আঁটবে কিনা সেটা সবসময় মূল স্ক্রিন দেখে ঠিক হতো। আর প্যানেল সামনে থাকা অবস্থায় `Panel.show` আর দেখত না জায়গাটা এখনো কোনো স্ক্রিনে আছে কিনা।
- ঠিক: `winapi.work_area(point)`, `Panel._opens_above`, `Panel.show`।
- যাচাই: smoke test এ নকল দ্বিতীয় স্ক্রিন। আসল দুই মনিটরে দেখা হয়নি (A112)।
- সম্পর্ক: T1.16 (সারি), T1.09 (জায়গা মনে রাখা)।

## History
- 2026-11-27: T0.01 first version (Ctrl+Shift+B, settings window). PLAN.md and CLAUDE.md added.
- 2026-11-27: T1.01–T1.06: Ctrl+Alt hold/tap hotkey, Gboard-style dictation (1 s phrase pause, 5 s auto-stop, 8 s
  initial wait, Enter/Esc), floating no-focus panel, tray and auto-start, own Win32 hook and SendInput, Windows CI
  with smoke test and real-Google self-test of the exe. CI found and fixed an unopenable-microphone crash path.
- 2026-11-27: T1.07: adopted the owner's `ENGINEERING_PROTOCOL.md` (copied from RxHisab) with a risk table, test
  plan, ADRs, CHANGELOG, STATUS, release audit and feature notes, plus CI gates for lint, audit, security and
  performance. Risk analysis found that voice went to Google over plain HTTP; it now always uses HTTPS. Version
  1.1.0 waits for the owner's acceptance test.
- 2026-11-27: T1.08: applied Rizo Reader's working rules (owner: "Rizo Reader… প্রটোকল মেইনটেইন করে… সেইভাবে তুমি
  কাজটা কর"): owner rules and fix log in this file, code review in the 🐞 format (PLAN.md), a mutation check
  (8/8 deliberate bugs caught, runs in CI), licence audit (`docs/THIRD-PARTY-LICENSES.md`; `flac-win32.exe` is
  GPL-2.0, so a replacement waits for the owner's decision), CI economy (docs-only pushes skip the build,
  concurrency, 14-day artifacts, least-privilege release job, actions off Node 20). Fixed two bugs found in review
  (#5 stuck session, #6 Esc). Measured on CI: cold start 1.48 s, memory 56 MB, exe 22.3 MB.
- 2026-11-27: Owner: keep only the Rizo rules that fit a Windows app. Added the taken/not-taken table above (Play,
  AAB, keystore, English-only UI, Bangla comments not taken; Windows equivalents named). Added `docs/INSTALL.md`
  (download from Actions/Releases, SmartScreen, Defender, microphone permission, update, uninstall).
- 2026-11-27: Market analysis (owner's question on ads/Pro income) in `docs/MARKET-ANALYSIS.md`: competitors exist
  (Azadi 24 free + Pro ৳290/month, Borno, Okkhor, MuktoKontho); desktop ads not viable; do not sell Pro on the
  free Google key (personal/testing only); suggested: free now + Microsoft Store, Pro later with Bijoy/SutonnyMJ
  output and an offline engine. No code changed.
- 2026-11-27: Owner accepted the market plan (ADR-007). PLAN.md: phase 4 (free release, Microsoft Store, promotion)
  and phase 5 (Pro), plus §8 on offline Bangla engines (Whisper fine-tunes ~11–18% WER, AI4Bharat licence unclear,
  MMS non-commercial) with a proposed side-by-side test against Google. No code changed.
- 2026-12-09: Owner's first real use on the laptop: Ctrl+Alt + Bangla works well (the message itself was dictated
  with the app). Next-version notes (T1.09, no code yet): move the panel to a corner, make it much smaller, and stop
  showing recognised text inside the panel (text only appears in the target app). FLAC removal renumbered T1.10.
- 2026-12-09: Owner added to T1.09 (plan only): drag the panel anywhere and remember the spot; the mic looks jagged
  (Tk Canvas has no anti-aliasing), so draw it smoothly (Pillow supersampling + the Windows icon font); make it look
  like Win+H (rounded bar, follows Light/Dark, accent mic). Plan in PLAN.md 🛠️ T1.09; version 1.2.0.
- 2026-12-09: Owner accepted the T1.09 suggestions (start bottom-right, follow Light/Dark theme). No code yet: the owner
  will add more fixes first, then all of them are built together as 1.2.0.
- 2026-12-09: Owner: end the session after 4 s of silence instead of 5 (added to the T1.09 list; default only, no code yet).
- 2026-12-09: Owner decided to drop the GPL `flac-win32.exe` (T1.10: send raw PCM `audio/l16` over HTTPS, reuse the
  library's URL builder and parser, hook keeps only `version.txt`). Code was started and then stopped at the owner's word
  ("code লেখার দরকার নাই"); the draft was removed, nothing pushed. Plan is in PLAN.md; built together with T1.09 on "বানাও".
- 2026-12-09: Owner asked about selling on the own website: possible for Pro only (not on the free Google key).
  Flow, costs and website-vs-Store table in `docs/MARKET-ANALYSIS.md` §10. No code.
- 2026-12-09: Owner asked if the free version may use Google's free engine for everyone: works technically, but no
  explicit permission (grey area; key meant for Chrome, may be revoked). Advice: keep it in the free version, don't
  call it an official Google service, keep the weekly CI check, keep the offline engine as plan B
  (`docs/MARKET-ANALYSIS.md` §11).
- 2026-12-09: Owner decided (ADR-008): the app stays fully free, no Pro; a Donate option shows the owner's bKash number
  (Send Money, copy button) in the tray menu. Added to the T1.09 list; the owner will send the number. No code.
- 2026-12-09: Owner: no offline engine at all (not even plan B; risk R2 accepted). The owner will open a new bKash
  account and send the number for the Donate option.
- 2026-12-10: GitHub emailed that free Actions storage was 100% used (all private repos: ~670 MB of 500 MB). Advised
  against a second free account (GitHub allows one per person). With the owner's OK deleted six old artifacts (165 MB);
  the owner made this repo public (ADR-009, risk R17); verified. Rizo Reader and RxHisab stay private. No code changed.
- 2026-12-10: Owner: "নাম পরিবর্তন করে এটা দাও Baklipi আর তোমার সব পরামর্শ মেনে নিলাম কোড লেখা শুরু করো". Built version
  1.2.0: T1.09 (Win+H-style 216×56 panel, Pillow-smoothed mic with the Windows icon font, Light/Dark + accent, drag
  with remembered spot and off-screen fallback, tray reset, no text in panel, short error word + notification, 4 s
  silence, bKash Donate hidden until the number is set), T1.10 (raw PCM to Google, GPL FLAC gone from code and exe),
  T1.12 (name বাক্‌লিপি / Baklipi.exe, internal ids kept), T1.13 (formatted clipboard → type, fix log #7).
  91 unit tests, mutation 13/13. Translation (T1.11) is planned for 1.3.0. ADR-010.
- 2026-12-10: CI green for 1.2.0 (`af1a402`): Google recognised raw PCM over HTTPS (source and exe), no FLAC in the
  exe, cold start 2.05 s (target < 2 s; watch, A18), 57 MB. The first run failed only in the smoke test (it pasted
  from its own Tk thread, and a Bangla message crashed the cp1252 console); the test was fixed, not the app.
- 2026-12-10: Owner ran 1.2.0 on the laptop: "পারফেক্ট হয়েছে". New request T1.14 (plan only, "এখন কোড লিখোনা"): the
  panel stays on screen after a session (idle: grey mic, "ক্লিক করে বলুন"; click the mic to speak again) and goes
  only on ✕. Idle keeps the mic closed, Enter/Esc unswallowed, no animation. Plan in PLAN.md 📌, risk R21.
  Owner added: both ways must start speaking, Ctrl+Alt and a click on the mic ("দুইটা অপশনই রাখতে হবে").
- 2026-12-10: Owner accepted the T1.14 suggestions (Esc keeps the panel, hidden at start-up, ships with 1.2.0; ADR-011)
  and asked whether translation can go into this version: yes; T1.11 plan detailed and proposed for 1.2.0 (off by
  default, experimental, Bangla kept on failure; risks R22, R23). No code yet; waiting for "বানাও".
- 2026-12-10: Owner: "বানাও". Built T1.14 (panel stays on screen after a session, idle "ক্লিক করে বলুন"; mic click or
  Ctrl+Alt speaks again; Esc keeps the panel; only ✕ hides it; idle = mic closed, keys released, no timer) and T1.11
  (Bangla → English, experimental, off by default; tray toggle, "EN" badge, Bangla typed on failure, notice once) in
  1.2.0. 112 unit tests, mutation 18/18, smoke test drives the real `App`. ADR-011, risks R21–R23.
- 2026-12-10: CI found a crash (fix log #8): Esc then an immediate new session ran PyAudio in two threads at once
  (access violation). One microphone user at a time now (`engine._MIC_LOCK`); test written first, mutation 19/19.
- 2026-12-10: Google returned "i eat rice" in CI; `translator.polish()` capitalises "I"/sentence starts and keeps the
  Bangla end mark (never rewords). CI green (`bb9aed5`): 121 tests, mutation 20/20, live "I eat rice.", 1.96 s, 57 MB.
- 2026-12-10: Owner (plan only, "পরের ভার্সনে এটা তৈরি করব"): T1.15 for 1.3.0, a ⚙ settings icon next to ✕ in the
  panel and a Settings window with an About section ("A&R Solution BD." plus a clickable https website link, hidden
  until the owner gives the address). Plan and 4 open questions in PLAN.md ⚙️ T1.15. No code.
- 2026-12-11: Owner could not find the translation option in the tray menu (it was off by default; explained how to
  turn it on). Owner asked (plan only) for a one-click translation on/off button on the panel: T1.16 for 1.3.0. No code.
- 2026-12-11: Owner corrected the design ("তুমি ভুল বুঝেছো"): the panel keeps its size; a › arrow opens an extra part with
  translation on/off and ⚙ Settings; Settings has About (A&R Solution BD.) and Donate. T1.16 rewritten (row opens above
  the panel; proposed settings list), T1.15's wider-panel idea dropped. Donate already built, hidden until the number. No code.
- 2026-12-11: Owner asked about a ৳100 lifetime Pro (translation paid, refund if Google stops). Advised against (Google's
  terms, public code, per-use cost of the official API). Owner: keep it free for now. ADR-008 update. No code.
- 2026-12-11: Owner: "নতুন ভার্সনের জন্য তুমি কোড লেখা শুরু করো… টোটালটা কমপ্লিট কর". Built 1.3.0 (T1.16, ADR-012; plan
  suggestions as defaults): › arrow under ✕ (bar size unchanged), a row above the bar with the বাং/EN switch, ⚙ Settings
  and ?; new `about.py` and `settings_window.py` (tray options + About with "A&R Solution BD.", website link hidden until
  the address is set, privacy, help, Donate); ⚙/? while speaking open after the session; row state remembered.
  147 unit tests, mutation 25/25, smoke test extended.
- 2026-12-11: CI green for 1.3.0 (`6dc2195`): every smoke check (row opens above with the bar in place, below near the
  top, all row clicks, real `App` settings window with the company), Google speech and "I eat rice.", 1.48 s, 58 MB.
  Two red runs before were test-only (helper defined after its check; the test's Tk root freed in the microphone
  thread, Tcl abort): the smoke test now runs `gc.collect()` after every check. App code unchanged.
- 2026-12-11: Owner (sent from another chat, plan only, "don't build it now"): T1.17 for the next version (1.3.1), the
  small bar in one line: mic left, a sideways › arrow on the right and ✕ right next to it (now ✕ sits above a downward
  arrow). Plan in PLAN.md ↔️ T1.17: two side-by-side buttons cost ~25 px of word room, so the suggestion is a 240 px
  bar (was 216); ‹ when the row is open; the row still opens above. Two questions for the owner. No code.
- 2026-12-11: Owner decided T1.17 (ADR-013, still plan only): 240 px bar yes, ‹ when open yes; new: the mic orange
  instead of the Windows accent blue. Suggested `#CA5010` (white mic keeps 4.5:1; bright `#F7630C` would turn the mic
  black by the contrast rule), also for the বাং/EN switch; one open question (which orange). No code.
- 2026-12-11: Owner (plan only, "এখন কোড লেখার কোন দরকার নাই"): T1.18 for 1.3.1 with T1.17, the বাং/EN switch becomes one
  Gboard-style button "বাংলা ⇄ English"; a click turns translation on, another off (still Bangla → English only).
  Suggested: orange when on, ⚙ without its word to make room. Plan in PLAN.md ⇄ T1.18. No code.
- 2026-12-12: Owner corrected T1.18 (plan only): keep the short words, replace the divider with a two-headed arrow:
  "বাং ⇄ EN" (one arrow বাং → EN, one EN → বাং); a click turns it orange and starts translating. The earlier "বাংলা ⇄
  English" reading and the dropped "সেটিংস" word are withdrawn. Plan in PLAN.md ⇄ T1.18. No code.
- 2026-12-13: Owner: "আমার জন্য কোড লেখা শুরু করো এবং কমপ্লিট করে আমাকে একটা ডাউনলোড লিংক দাও", plus mic tuning (single-word
  corrections often missing; "ব্যবহারকারীর কথার দিকে যেন ফোকাস করে মাইক্রোফোন"). Built 1.3.1 (ADR-014): T1.17 one-line bar
  (240 px, mic · word · › · ✕, ‹ when open, orange `#CA5010` mic, typing blue), T1.18 one "বাং ⇄ EN" button (whole pill orange
  when on), T1.19 (fix log #9: a word in the first 0.2 s was lost; new `audio_prep.py` with a 100 Hz voice filter, boost
  and padding; 0.5 s/0.4 s around phrases; "আবার বলুন"). 172 unit tests, mutation 35/35, smoke and self-test extended.
- 2026-12-13: Owner asked (opinion only) whether the app should be named "বাংলা ভয়েস টাইপিং" so people searching for it
  find it. Suggested: keep বাক্‌লিপি and add the words as a subtitle (window titles, README, release, Store listing);
  plan in PLAN.md 🔎 T1.20, no code until the owner decides.
- 2026-12-13: CI green for 1.3.1 (`ad03141`, run 49071519150): 171 unit + 1 skip, mutation 35/35, every smoke check (one
  line mic < word < › < ✕, drawn mic `#CA5010`, ‹ when open, ⇄ toggles, "আবার বলুন" in the real `App`), real Google on the
  filtered audio (source and exe), "I eat rice.", cold start 1.84 s, 58 MB, exe 22 MB. The run before stopped in the
  mutation check (a Bangla mutation name on the cp1252 console); the tool now prints UTF-8. App code unchanged.
- 2026-12-13: Owner: tagline, website link and bKash number go into the next version together, not 1.3.1 ("এইবার থাক";
  ADR-015, T1.20 accepted). Waiting for the website address and the bKash number; no code. Asked what is left: laptop
  test A1–A56, the two values, release (audit, PR, tag), then Microsoft Store.
- 2026-12-13: Owner (plan only, next version, "এই ভার্সনে না"): T1.21: round the corners of "বাং ⇄ EN", "A&R Solution BD."
  bold with the website next to it, ✕ to the top-right corner while the row is open and further right on the small bar
  (the gap looks odd). Suggested 6 px corners drawn with Pillow, 3 px gap (Windows 11 clips round corners). Plan and two
  questions in PLAN.md 🎨 T1.21. No code.
- 2026-12-13: Owner answered T1.21 (6 px corners; while the row is open ✕ is only at the top, not on the bar). Owner
  asked again about a paid Pro for translation only (৳200 via bKash, first month free). Advice: possible only on an
  official paid translation API (key on our own small server, never in the public app), as a monthly plan with a word
  limit, not lifetime; never sell the free Google endpoint. Waiting for the owner's decision; ADR-008 unchanged. No code.
- 2026-12-13: Owner: use Google's official translation in the future, see growth over 6 months; asked for a cost/customer
  estimate (৳200/6 months, ৳700 or ৳1,000/year) and whether the free endpoint is forbidden. `docs/MARKET-ANALYSIS.md` §12:
  $20 per million characters after 500k free; ~৳43/month for 3,000 words; plans need word limits; ৳1,000/year suggested;
  no explicit "no commercial use" line found, but no permission either, so never sell it. No code.
- 2026-12-13: Owner: translation will mostly serve office emails (10–20 a day). `docs/MARKET-ANALYSIS.md` §13: 100 words ≈
  ৳1.44; a typical employee ~৳190/month, export staff ~৳475, maximum ~৳950; suggested capped plans (৳1,000/year 5,000
  words/month, ৳200/month 12,000, ৳500/month 30,000, top-up ৳100 = 5,000) and other user groups. No code.
- 2026-12-13: Owner asked about Microsoft's translation, cheaper Pro/Max-style tiers, a daily free amount and whether a domain or
  paid hosting is needed. `docs/MARKET-ANALYSIS.md` §14: Microsoft supports Bangla, $10 per million characters (100 words ≈ ৳0.72);
  suggested 1 free email (150 words) a day, plans ৳49/৳99/৳199/৳499 a month with word limits; Cloudflare Workers' free plan is
  enough for the key-holding server; a domain is optional. No code.
- 2026-12-13: Owner (plan only, "প্লানটা তুলে রাখ"): how will people who download now learn about Pro later? T1.22 in PLAN.md
  🔔: the app reads a small `update.json` every 4 days and shows a new version/Pro once (opens the page, never downloads by
  itself, no personal data); must ship before the public release. Open: own domain or GitHub file, interval. Risk R27. No code.
- 2026-12-13: Owner: the T1.22 file goes on the owner's own domain arsolution.com (free Netlify hosting), no new domain or
  hosting; proposed `https://arsolution.com/baklipi/update.json`. Owner asked how to open a Microsoft Store account: individual
  account free since 2025-09 (ID + selfie, no card; company $99 once); package as MSIX (Store signs it free; EXE/MSI needs a paid
  certificate). Notes in PLAN.md 🔔 T1.22 and phase 4. Open: interval, About link. No code.
- 2026-12-13: Owner: free + Donate for the next 3–4 months, no Microsoft translation API until Pro (agreed; ADR-008 unchanged;
  keep translation labelled experimental, ship T1.22 first). Updates: the Store updates its copies itself; the website shows the
  Store link plus a direct download from GitHub Releases (not Netlify, bandwidth); direct copies learn of updates via T1.22. No code.
- 2026-12-13: Owner corrected the domain: the website is `https://arsolutionbd.com` (bought, free hosting), not arsolution.com.
  It is the About link for the next version (ADR-015) and holds `update.json` (T1.22). Docs updated. No code.
- 2026-12-13: Owner asked what Donate shows and whether a bKash QR can go under the number. T1.23 (plan only): show a
  screenshot of the owner's own QR from the bKash app (bKash's Scan QR does Send Money; never generate our own QR), hidden
  without the image. Waits for the number and the image. No code.
- 2026-12-13: Owner: Donate text "ডোনেট না করলেও অ্যাপের সব কিছু আগের মতোই চলবে।" (was "দান…"), update check every 7 days
  ("এত তাড়াহুড়া নাই"). Owner will clear the chat, so the full next-version list (T1.20–T1.23) is now at the top of
  PLAN.md (📋) and pointed to from "Start here". All saved; no code.
- 2026-12-13: Owner (next version): new users must learn at once that Ctrl + Alt starts listening, and Settings must show
  "Ctrl + Alt" bold and in colour at the very top. T1.24 (plan only, PLAN.md ⌨️): a first-launch welcome window with big
  orange [Ctrl] + [Alt] keys instead of the easy-to-miss tray notification (Ctrl + Alt while it is open closes it first,
  risk R28), and a "শর্টকাট: Ctrl + Alt" box at the top of Settings in the mic's orange. Two questions open. No code.
- 2026-12-13: Owner accepted both T1.24 suggestions (ADR-016): the welcome window only on the first launch, the keys in the
  mic's orange `#CA5010`. Plan complete; code with the next version on "বানাও".
- 2026-12-14: Owner: speaking right after Ctrl + Alt sometimes loses the first word; show "শুনছি" only once listening
  really starts. Cause from the code: "বলুন…" appears before the microphone is open, and each session runs `PyAudio()` and
  opens the mic in another thread (~0.1–0.5 s, 1–3 s on Bluetooth). T1.25 (plan only, PLAN.md 🎙️): grey "একটু দাঁড়ান…"
  until the first audio, then orange "শুনছি…"; keep one `PyAudio()` from start-up (mic still closed when idle, re-create
  on failure, risk R29); log "mic open in N ms". Three questions open. No code.
- 2026-12-14: Owner answered T1.25 (ADR-017): 1.3.1 on the laptop, its built-in mic, and the waiting word "চালু হচ্ছে…"
  (grey mic until the first audio, then orange "শুনছি…"). Plan complete; code with the next version on "বানাও".
- 2026-12-14: Owner: "github লিমিট মনে হয় শেষ… বিকাশ নাম্বার ছাড়া… নতুন ভার্সন এখন তৈরি করা যায়… তাহলে তৈরি করো". Checked: the
  repo is public, so Actions is free, and the weekly run of 2026-12-14 was green. Built 1.4.0 (ADR-018): T1.20 tagline +
  website, T1.21 rounded বাং ⇄ EN (Pillow pill), ✕ 3 px from the edge and at the row's top-right while open, bold company +
  link, T1.22 `updates.py` (every 7 days, allowed https hosts, once per version, Settings link and toggle; file for the
  owner in `docs/website/baklipi/update.json`), T1.23 text only (Donate hidden until the number), T1.24 welcome window +
  shortcut at the top of Settings, T1.25 grey "চালু হচ্ছে…" until the first audio, one PyAudio (`engine._AUDIO`, warmed
  1.5 s after start, re-created once on failure, R29). 214 unit tests, mutation 47/47, smoke test extended; TEST-PLAN
  A57–A71.
- 2026-12-15: CI green for 1.4.0 (`ebb5461`, run 49485248722) on the first try: 213 unit + 1 skip, mutation 47/47, every smoke
  check (welcome window closed by Ctrl + Alt, "চালু হচ্ছে…", Settings starts with the shortcut, website next to the company,
  ✕ 3 px from the edge and at the top-right while open, pill corner = panel colour and middle orange, update news once),
  Google on source and exe, "I eat rice.", cold start 1.83 s, 61.4 MB (+3 MB for the kept PyAudio), exe 22.1 MB.
- 2026-12-15: Owner (plan only, next version, "এখন কোড লেখ না… প্লানের ভিতর ঢুকিয়ে রাখো"): T1.26 in PLAN.md 🪟: only the ⚙ icon in
  the › row (the "সেটিংস" word goes); the whole panel glass-like and see-through for a modern look; "Developed by A&R Solution
  BD." at the very bottom of Settings with the website inside the link (no separate address). Tk cannot blur, so suggested
  ~92% opacity + a light gradient/bright edge (Windows 10 and 11), real acrylic only as a Windows 11 trial, solid when
  Windows' Transparency effects are off; the company name itself as the link. Risk R30, 3 questions. No code. Next ID T1.27.
- 2026-12-15: Owner asked for a picture of a modern look ("ছবি তৈরি করে আমাকে দেখাও… পছন্দ হলে দিলাম"). Sent a mockup (panel now vs
  light glass vs blurred glass vs dark; modern Settings window with cards, orange switches and a "Developed by" footer), saved
  in `docs/mockups/`. Owner decided (ADR-019): glass no. 2 (light see-through, both Windows), a "সেটিংস" tooltip on ⚙, the
  company name as the link, the Settings window exactly as mockup no. 5. Built in the next version after the bKash number
  ("এখন শুধু সেভ করে রাখো"). No code.
- 2026-12-16: Owner (next version): Settings window off-white instead of white, and a Donate section that catches the eye with a
  line on what donations pay for. Proposed (PLAN.md 🪟 T1.26 part 5, waiting for the owner's pick): warm off-white `#F5F2EC`
  window and `#FCFAF6` cards, an orange-tinted "❤ বাক্‌লিপির পাশে থাকুন" card just above "বন্ধ করুন" (bKash number, copy, QR), and
  honest wording without "server" (the app has none). No code.
- 2026-12-16: Owner accepted all three (off-white `#F5F2EC`/`#FCFAF6`, the Donate card above "বন্ধ করুন", text "ক": "বাক্‌লিপি সবার
  জন্য ফ্রি। আপনাদের ডোনেশনেই ওয়েবসাইট, ডোমেইন আর নতুন ফিচারের খরচ চলে।"). Saved in ADR-019, PLAN.md 🪟 part 5, STATUS. No code.
- 2026-12-22: Owner (analysis and plan only, "নতুন কোন কোড লিখবা না"): is everything right, what can improve, and a plan to understand
  speech in noise. T1.27 in PLAN.md 🔊. Found by feeding simulated audio to `segmenter.py`: in noise that starts mid-speech, a very loud
  room, or TV/people/typing nearby, the session never ends (noise is measured only while silent; since T1.19 long unclear phrases no longer
  raise the threshold), so the mic stays open (R31, red). Suggested: step 1 fix as 1.4.1 before the bKash number, then Silero VAD (MIT),
  a real-Google noise test, a mic picker; no noise removal before Google (Google's own advice). Three questions open; other findings were
  told in chat and go in the plan on the owner's word. No code. Next ID T1.28.
- 2026-12-22: Owner: "ঠিক আছে তোমার সবগুলো পরিকল্পনা গ্রহণ করলাম" (ADR-020, plan only): 1.4.1 first with T1.27 step 1, Silero VAD allowed
  (1.5.0), at most 5 minutes per session. The other corrections are now planned (PLAN.md 🧰): T1.28 retry once, T1.29 দাড়ি/কমা/কোলন as ordinary
  words (draft rule tried on 15 sentences: 8 → 12 right), T1.30 dictated text out of Win + V, T1.31 pinned versions, T1.32 `main` + first
  release; T1.26 gets a new picture first. Short list of 12 laptop tests in `docs/TEST-PLAN.md` §4. Stale Pro/v1.1.0 lines fixed. No code. Next ID T1.33.
- 2026-12-22: Owner: "বিকাশ নাম্বারটা ছাড়া বাদবাকি সব সংশোধন করে নতুন অ্যাপ রেডি করো কোড লেখো , স্পেশালি শব্দের মধ্যে যেন মানুষের গলা ভালোভাবে চিনতে পারে". Built
  1.5.0 (ADR-021): T1.27 (`voice_detect.py` with Silero VAD, session always ends, "শব্দ বেশি", microphone choice and test; fix log #10), T1.26 (glass panel
  on two canvases, ⚙ only with a tooltip, off-white Settings with cards in `ui_kit.py`/`look.py`, "Developed by" link; Donate card hidden), T1.28 (retry once), T1.29
  (fix log #11), T1.30 (private clipboard), T1.31 (exact versions, one-step settings save). Measured: ended by itself in noise 46 % → 89 %, speech kept
  100 %; Google's word errors unchanged (noise removal did not help, so it is not done). 314 unit tests, mutation 71/71. Next ID T1.33.
- 2026-12-22: Owner allowed one audit exception (ADR-022, R34): Pillow CVE-2026-137940 has no fix and the app never uses that part; a test guards it.
  CI green for 1.5.0 (`2ea4460`, run 51098653564): 314 unit + 1 skip, mutation 71/71, every smoke check, the speech model in source and exe, Google and
  "I eat rice.", cold start 2.29 s, 86.9 MB, exe 28.4 MB. The CI pictures could not be downloaded from the dev container (artifact host blocked).
- 2026-12-22: Owner (next version, note only): no dot after "BD" in the company name: "A&R Solution BD". T1.33 in PLAN.md ✏️ and ADR-023. No code. Next ID T1.34.
- 2026-12-23: Owner (next version, note only): the › arrow needs 1–3 clicks (T1.34; from the code: a click that moves ≥ 4 px counts as a drag and is
  lost, not confirmed on the laptop) and the "?" help should be modern and off-white instead of stark white (T1.35; it is `messagebox.showinfo`, so it
  needs its own window). ADR-024, PLAN.md. No code. Next ID T1.36.
- 2026-12-23: Owner asked for a sample picture of the help window with modern sections and much less text (T1.35). Sent `docs/mockups/T1.35-help.png`
  (1: three step cards + symbol chips; 2: big keys + one line; suggested 1). Waiting for the pick; no app code.
- 2026-12-23: Owner picked help window option 1 ("তোমার পরামর্শ গ্রহণ করলাম… এক নাম্বারটা") for the next version (T1.35). No code now.
- 2026-12-23: Owner: the laptop had two blue screens in one day; asked for a review of what the code puts on the laptop. Found: no driver, no admin
  rights, no leaks; five problems (silent microphone hangs a session, the library talks to sound drivers, Settings restarts the sound system,
  ~38 wake-ups a second while idle, Ctrl + Alt dead while "?" is open). Asked for the picture of Reliability history. No code.
- 2026-12-24: Owner: "help er জানালায় নতুন যে ছবি দিয়েছিল ওই ভার্সনটা… তৈরি করে না থাকলে এখন পোর্ট লেখ এবং তৈরি করো সব সমস্যার ঠিক করে". Built 1.6.0 (ADR-025):
  T1.33 (no dot), T1.34 (one click, fix log #13), T1.35 (`help_window.py`, option 1), T1.36 (fix log #12), T1.37 (`tools/build_pyaudio.py`, MME only;
  real-microphone workflow with a virtual sound device), T1.38 (`wake.py`; idle 1.2 % → 0.10 % of one core on Linux). 340 unit tests, mutation 85/85.
  Next ID T1.39.
- 2026-12-24: CI green for 1.6.0 (`2397757`, run 51541295965): 340 unit + 1 skip, mutation 85/85, every smoke check (one click, help window, Ctrl + Alt with
  the help open, app at rest), Google and "I eat rice.", exe without driver access, cold start 2.16 s, 85 MB, 28.4 MB. The first push (`306fd82`) was red: two
  tests about the missing changelog entry and website file. `mic-test.yml` on a virtual microphone (run 51541296031): speech to text, Enter, sound service
  stopped and started again. Not tried on a real laptop yet.
- 2026-12-24: Owner (next version, plan only): the bar smaller and thinner, sideways and upright ("আর একটু ছোট আর চিকন… ১ সেন্টিমিটার পর্যন্ত"). T1.39 in PLAN.md 📏 with a
  picture of two sizes (`docs/mockups/T1.39-smaller-panel.png`): 1 = 204 × 42 (suggested, the words keep their size), 2 = 180 × 36 (smaller words); now 240 × 56.
  Waiting for the pick. No code. Next ID T1.40.
- 2026-12-24: Owner picked size 1 for T1.39 (204 × 42, "৪.৬ সেন্টিমিটার চওড়া মাপটাই নিলাম, পরের ভার্সনে দিও"; ADR-026). Built with the next version on "বানাও". No code.
- 2026-12-25: Owner: "নতুন ভার্সন টা তৈরি করো", and first a question: can the app look at the website once a day and update itself, so the bKash number (Donate, not
  payment) reaches everyone later? Built 1.7.0 with T1.39 (204 × 42 panel; 341 unit tests, mutation 87/87). Answer: yes; plan T1.40 in PLAN.md 🔄 (exe only from our
  GitHub Releases, SHA-256, old exe kept, switch in Settings; the bKash number stays inside the exe, not in the website file). Code after the owner's yes. Next ID T1.41.
- 2026-12-25: Owner: "চেক করার অপশন এই ভার্সনে যোগ করে দাও এই ভার্সনই ওয়েবসাইটে তুলে দিব". Built T1.40 into 1.7.0 (ADR-027, `self_update.py`): once a day the app looks on
  the website, downloads the exe from our GitHub Releases, checks and tries it, installs it in a quiet moment, and goes back to the old one if the new one
  does not start; a switch and "এখনই দেখুন" in Settings. CI lets the shipped exe update itself. 400 unit tests, mutation 99/99. Still to do: laptop test, release.
- 2026-12-25: CI green for 1.7.0 (`207ed9f`, run 51739791234): 400 unit + 1 skip, mutation 99/99 (now its own job), every smoke check, the shipped exe updated itself
  and went back from two bad versions, Google speech, cold start 1.60 s, 85.8 MB, 28.4 MB. Translation was refused for GitHub's server in this run (HTTP 429, R22; only a warning). Not tried on a real laptop or from the real GitHub Releases yet.
- 2026-12-25: Owner: no "Google" in the app's words, "এনক্রিপ্টেড হয়ে সার্ভারে যায়" instead. Built T1.41 into 1.7.0 (ADR-028; Settings and the no-internet message; the README keeps the name).
  401 unit tests, mutation 100. Owner also asked what goes on the website now (nothing before the laptop test and the release, `docs/website/README.md`) and how to get
  into the Microsoft Store: plan T1.42 in PLAN.md 🏪 (MSIX, self-update off, consent in the app, privacy page, Donate rule). No Store code. Next ID T1.43.
  CI green (`6d8cb86`, run 51745400539): 401 unit + 1 skip, mutation 100/100, all smoke checks, the five self-update cases, Google speech and "I eat rice." (translation answered again), cold start 1.71 s, 86.8 MB, 28.4 MB.
- 2026-12-25: Owner: check the spelling everywhere and correct it before the website. T1.43 in 1.7.0: all 306 words of the app and 534 of README/INSTALL compared with two
  dictionaries and read; "কিভাবে" → "কীভাবে", "ফেরাও" → "ফেরান" (always "আপনি"), "বাক্‌লিপি এর" → "বাক্‌লিপির", "ইন্সটল" → "ইনস্টল", three outdated facts in INSTALL. 402 unit tests.
  Website: a download button with the `releases/latest/download/Baklipi.exe` link, not a zip or the exe itself; it works only after the first release. Next ID T1.44.
  CI green (`9de94f5`, run 51748963887): 402 unit + 1 skip, mutation 100/100, all smoke checks, the five self-update cases, Google speech and "I eat rice.", 85.7 MB, 28.4 MB, cold start 2.95 s (1.71 s the run before with the same code except words, so probably the CI machine; watch, A18).
- 2026-12-25: Owner (with a screenshot): the last sign of "সার্ভারে" stood apart in Settings; fix only that, then make the link for the website; later: "English is also
  working properly". T1.44 in 1.7.0: the spelling was right, Tk on Windows cuts a line after 200 bytes; long texts are now broken between words (fix log #14). CI green
  (`ba5d433`, run 51755108226): 448 unit + 1 skip, mutation 101/101, the drawn word equals the word alone on real Windows, 1.96 s, 85.9 MB, 28.4 MB. Release OK'd (ADR-029,
  `docs/RELEASE-AUDIT-v1.7.0.md`); a cloud session cannot push tags, so the owner presses "Publish release". Text for the website's AI: `docs/website/WEBSITE-AI.md`. Next ID T1.45.
- 2026-12-25: **1.7.0 released** (T1.32): the owner pressed "Publish release"; tag `v1.7.0` = `b4e00ba`, run 51758441913 green (448 unit + 1 skip, all smoke checks, five
  self-update cases, 1.71 s, 85.8 MB, 28.4 MB). Checked: the public link gives the exe without a login and its SHA-256 fits the release's `update.json`.
  Next: the website (page + `baklipi/update.json`, by the owner's website AI).
- 2026-12-25: The website is up (T1.32, by the owner's website AI). Checked from outside: `https://arsolutionbd.com/baklipi/` opens and is linked from the home page; its button
  (`/api/download/baklipi`) leads to our `releases/latest` exe with the right SHA-256; `baklipi/update.json` equals the release's file and the app's own `updates.fetch`/`parse` read it.
  Missing on the page: the "বিস্তারিত প্রাইভেসি" link to the README. The owner switched on GitHub two-step login (2FA, R39). No code. Nothing about the
  owner's own accounts goes into this public repo. Next ID T1.45.
- 2026-12-27: Owner (next version, note only): users must not be able to switch the self-update off, and Settings should not describe it ("দিনে একবার…", "GitHub থেকে নামিয়ে…");
  if needed, only in the privacy policy. T1.45 in PLAN.md 🔒 and ADR-030: the switch row and the last sentence of the privacy text go, "এখনই দেখুন" stays, the README's privacy part
  keeps the description. No code. Next ID T1.46.
- 2026-12-27: Owner (next version, note only): a user who doesn't want the panel on screen all the time can switch that in Settings: it hides by itself when speaking ends and comes back with
  Ctrl + Alt. T1.46 in PLAN.md 🙈, ADR-031, R41: switch "কথা শেষে প্যানেল লুকাবে", off by default (today's behaviour, T1.14). No code. Next ID T1.47.
- 2026-12-29: Owner: why does Windows warn when the app is downloaded, what does the Microsoft Store need ("আগামী কালকে বা তার পরের দিন করব"), and make the sound work better. Found (search summaries of Microsoft's pages;
  `learn.microsoft.com` is closed to this session): the exe has no signature and is new, reputation starts at zero with every unsigned version, a bought certificate does not remove the warning at once, Smart App Control blocks
  it without "Run anyway"; only the Store solves it for free. T1.42 rewritten (company account suggested because of the business name, policy 10.14; consent that can be taken back; no Donate, no self-update). T1.47 noted. No code. Next ID T1.48.
- 2026-12-29: Owner repeated T1.46: switch in Settings, the panel hides after 3–4 s without speech and comes back with Ctrl + Alt; default stays on screen. Plan adjusted: it hides at the 4 s end, no extra second. They will
  first check tomorrow whether the download warning is Baklipi's or another app's. No code. Next ID T1.48.
- 2026-12-30: Owner: "বানাও পরের ভার্সন , আর কোড যদি সংশোধন করা লাগে কোথাও বা ডিজাইন যদি সংশোধন করা লাগে কোথাও সংশোধন করো". Built 1.8.0: T1.45 (ADR-030), T1.46 (ADR-031, `HideWhenDone`), T1.48 (whole code read
  again, windows drawn light and dark: fix log #15 and #16, orange icon, our icon in the title bars, welcome window in the look of Settings, ADR-032). 458 unit tests, mutation 109/109. CI green (`03d2460`, run 52667145332): 457 unit + 1 skip, every smoke check, the five self-update
  cases, Google speech and "I eat rice.", cold start 2.26 s, 86.4 MB, 28.4 MB. Two red runs before found that Tk's icon "for all windows" can go to the wrong window class; each window now gets it by itself. Not released; next: laptop
  test A105–A111, "Publish release", then the website. Next ID T1.49.
- 2026-12-30: Owner: searching "Baklipi" on Google shows our page, "Bengali voice typing in Windows" does not; how to do SEO. Read the live page: the words "Bengali", "উইন্ডোজ", "কম্পিউটার", "ল্যাপটপ" are not on it and the main heading
  does not say "voice typing". T1.49: `docs/website/SEO.md` (text for the website's AI: new title, heading, first lines, an English page `/en/baklipi/`; the owner's steps: Search Console, GitHub About, a short video), one English line in the README. Google's suggestions show that people in Bangladesh type "for pc" and "কম্পিউটারে", so those lead the titles. No app code. Next ID T1.50.
- 2026-12-30: Owner: the app works well on the laptop, put it on the website; is a note needed or will Claude do it? Release of 1.8.0 allowed (ADR-033, audit signed); no release text needed, the workflow writes it. The website's repo was attached to this session and its two pages (Bangla `/baklipi/`,
  English `/en/baklipi/`, T1.49) are ready on a branch there, not live. Waiting for "Publish release"; then `update.json` + 1.8.0 on both pages, one deploy.
- 2026-12-30: **1.8.0 released**: the owner pressed "Publish release"; tag `v1.8.0` = `0b7f8f4`, run 52710505956 and the real-microphone run green, public exe 29,765,851 bytes, SHA-256 `9c911306…` = the release's `update.json`. Put on the website by Claude (owner: "ওয়েবসাইটে তুলে দাও"; merge `ca150d7`
  in the website's repo): both pages, then checked live in a browser. The code of 1.7.0, run here against the live website, wants 1.8.0 and downloads it with the right fingerprint. Not seen yet: a real laptop updating itself (A104). The website's icon is still green; asked the owner. Next ID T1.50.
