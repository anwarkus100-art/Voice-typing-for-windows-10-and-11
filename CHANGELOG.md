# Changelog / পরিবর্তনের তালিকা

Versions follow Semantic Versioning (`MAJOR.MINOR.PATCH`). Newest first.
Git tag `vX.Y.Z` builds the exe and attaches it to a GitHub Release.

## 1.1.0 — not released yet (waits for the owner's acceptance test, `docs/TEST-PLAN.md` §4)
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
