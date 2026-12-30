# Decision records (ADR)

Owner decisions and the reasoning behind them. Changing one needs the owner's OK and a new ADR here.

## ADR-001 — Engine: Google's free web speech API
- **Date:** 2026-11-27 · **Decided by:** owner
- **Context:** Gboard's engine cannot run on Windows (no public API). The same Google backend is available
  free and unofficially (Chrome's endpoint), or officially and paid (Cloud Speech-to-Text).
- **Decision:** free endpoint, always over HTTPS (risk R14). The engine stays behind `engine.py`.
- **Consequences:** no cost or account needed. Google may limit or stop it (risk R2), which a weekly CI run
  watches for. Plan B is Cloud Speech-to-Text or offline Whisper.

## ADR-002 — Hotkey: Ctrl + Alt (hold or tap)
- **Date:** 2026-11-27 · **Decided by:** owner (Claude proposed)
- **Decision:** start/stop on Ctrl+Alt, held 0.25 s or tapped. Never fires when another key joins in.
- **Rejected:** Ctrl+Shift and Alt+Shift switch keyboard layouts (Avro/Bijoy users). A Win-key combo opens Start.

## ADR-003 — Gboard-style session and timings
- **Date:** 2026-11-27 · **Decided by:** owner (behaviour), Claude (exact numbers, owner to confirm after testing)
- **Decision:** no live text. Each phrase is typed after a **1.0 s** pause. The session ends after **5 s**
  of silence, or on Enter. It waits **8 s** for the first word. Maximum phrase 20 s. All values except the
  maximum phrase are adjustable in `settings.json`.
- **Why:** 0.8 s splits Bangla sentences too often (less context means worse recognition). More than 1.5 s feels
  slow. 5 s matches the owner's "4–5 s". 8 s covers "start 2–3 s later". Details: PLAN.md §4.6.

## ADR-004 — Language: Bangla by default, English optional
- **Date:** 2026-11-27 · **Decided by:** owner ("only Bangla if both is a hassle")
- **Decision:** keep both, because English costs nothing extra (a tray-menu option). Bangla (Bangladesh) is the default.

## ADR-005 — Technology: Python + Tkinter + PyInstaller one-file exe
- **Date:** 2026-11-27 · **Decided by:** owner (Claude proposed)
- **Decision:** Python 3.12, own ctypes Win32 code for the hook and SendInput, pystray tray, single 20 MB exe
  built only in GitHub Actions.
- **Rejected for now:** C#/.NET rewrite (smaller exe, but slower to build features). Revisit if size or start-up
  becomes a problem.

## ADR-006 — Enter and Esc are swallowed during a session
- **Date:** 2026-11-27 · **Decided by:** Claude, owner to confirm in acceptance test A7
- **Decision:** while the panel is open, Enter finishes dictation and Esc cancels. Neither key reaches the app.
- **Why:** in WhatsApp or Messenger, Enter would otherwise send a half-typed message before the last phrase arrives.

## ADR-007 — Free now, Microsoft Store, Pro later (no Pro on the free Google key)
- **Date:** 2026-11-27 · **Decided by:** owner (accepted Claude's market analysis, `docs/MARKET-ANALYSIS.md`)
- **Context:** competitors exist (Azadi 24 offers free unlimited typing and Pro at ৳290/month). Desktop ads are not
  viable. The free Google key is for "personal or testing purposes only" and may be revoked.
- **Decision:** keep the app free. Publish it on the Microsoft Store (free individual account, no SmartScreen
  warning), the website and YouTube. Plan a Pro tier once there are about 1,000 regular users. Pro will offer
  Bijoy/SutonnyMJ output, an offline engine (licence must allow commercial use and must not be GPL), file
  transcription and office licences. Payments: bKash by hand at first, then an aggregator (needs a trade licence).
- **Rejected:** ads inside the app; charging for Pro while it runs on the free Google key; Meta MMS (non-commercial
  licence).

## ADR-008 — Fully free, no Pro; donations by bKash (replaces the Pro part of ADR-007)
- **Date:** 2026-12-09 · **Decided by:** owner ("ডোনেট অপশন রাখবো এবং পুরা ফ্রি করে দিব, প্রো রাখবো না")
- **Decision:** the app stays fully free; there will be no Pro tier. A "সাপোর্ট করুন (Donate)" option shows the owner's
  bKash number (Send Money) with a copy button. Donations are always optional and never unlock anything.
- **Kept from ADR-007:** free release on the Microsoft Store and the website, and promotion. The offline engine is now only
  plan B in case Google's free engine stops (not a paid feature).
- **Open:** the owner will send the bKash number. Before publishing on the Microsoft Store, check its policy on
  donation links.
- **Update 2026-12-09 (owner):** "অফলাইন ইঞ্জিনের দরকার নাই": no offline engine, not even as plan B. If Google's free engine
  stops (risk R2), the owner decides then. The owner will open a new bKash account for donations and send the number.
- **Update 2026-12-11 (owner, reconfirmed):** asked about a ৳100 lifetime Pro with translation as the paid feature (refund
  on claim if Google stops). Advised against: selling access to Google's unofficial free endpoints breaks their terms (a
  refund does not fix that), a public repo makes a Pro lock easy to remove, and the official paid API costs per use so
  "lifetime" loses money. A later Pro would need the official API behind the owner's own server and a yearly price, or
  Pro features that do not depend on Google. Owner: "আচ্ছা তাহলে এখন ফ্রি রাখি": stays fully free for now.

## ADR-009 — Make this repository public (CI storage)
- **Date:** 2026-12-10 · **Decided by:** owner ("শুধুমাত্র বাংলা ভয়েস টাইপিং টা পাবলিক করবা")
- **Context:** GitHub emailed that the account used 100% of its free Actions storage (500 MB, shared by all the owner's
  private repos). Measured: this repo ~231 MB, Rizo Reader ~246 MB, RxHisab ~194 MB. A second free account was rejected:
  GitHub's terms allow one free account per person.
- **Decision:** this repository only is public; Rizo Reader and RxHisab stay private. Public repos have free Actions
  minutes and storage. Six old artifacts (165 MB, 90-day retention from before T1.08) were deleted with the owner's OK.
  The owner changed the visibility in GitHub Settings (the session cannot change repo settings); verified public.
- **Checked before:** no secrets, emails or phone numbers in any commit. Public now: `docs/owner/ABOUT-ME.md`,
  `docs/MARKET-ANALYSIS.md`, `ENGINEERING_PROTOCOL.md` (owner was told and agreed).
- **Consequences:** no licence file, so others may read but not reuse the code. New risk R17. Never commit keys.

## ADR-010 — Name: বাক্‌লিপি (Baklipi); version 1.2.0 scope
- **Date:** 2026-12-10 · **Decided by:** owner ("বিকাশ অপশনটা… এখনই বানিয়ে রাখ… নাম পরিবর্তন করে এটা দাও Baklipi আর
  তোমার সব পরামর্শ মেনে নিলাম কোড লেখা শুরু করো")
- **Name:** users see বাক্‌লিপি (Baklipi); the exe is `Baklipi.exe`. Internal ids (`%APPDATA%\BanglaVoiceTyping`,
  mutex, auto-start value, package `bangla_voice`, repo name) stay, so settings and auto-start carry over (T1.12).
- **1.2.0 contains:** small Win+H-style draggable panel, no text in the panel, short errors + notification,
  4 s silence, hidden-until-number bKash Donate (T1.09); GPL FLAC removed (T1.10); formatted clipboard kept by
  typing (T1.13, review ক-২ accepted).
- **Later, by the owner's acceptance of the suggestions:** Bangla → English translation in its own version 1.3.0
  (T1.11, Google's free translate endpoint, experimental, Bangla kept if translation fails); hold time 0.4 s for
  Bijoy users only if the laptop test shows a flash (খ-৪).
- **Open:** the bKash number (one line in `bangla_voice/support.py`).

## ADR-012 — Version 1.3.0: the › row (বাং/EN, settings) and About (T1.15/T1.16)
- **Date:** 2026-12-11 · **Decided by:** owner ("তুমি ভুল বুঝেছো… মেনুটা এতটুকুই থাকবে যতটুকু আছে… ডানপাশে একটা তীর
  চিহ্ন…", then "নতুন ভার্সনের জন্য তুমি কোড লেখা শুরু করো কোড লিখে টোটালটা কমপ্লিট কর")
- **Decision:** the panel keeps its size; a › arrow (under ✕) opens one row with the বাং/EN translation switch, ⚙ Settings
  and ? Help. Settings = the tray options + About ("A&R Solution BD.", version, website link, privacy, help, Donate).
  The owner did not answer the three open questions before "start"; the plan's suggestions are the defaults: the row
  opens above the panel (below near the top of the screen), the settings list as proposed, the website link hidden
  until the owner sends the address. T1.15's wider panel with ⚙ next to ✕ is dropped.
- **Still free:** no Pro (ADR-008, reconfirmed 2026-12-11).

## ADR-011 — Panel stays on screen until ✕ (T1.14); translation proposed for 1.2.0
- **Date:** 2026-12-10 · **Decided by:** owner ("মতামত গ্রহণ করলাম", after "পারফেক্ট হয়েছে" on 1.2.0)
- **T1.14:** after a session the panel stays (idle: grey mic, "ক্লিক করে বলুন") and goes only on ✕. Both Ctrl+Alt and
  a click on the mic start speaking ("দুইটা অপশনই রাখতে হবে"). Esc cancels the current speech but keeps the panel.
  When the app starts (Windows start-up) the panel stays hidden until the first Ctrl+Alt. Ships with 1.2.0.
- **Idle rules (owner's priorities 2 and 3):** microphone closed, Enter/Esc not swallowed, no animation.
- **Translation (T1.11):** the owner asked whether it can go into this version. It can; proposed for 1.2.0 instead of
  1.3.0 (changes ADR-010), off by default and experimental. Waits for the owner's "বানাও".
- **Built:** owner said "বানাও" on 2026-12-10; T1.14 and T1.11 are in 1.2.0 (translation no longer waits for 1.3.0).

## ADR-013 — Version 1.3.1: one-line bar and an orange mic (T1.17)
- **Date:** 2026-12-11 · **Decided by:** owner (sent from another chat: "Yes: widen the bar from 216 to 240 px. Yes: when
  the row is open, the arrow shows <. New: the mic icon is blue now; make it orange." and "Don't build now")
- **Decision:** the small bar becomes one line: mic · word · (EN) · › · ✕ (✕ at the far right). The bar grows from
  216 to 240 px so every word still fits next to two side-by-side buttons (height stays 56). The arrow points sideways:
  › when the row is closed, ‹ when it is open; the row still opens above the bar (below near the top of the screen).
  The mic is a fixed orange instead of the Windows accent colour.
- **Open:** which orange. Suggested `#CA5010` (Windows' own orange; the white mic keeps 4.5:1 contrast), also for the
  chosen side of the বাং/EN switch. Code only on the owner's word.

## ADR-014 — Build 1.3.1: T1.17 + T1.18 + mic tuning (T1.19)
- **Date:** 2026-12-13 · **Decided by:** owner ("আমার জন্য কোড লেখা শুরু করো এবং কমপ্লিট করে আমাকে একটা ডাউনলোড লিংক দাও…
  মাইকে আরো টিউনিং করো… সিঙ্গেল শব্দ… আসতে চায় না, এগুলো ঠিক করা যায় কিনা দেখো")
- **Defaults used (open questions not answered):** orange `#CA5010` (white mic, 4.5:1); the whole "বাং ⇄ EN" pill turns orange when
  translation is on. Because the mic is now orange, the "লিখছি…" (typing) colour changes from amber to the former blue
  `#0067c0`, so the two states stay distinguishable.
- **T1.19 scope:** speech in the first 0.2 s is no longer lost (bug, fix log #9); more audio kept around each phrase (0.5 s
  before, 0.4 s after); quiet phrases boosted (≤ 4×, never clipped) and short ones padded to 1.2 s before they go to Google;
  a 2 s "আবার বলুন" on the panel when Google understood nothing in at least 0.3 s of speech; a 100 Hz high-pass filter on
  the microphone audio (owner: "ব্যবহারকারীর কথার দিকে যেন ফোকাস করে মাইক্রোফোন") so fan/AC hum, knocks and DC offset
  neither trigger nor hide speech and do not reach Google. The owner's timings (1 s, 4 s,
  8 s) stay. No new package. Google's own Bangla mistakes are outside the app's control.

## ADR-015 — Next version: tagline, website link and bKash number together (T1.20)
- **Date:** 2026-12-13 · **Decided by:** owner ("তাহলে পরের ভার্সনে পরিচয়ের লাইন, ওয়েবসাইট এবং বিকাশ নাম্বার এগুলা যোগ করা যাবে, এইবার থাক")
- **Decision:** keep the name বাক্‌লিপি and add the tagline "বাক্‌লিপি — বাংলা ভয়েস টাইপিং" (Baklipi – Bangla Voice
  Typing for Windows) where people see or search the app; in the same version, fill in the website address (About) and
  the bKash number (Donate). Not in 1.3.1. Exe name and internal ids unchanged.
- **Needs from the owner:** ~~the website address (https)~~ `https://arsolutionbd.com` (owner, 2026-12-13) and the new bKash number.
- **Why:** search finds the words in titles and descriptions too; a generic name alone is hard to remember or protect.

## ADR-016 — Next version: teach Ctrl + Alt on the first launch and at the top of Settings (T1.24)
- **Date:** 2026-12-13 · **Decided by:** owner ("তোমার এক নাম্বারে দুই নাম্বার দুইটা পরামর্শই গ্রহণ করলাম")
- **Decision:** on a new user's first launch, a small welcome window with big orange [Ctrl] + [Alt] keys replaces the tray
  notification, shown **only once** (`first_run_done`; users updating from 1.3.1 don't see it). Ctrl + Alt while it is open
  closes it first, then listening starts. Settings gets a "শর্টকাট: Ctrl + Alt" box at the very top, bold, in the mic's
  orange `#CA5010` (white bold text, 4.5:1). Ships with T1.20–T1.23.
- **Why:** the notification is easy to miss (Do not disturb, gone in seconds) and the panel is hidden at start-up (ADR-011),
  so new users did not learn the shortcut. Once only, because a repeated window annoys and the shortcut stays in Settings
  and the tray menu. Orange because it is the app's own colour (mic, বাং ⇄ EN).

## ADR-017 — Next version: "শুনছি…" only once the microphone is really open (T1.25)
- **Date:** 2026-12-14 · **Decided by:** owner ("১.৩.১ চলছে ল্যাপটপের নিজের মাইক চালু হচ্ছে")
- **Facts from the owner:** the laptop runs 1.3.1 (so the calibration loss, fix log #9, is already fixed) with the built-in
  microphone (not Bluetooth), so the lost first word comes from the time `PyAudio()` and the mic need to open each session.
- **Decision:** after Ctrl + Alt the panel shows a grey mic and **"চালু হচ্ছে…"** until the first audio arrives, then the
  orange mic and "শুনছি…" (the word "বলুন…" goes). One `PyAudio()` is kept from start-up and re-created on failure; the
  microphone itself stays closed while idle. Each session logs "mic open in N ms". Ships with T1.20–T1.24.
- **Why:** the panel must never invite speech before the app can hear it; keeping the mic always open was rejected
  (privacy light always on, battery).

## ADR-018 — Build 1.4.0 now, without the bKash number (T1.20–T1.25)
- **Date:** 2026-12-14 · **Decided by:** owner ("বিকাশ নাম্বারটা আমি ট্রেড লাইসেন্স করে নিই তারপরে দিব… যদি নতুন ভার্সন এখন
  তৈরি করা যায় বিকাশ নাম্বার ছাড়া তাহলে তৈরি করো")
- **Decision:** version 1.4.0 carries T1.20 (tagline, website), T1.21 (rounded বাং ⇄ EN, ✕ place, bold company), T1.22
  (update news every 7 days), T1.23 (only the Donate text), T1.24 (welcome window, shortcut in Settings) and T1.25
  ("চালু হচ্ছে…" → "শুনছি…", one PyAudio). Donate stays hidden; the bKash number and its QR come in a later version
  after the owner's trade licence. The owner uploads `docs/website/baklipi/update.json` to
  `https://arsolutionbd.com/baklipi/update.json`; until then the app's check fails silently.
- **Why:** nothing in 1.4.0 depends on the number, and T1.22 must reach users before the public release (only versions
  with the check can hear about later ones). The repo is public (ADR-009), so the CI build costs no Actions minutes.

## ADR-019 — Next version look: light glass panel, gear-only, modern Settings, "Developed by" link (T1.26)
- **Date:** 2026-12-15 · **Decided by:** owner ("কাঁচ কোনটা: ২ নম্বর… ⚙ এর উপর মাউস রাখলে ছোট করে "সেটিংস" লেখা দেখাবে… নামটাই
  লিংক… ৫ নম্বর… সবগুলো রাখবে… বিকাশ নাম্বারটা পেলে পরের ভার্সন তারপরে তৈরি করব… এখন শুধু সেভ করে রাখো")
- **Decision:** the panel becomes lightly see-through (~92% opacity) with a glass-like gradient and bright edge, the same
  on Windows 10 and 11 (no real blur); solid when Windows' Transparency effects are off. The › row shows only ⚙, with a
  small "সেটিংস" tooltip on hover. The Settings window follows mockup no. 5 (`docs/mockups/T1.26-modern-look.png`):
  orange Ctrl + Alt card, white rounded cards ("ভাষা ও লেখা", "অ্যাপ", "সম্পর্কে"), orange toggle switches, side-by-side
  choice buttons, orange "বন্ধ করুন", and "Developed by A&R Solution BD." at the very bottom where the name itself links
  to `https://arsolutionbd.com` (no separate address). Built in the next version (1.5.0) after the bKash number arrives,
  together with T1.23.
- **Addition (2026-12-16, owner: "ক 3, 1 এবং দুই নাম্বার তোমার পরামর্শ গ্রহণ করলাম"):** the Settings window is warm off-white
  `#F5F2EC` with `#FCFAF6` cards (no pure white; Dark mode stays dark). Donate gets its own orange-tinted card "❤ বাক্‌লিপির
  পাশে থাকুন" after "সম্পর্কে" and just above "বন্ধ করুন" (bKash number, copy button, QR from T1.23), plus the tray item; not in the
  › row (no room). Its text: "বাক্‌লিপি সবার জন্য ফ্রি। আপনাদের ডোনেশনেই ওয়েবসাইট, ডোমেইন আর নতুন ফিচারের খরচ চলে।" followed by
  "ডোনেট না করলেও অ্যাপের সব কিছু আগের মতোই চলবে।" No "server" wording while the app has no server of its own.
- **Why:** a modern look the owner chose from the mockup; option 2 works on both Windows versions with almost no CPU,
  and keeps clicks on the panel (no colour-key transparency).

## ADR-020 — Noise fix first as 1.4.1, Silero VAD, 5-minute limit, and the small corrections (T1.27–T1.32)
- **Date:** 2026-12-22 · **Status:** accepted (owner: "ঠিক আছে তোমার সবগুলো পরিকল্পনা গ্রহণ করলাম"); plan only, code waits for "বানাও".
- **Decision:**
  1. T1.27 step 1 (the session must end by itself in noise, R31) ships as **1.4.1**, without waiting for the bKash number.
  2. The `silero-vad-lite` package (MIT, exe ~22 → ~29 MB, ~+44 MB memory) may be used, in 1.5.0 (T1.27 step 2).
  3. One session listens for at most **5 minutes**, then ends at the next pause with everything typed; Ctrl + Alt or the mic starts again.
  4. All seven other corrections go into the plan: retry once on a network failure (T1.28), "দাড়ি/কমা/কোলন" as ordinary words (T1.29),
     dictated text kept out of Win + V history (T1.30), pinned library versions (T1.31), a `main` branch and the first release (T1.32), a new
     picture with the real glass transparency before T1.26 is built, and a 12-item short laptop test list (`docs/TEST-PLAN.md` §4).
- **Why:** an open microphone in a noisy room is a privacy problem and blocks a public release; the fix is small and needs no package.
- **Proposed, to confirm with "বানাও":** T1.28–T1.31 also in 1.4.1 (small, nothing visible changes).

## ADR-021 — Build everything except the bKash number now, as 1.5.0 (T1.26–T1.31)
- **Date:** 2026-12-22 · **Decided by:** owner ("বিকাশ নাম্বারটা ছাড়া বাদবাকি সব সংশোধন করে নতুন অ্যাপ রেডি করো কোড লেখো , স্পেশালি শব্দের মধ্যে যেন
  মানুষের গলা ভালোভাবে চিনতে পারে আর আমি তো স্পেশাল বেশিরভাগ বাংলা ভাষায় কথা বলি")
- **Decision:** there is no 1.4.1; one version **1.5.0** carries T1.26 (glass, modern Settings), all four steps of T1.27 (noise), T1.28–T1.31 and the
  one-step settings save. The Donate card is built but hidden until the bKash number is set (T1.23). T1.32 (`main`, first release) still needs the owner's OK.
- **Chosen while building, from measurements on real Bangla speech (`docs/features/T1.27.md`):**
  - No noise removal before Google: it did not lower the word errors reliably (360 real requests).
  - The "no pause for a minute" guard asks for a 0.4 s breath, not a 1 s pause.
  - The panel is 86 % solid instead of ~92 %: that is where the glass shows and every word still has 4.5:1 contrast.
- **Consequence:** the exe grows by about 7 MB and the app by about 45 MB of memory (Silero VAD).

## ADR-022 — One exception in the security audit: CVE-2026-137940 in Pillow
- **Date:** 2026-12-22 · **Decided by:** owner (asked before the build; answer: "হ্যাঁ, শুধু এটাকে ছাড় দাও")
- **Decision:** `pip-audit` in CI ignores this one entry; everything else still stops the build.
- **Why:** dividing by -1 in Pillow's `ImageMath` on a crafted picture crashes the program. No fixed Pillow exists (13.0.0 is the newest; older
  ones have it too). The app draws its own pictures only: it never uses `ImageMath` and never opens a picture file. `tests/test_security.py` keeps it so.
- **Ends:** when a fixed Pillow is out: upgrade, remove `--ignore-vuln` and close R34. Look at it before every release.

## ADR-023 — Company name without the final dot
- **Date:** 2026-12-22 · **Decided by:** owner ("পরবর্তী সংস্করণে বিডির লাস্টে ডট বাদ দিবা")
- **Decision:** from the next version the app writes **"A&R Solution BD"**, not "A&R Solution BD." (T1.33). Older changelog entries keep the old spelling.

## ADR-024 — One click opens the row; the help gets its own off-white window (next version)
- **Date:** 2026-12-23 · **Decided by:** owner ("এক ক্লিকেই… ওপেন হবে", "সাদা চোখে অনেক লাগে… অফ হোয়াইট")
- **Decision:** (1) a single click on › always opens or closes the row (T1.34). (2) The "?" help leaves the Windows message box for a window of
  ours in the Settings style, off-white (T1.35). Both wait for the owner's word to build.
- **Added the same day:** the help must be modern, in sections, with very little text; a sample picture comes before the code.
- **Picked the same day:** option 1 of `docs/mockups/T1.35-help.png` (three step cards, symbol chips, how to end, one noise tip).

## ADR-025 — 1.6.0: the new help and the five findings, with our own build of the microphone library (T1.33–T1.38)
- **Date:** 2026-12-24 · **Decided by:** owner ("help er জানালায় নতুন যে ছবি দিয়েছিল ওই ভার্সনটা… তৈরি করে না থাকলে এখন পোর্ট লেখ এবং তৈরি করো সব সমস্যার ঠিক করে"),
  after the review of 2026-12-23 listed five problems and named the change of the microphone library.
- **Decision:** one version **1.6.0** with T1.33–T1.35 and the five fixes (T1.36–T1.38). PyAudio 0.2.14 and PortAudio v19.7.0 stay, but CI builds
  them from source with only Windows' ordinary sound system (MME) instead of taking the ready-made package, which can also reach the drivers (WDM-KS).
- **Why not another library:** the same version and the same way of recording that already works on the owner's laptop is the smallest change.
- **Test only:** `mic-test.yml` installs a virtual sound device (VB-CABLE, through LABSN/sound-ci-helpers at a fixed commit) on GitHub's throw-away
  machine. It is never part of the app.
- **Consequence:** the build takes a little longer. When PyAudio or PortAudio is upgraded, `tools/build_pyaudio.py` changes with `requirements.txt`
  (a test checks it).

## ADR-026 — A smaller, thinner panel (T1.39, next version)
- **Date:** 2026-12-24 · **Decided by:** owner ("৪.৬ সেন্টিমিটার চওড়া মাপটাই নিলাম, পরের ভার্সনে দিও")
- **Decision:** option 1 of `docs/mockups/T1.39-smaller-panel.png`: the bar becomes 204 × 42 (was 240 × 56, ADR-013), the › row 34 high. Code waits for "বানাও".

## ADR-027 — The app updates itself, from the first public version on (T1.40, 1.7.0)
- **Date:** 2026-12-25 · **Decided by:** owner ("প্রতিদিন একবার করে… আপডেট আসলে অটোমেটিকলি আপডেট টা নামিয়ে ইন্সটল করে নিবেন", then "চেক করার অপশন এই ভার্সনে
  যোগ করে দাও এই ভার্সনই ওয়েবসাইটে তুলে দিব")
- **Decision:** once a day (was 7 days, ADR-018) the app reads `update.json` on arsolutionbd.com and installs a newer version. This replaces the rule
  "the app never downloads or runs anything by itself" (T1.22).
- **Safety:** the exe comes only from this repository's GitHub Releases and must have the SHA-256 that the website names, so a stranger needs both
  places. The new version is tried first, and the old one comes back if it does not start. One switch in Settings turns it off.
- **The bKash number stays inside the exe** (T1.23): in the website's file, whoever took over the website could put in their own number. It stays
  a donation; there is no payment in the app (owner, same day).
- **Not done:** a signature with our own key (the key could be lost, and then nobody would ever get an update). Look at it again if the app gets many users.
- **Consequence:** every release needs the exe on GitHub first and `update.json` on the website last (`docs/website/README.md`). The owner's GitHub
  account needs two-step login (R39).

## ADR-028 — The app says "server"; the README says whose (T1.41, 1.7.0)
- **Date:** 2026-12-25 · **Decided by:** owner ("গুগলে… এই শব্দটা বাদ দিয়ে দিতে হবে… লিখতে হবে এনক্রিটেড হয়ে সার্ভারে যাই"), then "আচ্ছা ঠিক আছে" to the proposal
  to keep Google's name in the README.
- **Decision:** the app's Bangla texts don't name Google. They still say that the voice, and with translation on the text, goes to a server.
  The public README names Google and Google Translate.
- **Limit:** for the Microsoft Store this is not enough: its policy 10.5 wants a privacy policy that says who gets the data, and the user's yes inside
  the app before personal data goes to a third party (T1.42).

## ADR-029 — Release 1.7.0 as the first public version (T1.32)
- **Date:** 2026-12-25 · **Decided by:** owner, after running 1.7.0 on the laptop ("এবার সবকিছু মোটামুটি ঠিক আছে তাহলে লিংকটা তৈরি করে দাও আমি সার্ভারে দিয়ে
  দিই"; "English is also working properly then now I will upload it to the website"), on the condition that the torn "সার্ভারে" is fixed (T1.44).
- **Decision:** tag `v1.7.0` on the work branch after a green CI run (the cloud session may push only its own branch, so the owner presses "Publish
  release" on GitHub, `docs/website/README.md`); GitHub Releases gets the tested exe and `update.json`; the website links to
  `releases/latest/download/Baklipi.exe`.
- **Known and accepted:** the short list of 12 was not ticked one by one (R1); no code signing, so SmartScreen warns (R7); Google's free service is
  unofficial (R2); the cause of the owner's blue screens is unknown (R38).
- **`main`:** not created. The link does not need it, and CLAUDE.md keeps `main` for reviewed pull requests; the default branch stays as it is.

## ADR-030 — Self-update cannot be switched off; its description leaves Settings (T1.45, 1.8.0)
- **Date:** 2026-12-27 · **Decided by:** owner ("নিজে নিজে আপডেট হওয়ার অংশটা গ্রাহক যেন বন্ধ করতে না পারে… এই লেখাটা রাখার দরকার নাই প্রয়োজন হলে এটা প্রাইভেসি পলিসি লিখে রাখবা")
- **Decision:** the switch "নিজে নিজে আপডেট হবে" and its line go, and so does the sentence about the daily look and the download in the privacy text of Settings.
  Replaces "one switch in Settings turns it off" of ADR-027. "এখনই দেখুন" stays.
- **Condition:** the README's privacy part keeps saying what the app looks up, where the exe comes from and that no personal data goes along: a program that
  installs software by itself must say so somewhere public.
- **Not affected:** a Microsoft Store copy has no self-update at all (T1.42). Built on "বানাও পরের ভার্সন" (owner, 2026-12-30).

## ADR-031 — The panel may hide by itself after speaking: a switch in Settings (T1.46, 1.8.0)
- **Date:** 2026-12-27 · **Decided by:** owner ("কথা বলা শেষে এটা হাইড হয়ে যাবে আমার কন্ট্রোল অল্টার চাপলে সামনে আসবে", "ব্যবহারকারী চাইলে সেটিংস এর ভিতর থেকে… অন করে দিতে পারবে")
- **Decision:** a new switch "কথা শেষে প্যানেল লুকাবে". On: the panel leaves the screen after every session and comes back with Ctrl + Alt. Off, the default: it stays
  until ✕, as ADR-011 says. ADR-011's "goes only on ✕" now holds only while the switch is off.
- **Confirmed again 2026-12-29:** a switch in Settings, off by default (the panel stays); when on, the panel goes after the 3–4 s of silence, so at the 4 s end of the session without a further delay.
- **Details proposed, not yet confirmed by the owner:** ~1 s after the last text when ended with Enter, after an error word has been read, and never under the mouse (PLAN.md 🙈).
- Built on "বানাও পরের ভার্সন" (owner, 2026-12-30), with the details as proposed.

## ADR-032 — One look: orange icon, our own welcome window (T1.48, 1.8.0)
- **Date:** 2026-12-30 · **Decided by:** owner in general ("ডিজাইন যদি সংশোধন করা লাগে কোথাও সংশোধন করো"); the details below are Claude's, told to the owner afterwards.
- **Decision:** the icon of the tray, the exe and the title bars has the orange of the app's microphone (ADR-013) instead of green; the first-launch window has the look of Settings (ADR-019).
- **Way back:** the icon's colour is one word in `bangla_voice/icon.py`.

## ADR-033 — Release 1.8.0
- **Date:** 2026-12-30 · **Decided by:** owner, after running it on the laptop ("অ্যাপস ভালোভাবে কাজ করছে ল্যাপটপে আমি ল্যাপটপে টেস্ট করে দিয়েছি তাহলে ওয়েবসাইটে তুলে দাও")
- **Decision:** the owner presses "Publish release" for `v1.8.0` (a cloud session cannot push tags); the tag's run builds and tests again and adds the exe and `update.json`;
  the website gets the new version number and `update.json` last. The owner writes no release text: the workflow does.
- **Known and accepted:** A105–A111 were not ticked one by one; two real monitors were not tried (A112); this is the first real self-update of 1.7.0 users (R40).
