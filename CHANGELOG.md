# Changelog / পরিবর্তনের তালিকা

Versions follow Semantic Versioning (`MAJOR.MINOR.PATCH`). Newest first.
Git tag `vX.Y.Z` builds the exe and attaches it to a GitHub Release.

## 1.8.0 — 2026-12-30
### Added / নতুন
- **The panel can leave the screen by itself (T1.46, ADR-031):** Settings → "কথা শেষে প্যানেল লুকাবে". When you have finished speaking the panel
  goes, and Ctrl + Alt brings it back. Off by default: then it stays and waits, as before. An error word can still be read, and the panel never
  goes away under the mouse.
  সেটিংসে নতুন সুইচ: কথা শেষ হলে প্যানেল নিজে লুকাবে, Ctrl + Alt চাপলে আবার আসবে। শুরুতে বন্ধ, তাই আগের মতোই সামনে থাকে।
### Changed / বদলেছে
- **Updates always come by themselves (T1.45, ADR-030):** the switch and its description left Settings; "এখনই দেখুন" (check now) stays. How it works
  and that nothing about you is sent is in the README.
  নিজে নিজে আপডেট হওয়া আর বন্ধ করা যায় না; সেটিংসে শুধু "এখনই দেখুন" আছে। বিস্তারিত README তে।
- **One look everywhere (T1.48):** the first-launch window has the same warm off-white look as Settings (dark when Windows is dark), the icon in the
  tray and of the exe is orange like the microphone in the app (it was green), and the app's windows carry that icon instead of a feather.
  স্বাগত জানালা এখন সেটিংসের মতোই দেখতে, আর মাইক আইকন সব জায়গায় কমলা (আগে সবুজ ছিল)।
### Fixed / ঠিক হয়েছে
- **Esc and Enter (T1.48, fix log #15):** an Esc held a moment too long ended listening and then also reached your own app, where it can close
  a dialog. And after Win + L with Enter still down, the next Enter while speaking did nothing.
  Esc একটু বেশি চেপে রাখলে সেটা আর আপনার অ্যাপে যায় না।
- **Two screens (T1.48, fix log #16):** on a second screen the › row could open outside it; and a panel that waited on a screen that was then
  unplugged comes back to the corner with the next Ctrl + Alt.
  দ্বিতীয় মনিটরে তীরের সারি আর স্ক্রিনের বাইরে খোলে না; মনিটর খুলে নিলে Ctrl + Alt এ প্যানেল ফিরে আসে।

## 1.7.0 — 2026-12-25 (the first public release)
### Added / নতুন
- **The app updates itself (T1.40, ADR-027).** Once a day it looks on our website; a new version is downloaded from our GitHub Releases, checked
  (SHA-256), tried, and installed when you are not speaking. If the new version does not start, the old one comes back. Settings has a switch
  and "এখনই দেখুন" (check now). Nothing about you is sent.
  অ্যাপ নিজে নিজে আপডেট হয়: দিনে একবার দেখে, নতুন ভার্সন এলে নামিয়ে বসায়। সেটিংসে বন্ধ করা যায়, "এখনই দেখুন" বোতামও আছে।
### Changed / বদলেছে
- **Smaller, thinner panel (T1.39, ADR-026):** 204 × 42 instead of 240 × 56, a quarter thinner; the open row is lower too. The words keep their
  size (only "ক্লিক করে বলুন" gets a little smaller while translation is on), and a click still counts in the whole height of the bar.
  প্যানেল আরও ছোট আর চিকন; লেখা আগের মতোই বড়।
- **"Server" instead of "Google" in the app's own words (T1.41, ADR-028):** the privacy line in Settings and the message without internet. The README
  still names Google.
  অ্যাপের লেখায় "Google" এর বদলে "সার্ভার"; README তে আগের মতোই Google এর নাম আছে।
- **Spelling and wording checked (T1.43):** "কীভাবে", "ফেরান", "বাক্‌লিপির", and "ইনস্টল" in the instructions.
  অ্যাপের সব বাংলা লেখার বানান মিলিয়ে দেখা হয়েছে।
### Fixed / ঠিক হয়েছে
- **No torn letters in long texts (T1.44, fix log #14):** in the privacy line the last sign of "সার্ভারে" stood apart, on a dotted circle. Tk, the
  window library, cuts a line after 200 bytes on Windows; long texts are now broken between words before that.
  লম্বা লেখায় কোনো অক্ষরের কার আর আলাদা হয়ে যায় না ("সার্ভারে")।

## 1.6.0 — not released (superseded by 1.7.0)
### Changed / বদলেছে
- **New "?" help window (T1.35, ADR-024):** three picture steps, the signs you can say, how to end, and one tip, with very little
  text. Warm off-white like Settings (dark in dark mode), instead of Windows' white message box. Ctrl + Alt now works while it
  is open: it closes and listening starts.
  "?" এর নতুন জানালা: তিন ধাপের ছবি, মুখে বলার চিহ্ন, শেষ করার উপায়; অল্প লেখা, অফ-হোয়াইট। খোলা থাকলেও Ctrl + Alt কাজ করে।
- **The app rests while it waits (T1.38):** it no longer looks for work 33 times a second. Measured on Linux: 1.2 % → 0.1 % of one
  processor core.
  বসে থাকার সময় অ্যাপ এখন প্রায় কোনো CPU নেয় না।
- **The microphone library no longer talks to sound drivers (T1.37, ADR-025).** It is built from the same source with only Windows'
  ordinary sound system, which the app has always recorded through. Opening Settings no longer restarts the sound system.
  মাইকের লাইব্রেরি আর সাউন্ড ড্রাইভারের সাথে সরাসরি কথা বলে না; সেটিংস খুললে সাউন্ড সিস্টেম আর নতুন করে চালু হয় না।
- The company name has no dot at the end: **A&R Solution BD** (T1.33, ADR-023).
  কোম্পানির নামের শেষে আর ডট নেই।
### Fixed / ঠিক হয়েছে
- **One click on › opens the row (T1.34, fix log #13).** A click during which the finger slid a few pixels was taken for dragging the
  panel. Buttons are also easier to hit, and a double click no longer opens and closes the row at once.
  তীরে এক ক্লিকেই সারি খোলে।
- **A microphone that goes silent no longer hangs the app (T1.36, fix log #12):** after an unplugged headset or a sleeping laptop the
  panel stayed on "শুনছি…", Enter did nothing and every later try said "মাইক ব্যস্ত". Now listening ends within seconds, what you
  had said is still typed, the panel says "মাইক চুপ", and the next Ctrl + Alt works.
  মাইক খুলে গেলে বা ল্যাপটপ ঘুমালে অ্যাপ আর আটকে থাকে না।
- A microphone plugged in after the app started is noticed at the next Ctrl + Alt (T1.37).
  অ্যাপ চালুর পরে লাগানো মাইক পরের Ctrl + Alt এই ধরা পড়ে।

## 1.5.0 — not released (superseded by 1.6.0)
### Added / যোগ হয়েছে
- **The app tells a human voice from noise (T1.27, ADR-021).** A small speech model (Silero VAD, MIT) runs on the
  computer itself and answers "is this a voice?" 30 times a second. Fans, running water, dishes, machines and typing no
  longer count as speech, so listening ends by itself 4 s after you stop, also in a noisy room. A voice much weaker than
  yours (a television further away) is left out too. Nothing this model hears leaves the computer. If it cannot be loaded,
  the app works on by loudness alone.
  অ্যাপ এখন মানুষের গলা আর শব্দ আলাদা করে। ফ্যান, পানি, বাসন, মেশিন বা কীবোর্ডের শব্দে শোনা আর আটকে থাকে না।
- **"শব্দ বেশি"** on the panel when Google could not understand you because the room is loud, or when voices all around never
  pause for a minute (T1.27).
  চারপাশে শব্দ বেশি হলে প্যানেলে "শব্দ বেশি" দেখায়।
- **Settings → মাইক্রোফোন (T1.27):** choose which microphone to use, and a 6-second **microphone test** with a level bar and one
  plain sentence: clear, too soft, too noisy, or no sound at all. The test keeps and sends nothing.
  সেটিংসে কোন মাইক, আর "মাইক পরীক্ষা": আপনার গলা কতটা পরিষ্কার শোনা যায়, এক বাক্যে বলে।
- **A net hiccup is tried once more** before "নেট নেই" is shown, so a phrase is not lost to it (T1.28).
  নেট এক মুহূর্ত আটকালে অ্যাপ নিজে আরেকবার চেষ্টা করে।
- ⚙ has a small **"সেটিংস"** tooltip (T1.26).
### Changed / বদলেছে
- **New look (T1.26, ADR-019):** the panel is light see-through glass (solid when Windows' "Transparency effects" are off);
  the open row shows only the ⚙ sign. The Settings window is warm off-white (dark in dark mode) with rounded cards, orange
  switches and side-by-side buttons, and ends with **"Developed by A&R Solution BD."**, the name being the link to the website.
  প্যানেল হালকা স্বচ্ছ কাঁচের মতো। সেটিংস নতুন সাজে: অফ-হোয়াইট, গোল কোণার কার্ড, কমলা সুইচ, সবার নিচে "Developed by A&R Solution BD."
- **"দাড়ি", "কমা", "কোলন" as ordinary words (T1.29):** "মুখে দাড়ি আছে", "দাম কমা দরকার" and "কোলন ক্যান্সার" are now written as said.
  At the end of a sentence, or anywhere the words around it don't say otherwise, they are punctuation as before.
  "মুখে দাড়ি আছে" বললে এখন "মুখে। আছে" হয় না।
- **Dictated text stays out of Win + V** (Windows' clipboard history) and off your other devices (T1.30).
  বলে লেখা কথা আর Win + V এর তালিকায় জমা হয় না।
- One session listens for at most 5 minutes and ends at a pause, never in the middle of a word (T1.27, owner, ADR-020).
  একবারে সর্বোচ্চ ৫ মিনিট শোনে, কথার মাঝখানে কাটে না।
### Fixed / ঠিক হয়েছে
- In noise that started while you were speaking, listening never ended by itself (fix log #10).
  কথা বলার মাঝে ফ্যান বা অন্য শব্দ শুরু হলে শোনা আর নিজে থামত না।
- Settings are saved in one step, so a crash or power cut while saving cannot empty them.
  সেভ করার সময় কম্পিউটার বন্ধ হলেও সেটিংস হারায় না।
- The exe is built with exact library versions, so the tested exe is the shipped exe (T1.31).
### Not changed / বদলায়নি
- Google still turns the speech into text, and the audio sent to it is prepared as in 1.4.0. Measured on 360 real requests with
  Bangla speech in noise, removing the noise before sending did not help reliably, so the app does not do it (T1.27).
- Donate stays hidden until the bKash number is set; its new card is ready (T1.23, T1.26).

## 1.4.0 — not released (superseded by 1.5.0)
### Added / যোগ হয়েছে
- **Welcome window on the first launch** with big orange **[Ctrl] + [Alt]** keys and four short lines on how to speak.
  It replaces the tray notification that Windows often hides. Pressing Ctrl + Alt closes it and starts listening
  (T1.24, ADR-016).
  প্রথমবার চালু হলে একটা স্বাগত জানালা: বড় কমলা [Ctrl] + [Alt]। Ctrl + Alt চাপলে জানালা বন্ধ হয়ে শোনা শুরু হয়।
- **Settings starts with "শর্টকাট: Ctrl + Alt"**, bold, the keys in the mic's orange (T1.24).
  সেটিংস খুললেই সবার উপরে বোল্ড আর কমলা রঙে "শর্টকাট: Ctrl + Alt"।
- **New-version news (T1.22):** once every 7 days the app reads a tiny file on the owner's website
  (`https://arsolutionbd.com/baklipi/update.json`). A newer version is told once (tray notification, never while you
  speak) and shown in Settings → About with a download link. Nothing is downloaded by itself and nothing about you is
  sent. It can be turned off in Settings.
  ৭ দিনে একবার নতুন ভার্সনের খবর দেখে; নতুন থাকলে একবার জানায়। নিজে কিছু ডাউনলোড করে না, আপনার কোনো তথ্য যায় না।
- The tagline **"বাংলা ভয়েস টাইপিং"** next to the name in window titles, the tray tooltip and the release, so people
  who search for it find it (T1.20). The website **arsolutionbd.com** is in About, right after
  **A&R Solution BD.** (now bold) (T1.20, T1.21, ADR-015).
  নামের পাশে "বাংলা ভয়েস টাইপিং"। সম্পর্কে অংশে বোল্ড "A&R Solution BD." আর তার পাশে ওয়েবসাইট।
### Changed / বদলেছে
- **"চালু হচ্ছে…" → "শুনছি…" (T1.25, ADR-017):** after Ctrl + Alt the panel says "চালু হচ্ছে…" with a grey mic
  until the microphone really delivers sound, then "শুনছি…" with the orange mic. Before, "বলুন…" appeared before the
  microphone was open, so a word said at once could be lost. The sound system now starts once, shortly after the
  app starts, instead of twice on every Ctrl + Alt, so listening starts sooner. The microphone itself is still closed
  while you are not speaking.
  Ctrl + Alt এর পরে মাইক সত্যি চালু না হওয়া পর্যন্ত "চালু হচ্ছে…", তারপর "শুনছি…"। মাইক আগের চেয়ে তাড়াতাড়ি চালু হয়।
- **"বাং ⇄ EN" has rounded corners** (6 px, drawn smooth). **✕ sits at the very right** of the bar; while the › row
  is open above the bar, ✕ is at the row's top-right corner instead (T1.21).
  "বাং ⇄ EN" এর কোণা গোল। ✕ একদম ডানে; সারি খোলা থাকলে ✕ উপরের ডান কোণে।
- Donate text: "ডোনেট না করলেও অ্যাপের সব কিছু আগের মতোই চলবে।" Donate stays hidden until the bKash number is set
  (T1.23; the QR picture comes with the number).
  Donate এর লেখা বদলেছে। বিকাশ নাম্বার দেওয়ার পরে Donate দেখা যাবে।

## 1.3.1 — not released (superseded by 1.4.0) (waits for the owner's laptop test, `docs/TEST-PLAN.md` §4, A48–A56)
### Changed / বদলেছে
- The small bar is **one line**: mic on the left, then the word, then a sideways **›** and **✕** at the right. The arrow
  shows **‹** while the extra row is open. The bar is 240 px wide (was 216) so every word still fits (T1.17, ADR-013).
  ছোট প্যানেল এক লাইনে: বাঁয়ে মাইক, ডানে পাশের দিকের তীর (›) আর তার পাশে ✕। সারি খোলা থাকলে তীর ‹।
- The microphone is **orange** (`#CA5010`) instead of the Windows accent blue. "লিখছি…" (typing) is now blue so it
  still looks different (T1.17, ADR-014).
  মাইক এখন কমলা। "লিখছি…" এর সময় নীল।
- Translation button **বাং ⇄ EN**: one click anywhere on it turns translation on and the button turns orange; another
  click turns it off. Still Bangla → English only (T1.18).
  অনুবাদের বোতাম "বাং ⇄ EN": এক ক্লিকে চালু (কমলা), আবার ক্লিকে বন্ধ।
- **Microphone tuning (T1.19):** sound below the voice (fan and AC hum, knocks on the desk) is filtered out before the
  app listens or sends anything to Google, so the app follows your voice, not the room. More audio is kept around each
  phrase (0.5 s before, 0.4 s after), quiet phrases are raised, and a single word gets some silence around it, which
  helps Google with one-word corrections. If Google understood nothing in clear speech, the panel says **"আবার বলুন"**
  for 2 s, and the microphone does not become less sensitive.
  মাইক টিউনিং: ফ্যান বা AC এর গুমগুম শব্দ ছেঁকে ফেলা হয়, যাতে মাইক আপনার কণ্ঠের দিকে মনোযোগ দেয়। একটা শব্দ বলে ভুল
  ঠিক করা সহজ হয়েছে। Google না বুঝলে প্যানেলে "আবার বলুন"।
### Fixed / ঠিক করা হয়েছে
- A word said right after Ctrl + Alt (within the first 0.2 s) was taken as background noise and lost, and it made the
  microphone less sensitive for the rest of the session (fix log #9).
  Ctrl + Alt চাপার সাথে সাথে বলা শব্দ হারিয়ে যেত; ঠিক করা হয়েছে।

## 1.3.0 — not released (superseded by 1.3.1) (waits for the owner's laptop test, `docs/TEST-PLAN.md` §4, A40–A47)
### Added / যোগ হয়েছে
- A small **› arrow** under ✕ on the panel opens one extra row; the panel itself keeps its size. The row has a
  **বাং / EN** switch (translation off/on in one click, no tray menu needed), **⚙ সেটিংস** and **? help**. The row
  opens above the panel (below it near the top of the screen) and stays open or closed as you left it (T1.16).
  প্যানেলের ✕ এর নিচে তীর: ক্লিক করলে একটা সারি খোলে; তাতে এক ক্লিকে বাং/EN (অনুবাদ চালু/বন্ধ), সেটিংস আর সাহায্য।
- **Settings window** (⚙ on the panel, or the tray menu): all tray options in one place, plus **"সম্পর্কে (About)"**:
  version, "A&R Solution BD.", the website link (shown once the address is set; https only), a privacy line, help
  and Donate (once the bKash number is set) (T1.15/T1.16).
  সেটিংস উইন্ডো: সব অপশন এক জায়গায়, আর "সম্পর্কে" অংশে A&R Solution BD., ওয়েবসাইট, প্রাইভেসি, Donate।
### Changed / বদলেছে
- Clicking ⚙ or ? while you speak first finishes the speech (the words go to your app), then opens the window.
  কথা বলার মাঝে ⚙ চাপলে আগে কথাটা লেখা হয়, তারপর সেটিংস খোলে।

## 1.2.0 — not released (superseded by 1.3.0; the owner used it on the laptop) (waits for the owner's laptop test, `docs/TEST-PLAN.md` §4)
### Changed / বদলেছে
- New name: **বাক্‌লিপি (Baklipi)**; the file is now `Baklipi.exe`. Settings and auto-start carry over (T1.12, ADR-010).
  নতুন নাম বাক্‌লিপি। আগের সেটিংস আর Windows এর সাথে চালু হওয়া আগের মতোই থাকে।
- A much smaller panel in the style of Windows voice typing (Win + H): rounded bar, smooth round microphone in
  your Windows accent colour, follows the Light/Dark theme. Recognised text is no longer shown in the panel; it
  only appears in your app (T1.09).
  অনেক ছোট, Win + H এর মতো প্যানেল; মসৃণ মাইক; Light/Dark থিম মানে; প্যানেলে আর লেখা দেখায় না।
- The panel opens at the bottom-right corner. Drag it anywhere; it opens there next time. Tray menu → "প্যানেল আগের
  জায়গায় ফেরাও" brings it back (T1.09).
  প্যানেল টেনে যেকোনো জায়গায় রাখা যায়, পরের বার সেখানেই আসে।
- Errors show one short word on the panel ("মাইক নেই", "নেট নেই"); details come in a Windows notification (T1.09).
  এরর এখন ছোট এক শব্দে; বিস্তারিত Windows এর নোটিফিকেশনে।
- Dictation stops after **4 s** of silence instead of 5 s (owner, T1.09). Saved custom values are kept.
  ৫ এর বদলে ৪ সেকেন্ড চুপ থাকলে বন্ধ হয়।
- Audio goes to Google as raw 16-bit PCM over HTTPS; the GPL-2.0 `flac-win32.exe` is no longer inside the exe
  (T1.10, risk R15 closed).
  GPL লাইসেন্সের FLAC প্রোগ্রাম বাদ; অডিও সরাসরি HTTPS এ যায়।
- After a session the panel **stays on screen**, waiting ("ক্লিক করে বলুন"). Click the mic or press Ctrl + Alt to
  speak again. Esc drops the current speech but keeps the panel; only ✕ hides it. While waiting the microphone
  is off and Enter/Esc work normally (T1.14, ADR-011).
  প্যানেল এখন স্ক্রিনে থেকে যায়; মাইকে ক্লিক বা Ctrl + Alt চাপলে আবার শোনে; শুধু ✕ চাপলে সরে যায়।
### Added / যোগ হয়েছে
- **Bangla → English (experimental):** tray menu → "বাংলা বলে ইংরেজি লিখুন". Speak Bangla, English is typed (Google
  Translate's free service, HTTPS, only the text is sent). Off by default; if translation fails, the Bangla is
  typed. The panel shows "EN" while it is on (T1.11).
  বাংলায় বললে ইংরেজিতে লেখা (পরীক্ষামূলক)। মেনু থেকে চালু করতে হয়; অনুবাদ না হলে বাংলাই বসে।
- "❤ সাপোর্ট করুন (Donate)" in the tray menu shows the bKash number with a copy button. Hidden until the owner
  sets the number (T1.09, ADR-008).
  bKash এ দানের অপশন; নম্বর বসানো পর্যন্ত লুকানো।
### Fixed / ঠিক করা হয়েছে
- Starting again right after Esc (Ctrl + Alt or a click on the mic) could close the app: two sessions used the
  microphone at once. Now a new session waits for the old one to release it (fix log #8).
  Esc এর পরপরই আবার বলা শুরু করলে অ্যাপ বন্ধ হয়ে যেতে পারত; ঠিক করা হয়েছে।
- Text copied from Word or a browser (bold, colours, pictures) is no longer reduced to plain text by paste mode;
  the app types instead when the clipboard holds formatting (T1.13, review ক-২, fix log #7).
  Word থেকে কপি করা লেখার ফরম্যাট আর হারায় না।

## 1.1.0 — not released (superseded by 1.2.0; the owner used it on the laptop on 2026-12-09)
### Added / যোগ হয়েছে
- Ctrl + Alt opens a small voice panel at the bottom of the screen; it never takes focus from your app (T1.01, T1.03).
  Ctrl + Alt চাপলে স্ক্রিনের নিচে ছোট ভয়েস প্যানেল আসে; কার্সর আপনার অ্যাপেই থাকে।
- Gboard-style dictation: start speaking any time within 8 s; each phrase is typed after a 1 s pause; it stops
  by itself after 5 s of silence; Enter = finish, Esc = cancel (T1.02).
  Gboard এর মতো: ৮ সেকেন্ডের মধ্যে যখন খুশি বলা শুরু, ১ সেকেন্ড থামলে লেখা, ৫ সেকেন্ড চুপ থাকলে নিজে বন্ধ।
- Tray icon with language, insert mode, Bangla digits, start with Windows, help and exit; single instance;
  log file (T1.05).
  টাস্কবারে আইকন ও মেনু, Windows এর সাথে চালু, একটাই কপি চলে।
- CI on Windows: lint, dependency audit, unit and smoke tests, real Google recognition of the built exe over
  HTTPS, start-up time and memory budgets, weekly early-warning run, release upload on tags (T1.06, T1.07).
  প্রতিটা পরিবর্তনে Windows এ স্বয়ংক্রিয় টেস্ট ও বিল্ড।
### Fixed / ঠিক করা হয়েছে
- A garbled or cut-off Google answer could leave the panel stuck on "লিখছি…" with Enter blocked; now every
  error ends the session cleanly, plus a 60 s safety net (T1.08, fix log #5).
  অপ্রত্যাশিত এররে প্যানেল আটকে যেত আর Enter কাজ করত না; এখন ঠিক।
- Esc now also drops text that was already waiting to be typed (T1.08, fix log #6).
  Esc চাপলে লাইনে থাকা লেখাও আর টাইপ হয় না।
- Voice was sent to Google over plain HTTP by the speech library's default; now always HTTPS (T1.07, risk R14).
  কণ্ঠ এনক্রিপশন ছাড়া যাচ্ছিল; এখন সবসময় HTTPS।
- The exe would have missed the FLAC encoder → now bundled by our own PyInstaller hook (38 MB smaller too) (T1.06).
- No hang when the network stalls (10 s timeout); clear Bangla message when the microphone cannot be opened (T1.02).
- An image or file on the clipboard is never destroyed by pasting (T1.04).
### Changed / বদলেছে
- Third-party licence list ships with every build (`docs/THIRD-PARTY-LICENSES.md`) (T1.08).
- The old Ctrl + Shift + B toggle and the settings window are gone (they clashed with Avro/Bijoy layout switching).

## 1.0.0 — 2026-11-27 (first version, not released)
- Bangla voice typing with Ctrl + Shift + B, a small settings window, spoken punctuation, Bangla digits (T0.01).
