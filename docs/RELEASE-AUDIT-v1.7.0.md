# রিলিজ অডিট — বাক্‌লিপি (Baklipi) v1.7.0

> রিপো রুটের `ENGINEERING_PROTOCOL.md` অনুযায়ী। Android/Play এর জায়গায় Windows এর সমতুল্য; যা খাটে না তা `N/A` + কারণ।

Project: বাক্‌লিপি (Windows 10/11) · Version: 1.7.0 (প্রথম পাবলিক রিলিজ) · Date: ২০২৬-১২-২৫ · Reviewed by: Claude · প্রকাশের অনুমতি: মালিক (ADR-029)

## Part A — SDLC
| # | ধাপ | প্রমাণ | ✔ |
|---|---|---|---|
| 1 | Research | PLAN.md §২, `docs/MARKET-ANALYSIS.md`; T1.27 এ আসল বাংলা কথার উপর মাপা | ☑ |
| 2 | Plan | PLAN.md, প্রতি কাজের অংশ (T1.01–T1.44) | ☑ |
| 3 | Design | PLAN.md §৪, CLAUDE.md layout, `docs/DECISIONS.md` (ADR-001–029), মালিকের বাছা ছবি `docs/mockups/` | ☑ |
| 4 | Risk Analysis | `docs/RISKS.md` (R1–R40) | ☑ |
| 5 | Execute | ব্রাঞ্চ `ccr-66e784ce-yc8ypn`, নোট `docs/features/T*.md` | ☑ |
| 6 | Test & Review | CI সবুজ (নিচে Part D); মালিকের ল্যাপটপে ব্যবহার | ◐ (ছোট তালিকার ১২টা একে একে টিক দেওয়া হয়নি) |
| 7 | Deliver | ট্যাগ `v1.7.0` → GitHub Release (exe + `update.json`), CHANGELOG | ☑ |

## Part B — ১০ পয়েন্ট অডিট
| # | বিষয় | অবস্থা |
|---|---|---|
| 1 | Data Storage | ☑ `%APPDATA%\BanglaVoiceTyping\` এ শুধু `settings.json` আর `app.log`; কণ্ঠ বা লেখা কোথাও জমা হয় না (টেস্ট)। ☑ শুধু HTTPS। ☑ বলা লেখা Win + V তে জমে না (T1.30) |
| 2 | AuthN/AuthZ | N/A: অ্যাকাউন্ট বা লগইন নেই |
| 3 | API Keys & Secrets | ☑ আমাদের কোনো চাবি নেই (`test_no_secrets_in_repository`)। পেমেন্ট নেই; Donate লুকানো |
| 4 | Security | ☑ HTTPS বাধ্যতামূলক। ☑ নিজে নিজে আপডেট: exe শুধু আমাদের GitHub Releases থেকে আর SHA-256 ওয়েবসাইট থেকে, দুটো না মিললে বসে না (R39)। ☑ `pip-audit`: একটা অনুমোদিত ছাড় (ADR-022, R34)। ☑ GPL নেই; `docs/THIRD-PARTY-LICENSES.md` রিলিজের সাথে। ☑ মালিক GitHub এ দুই ধাপের লগইন (2FA) চালু করেছেন (প্রকাশের পরে, ২০২৬-১২-২৫, মালিকের কথা) |
| 5 | Scalability | N/A: নিজের সার্ভার নেই। Google এর সীমা R2। exe GitHub থেকে নামে, ওয়েবসাইট থেকে নয় |
| 6 | Performance | ☑ চালু হওয়া ১.৯৬ সে. (বাজেট ১০), মেমরি ৮৬ MB (বাজেট ২৫০), exe ২৮.৪ MB; বসে থাকলে CPU প্রায় শূন্য (T1.38) |
| 7 | Error Monitoring | ☑ লোকাল `app.log` (ব্যক্তিগত লেখা নেই)। Crashlytics N/A: অনুমতি ছাড়া কিছু পাঠানো হয় না |
| 8 | Backup & DR | ☑ আপডেট খারাপ হলে পুরনো exe ফেরে (CI তে আসল exe দিয়ে ৫টা ঘটনা)। ওয়েবসাইটের আগের `update.json` ফিরিয়ে দিলে নতুন আপডেট থামে |
| 9 | System Design | ☑ pure লজিক ↔ OS ↔ UI আলাদা; নেট, মাইক বা মডেল না থাকলেও অ্যাপ চলে |
| 10 | Store policy | N/A (Store পরে, T1.42)। ☐ code signing নেই (R7): SmartScreen সতর্ক করে, উপায় README, INSTALL আর রিলিজের পাতায় |

## Part C — খোলা সমস্যা
| Level | সমস্যা | অবস্থা |
|---|---|---|
| CRITICAL | নেই | — |
| HIGH | আসল ল্যাপটপে পরীক্ষা (R1) | মালিক 1.7.0 চালিয়ে বাংলা আর ইংরেজি অনুবাদ দুটোই ঠিক বলেছেন, কোনো ❌ নেই, আর প্রকাশ করতে বলেছেন (ADR-029)। হেডসেট খোলা, sleep আর ফ্যানের শব্দ আলাদা করে জানা নেই |
| MEDIUM | "সার্ভারে" এর ভাঙা এ-কার (T1.44) | ✅ ঠিক, আসল Windows এ ছবি মিলিয়ে দেখা |
| MEDIUM | code signing নেই (R7); Google এর ফ্রি সেবা অনানুষ্ঠানিক (R2); মালিকের ল্যাপটপের ব্লু স্ক্রিনের কারণ অজানা (R38, অ্যাপে কোনো ড্রাইভার নেই) | জানা, গ্রহণ করা |

## Part D — টেস্ট
CI `ba5d433` (run 51755108226): unit ৪৪৮ + ১ skip, mutation ১০১/১০১, সব smoke, exe এর self-test আসল Google দিয়ে, "I eat rice.", নিজে আপডেটের ৫টা ঘটনা,
exe তে FLAC বা ড্রাইভারের কোড নেই। ট্যাগের রান এই সবকিছু আবার চালায়, আর সব সবুজ হলে তবেই রিলিজ বানায়।

## Part E — Sign-off
- ☑ Part A (৬ আংশিক, মালিক জেনে গ্রহণ করেছেন) · ☑ Part B তে CRITICAL নেই · ☑ ভার্সন `pyproject.toml` = `__version__` = 1.7.0 = ট্যাগ
- N/A Keystore, Crashlytics

Signed: মালিকের কথা, ২০২৬-১২-২৫: "এবার সবকিছু মোটামুটি ঠিক আছে তাহলে লিংকটা তৈরি করে দাও আমি সার্ভারে দিয়ে দিই"
