# রিলিজ অডিট — বাংলা ভয়েস টাইপিং v1.1.0

> রিপো রুটের `ENGINEERING_PROTOCOL.md` পূরণ করা হয়েছে।
> এটা Windows ডেস্কটপ অ্যাপ, Android না। তাই Play/AAB এর জায়গায় Windows এর সমতুল্য জিনিস দেখা হয়েছে, আর যা খাটে না তা `N/A` + কারণ।

Project: বাংলা ভয়েস টাইপিং (Windows 10/11) · Version: 1.1.0 · Date: ২০২৬-১১-২৭ · Reviewed by: Claude (মালিকের সাইন-অফ বাকি)

## Part A — SDLC

| # | ধাপ | প্রমাণ | ✔ |
|---|---|---|---|
| 1 | Research | PLAN.md §২: Gboard ইঞ্জিন Windows এ আনা যায় না; ফ্রি/Cloud/অফলাইন তিন অপশনের তুলনা; Win+H এ বাংলা নেই | ☑ |
| 2 | Plan | PLAN.md §১ (লক্ষ্য), §৫ (ফেজ), §৬ (সিদ্ধান্ত) | ☑ |
| 3 | Design | PLAN.md §৪ (থ্রেড, hook, VAD, প্যানেল, ইনসার্ট), §৪.৬ (সময়ের হিসাব), CLAUDE.md layout | ☑ |
| 4 | Risk Analysis | `docs/RISKS.md` (১৪টা ঝুঁকি, P×I স্কোর, প্রতিকার, ট্রিগার) | ☑ |
| 5 | Execute | Git ব্রাঞ্চ `ccr-66e784ce-yc8ypn`, প্রতি কাজের নোট `docs/features/T*.md` | ☑ (নোট: শুরুর কমিটগুলোতে task ID ছিল না। T1.07 থেকে আছে) |
| 6 | Test & Review | `docs/TEST-PLAN.md`: Unit, integration, system, security, performance সব অটো। Acceptance (আসল ডিভাইস) বাকি | ◐ |
| 7 | Deliver | CI exe artifact; `v*` ট্যাগে GitHub Release; CHANGELOG | ◐ (রিলিজ ট্যাগ এখনো দেওয়া হয়নি) |

## Part B — ১০ পয়েন্ট অডিট

| # | বিষয় | অবস্থা |
|---|---|---|
| 1 | Data Storage | ☑ `%APPDATA%\BanglaVoiceTyping\` এ শুধু `settings.json` (ভাষা, সময়) আর `app.log` থাকে। কোনো ব্যক্তিগত তথ্য নেই; বলা লেখা বা অডিও সেভ হয় না (টেস্টে যাচাই)। ☑ নেটওয়ার্ক শুধু HTTPS (R14 ঠিক করা হয়েছে)। encryption-at-rest N/A, কারণ সংবেদনশীল ডেটা রাখা হয় না। `allowBackup` N/A (Android না) |
| 2 | AuthN/AuthZ | N/A: কোনো অ্যাকাউন্ট, লগইন বা সার্ভার নেই |
| 3 | API Keys & Secrets | ☑ কোনো secret নেই (`test_no_secrets_in_repository`)। Google এর ফ্রি endpoint লাইব্রেরির পাবলিক key দিয়ে চলে; আমাদের কোনো key নেই। পেমেন্ট N/A |
| 4 | Security (OWASP) | ☑ **Insecure Communication: HTTPS বাধ্যতামূলক** (আগে http ছিল, ঠিক করা হয়েছে)। ☑ Supply chain: `pip-audit` CI তে, শূন্য দুর্বলতা। ☑ ruff `S` (bandit) শূন্য। ◐ **লাইসেন্স:** `docs/THIRD-PARTY-LICENSES.md`। `flac-win32.exe` = GPL-2.0, নোটিশ সাথে দেওয়া হয়; বাদ দেওয়ার প্রস্তাব মালিকের সিদ্ধান্তের অপেক্ষায় (R15)। pystray = LGPL-3.0 (লাইব্রেরি হিসেবে, অপরিবর্তিত)। ☑ Input validation: `settings.json` এর মান যাচাই ও সীমায় আটকানো। SQL/XSS/CSRF/WebView N/A (ডাটাবেস বা ওয়েব নেই)। Obfuscation/MobSF N/A (Windows exe; গোপন কিছু নেই) |
| 5 | Scalability | N/A: সার্ভার নেই। প্রত্যেক ব্যবহারকারী সরাসরি Google এ যান। Google এর সীমা R2 তে ধরা আছে |
| 6 | Performance | ☑ **মাপা হয়েছে (CI run #6): cold start ১.৪৮ সে (লক্ষ্য < ২ সে ✅), মেমরি ৫৬ MB, exe ২২.৩ MB।** CI তে বাজেট গেট আছে (১০ সে / ২৫০ MB)। ☐ কম RAM এর ল্যাপটপে বাস্তব পরীক্ষা (acceptance A18)। Play pre-launch N/A |
| 7 | Error Monitoring | ☑ লোকাল লগ (`app.log`, rotating, ২৫৬ KB), ব্যক্তিগত লেখা লগে যায় না। ☑ windowed exe এ `print` নেই। Crashlytics/Sentry N/A: ব্যবহারকারীর অনুমতি ছাড়া ডেটা পাঠাতে চাই না। সমস্যা হলে ব্যবহারকারী লগ ফাইল পাঠান (README) |
| 8 | Backup & DR | N/A: হারানোর মতো ডেটা নেই। সেটিংস না থাকলে ডিফল্টে চলে (`test_corrupt_file_falls_back`) |
| 9 | System Design | ☑ ডিজাইন PLAN.md §৪ আর CLAUDE.md এ। ☑ স্তর আলাদা: pure লজিক (segmenter, chord, text, settings) ↔ OS (winapi, winhook) ↔ UI (panel, tray)। ☑ নেট না থাকলে crash নয়: timeout + পরিষ্কার এরর। API তালিকা N/A |
| 10 | Store policy | Play N/A। Windows: ☐ code signing নেই (R7: SmartScreen সতর্কতা দেখায়, README তে উপায় লেখা)। ☑ শুধু মাইক ব্যবহার হয়, সেটাও শুধু সেশনের সময়। ☑ প্রাইভেসি: README তে লেখা আছে যে কণ্ঠ Google এ যায় |

## Part C — খোলা সমস্যা (Priority অনুযায়ী)

| Level | সমস্যা | অবস্থা |
|---|---|---|
| CRITICAL | কণ্ঠ HTTP তে যাচ্ছিল (R14) | ✅ ঠিক করা হয়েছে |
| HIGH | আসল ল্যাপটপে acceptance টেস্ট হয়নি (R1) | ⏳ মালিকের টেস্টের অপেক্ষায়, এটা রিলিজ আটকে রেখেছে |
| HIGH | অপ্রত্যাশিত এররে সেশন আটকে যাওয়া (R16, কোড রিভিউ) | ✅ ঠিক করা হয়েছে (টেস্ট + mutation) |
| MEDIUM | code signing নেই (R7); clipboard history (R9); Word এর ফরম্যাট হারানো (🐞 ক-২); GPL flac (R15) | মালিকের সিদ্ধান্ত / পরের আপডেটে |

## Part D — টেস্ট লেভেল

`docs/TEST-PLAN.md` §১ দেখুন। ১–৩ আর ৫–৭ অটো। ৪ (acceptance) বাকি।

## Part E — Release Sign-off

- ☐ Part A সব ধাপ সম্পন্ন (৬ আর ৭ আংশিক: acceptance আর ট্যাগ বাকি)
- ☑ Part B তে কোনো CRITICAL খোলা নেই; ☐ HIGH: acceptance টেস্ট বাকি
- ☐ ভার্সন ট্যাগ `v1.1.0` (`pyproject.toml` আর `__version__` = 1.1.0, CHANGELOG তৈরি)
- N/A Keystore: Android না। code signing সার্টিফিকেট নেওয়া হলে এখানে তার ব্যাকআপ রাখা বাধ্যতামূলক হবে
- N/A Crashlytics (B7 দেখুন)

Signed: ________________ (মালিক)  Date: ________
