# ENGINEERING PROTOCOL — A&R Solution BD
> প্রতিটি অ্যাপ/সফটওয়্যার প্রজেক্টের রুটে এই ফাইল রাখুন। প্রতিটি রিলিজের আগে চেকলিস্ট পূরণ করুন।
> Reference: ISO/IEC/IEEE 12207 (Lifecycle), 29148 (Requirements), 29119 (Testing), ISO/IEC 25010 (Quality), OWASP Top 10 / MASVS (Security)

Project: ____________  Version: ______  Date: ______  Reviewed by: ______

---

## PART A — SDLC (প্রতিটি ফিচারে এই ক্রম মানতে হবে)

| # | ধাপ | আউটপুট (প্রমাণ) | ✔ |
|---|-----|----------------|---|
| 1 | Research — বাজার, প্রতিযোগী, Play Policy, লাইব্রেরি | research notes | ☐ |
| 2 | Plan — requirements, scope, কী থাকবে/থাকবে না | SRS / feature list | ☐ |
| 3 | Design — architecture, DB schema, API, UI | diagram + schema | ☐ |
| 4 | Risk Analysis — কী ভুল হতে পারে, mitigation | risk table | ☐ |
| 5 | Execute — কোড (Git-এ, ছোট commit) | code + commits | ☐ |
| 6 | Test & Review — unit, integration, device, security | test report | ☐ |
| 7 | Deliver — build, release notes, monitoring চালু | signed AAB + notes | ☐ |

**নিয়ম:** কোনো ধাপ বাদ দিলে কারণ লিখে রাখতে হবে।

---

## PART B — ১০ পয়েন্ট রিলিজ অডিট

### 1. Data Storage
- ☐ ডেটা কোথায় থাকে লেখা আছে (local SQLite/Room/Drift, SharedPreferences, cloud)
- ☐ সংবেদনশীল ডেটা encrypted at rest (SQLCipher / EncryptedSharedPreferences / Android Keystore)
- ☐ সব নেটওয়ার্ক কল HTTPS (in transit), `usesCleartextTraffic="false"`
- ☐ `android:allowBackup` সিদ্ধান্ত নেওয়া হয়েছে (sensitive হলে false বা backup rules)

### 2. Authentication & Authorization
- ☐ Authentication (কে ইউজার) ও Authorization (কী করতে পারবে) আলাদা লেয়ারে
- ☐ পাসওয়ার্ড কখনো plain text নয় — bcrypt/Argon2 (বা Firebase Auth এর মতো managed auth)
- ☐ Token secure storage-এ, expiry + refresh আছে
- ☐ Authorization চেক **সার্ভারে** (Firebase Security Rules / backend), শুধু অ্যাপে নয়

### 3. API Keys & Secrets
- ☐ কোনো secret key APK/frontend/GitHub-এ নেই (APK decompile করা যায়)
- ☐ `.env`, `key.properties`, `google-services.json`(প্রয়োজনে), keystore → `.gitignore`-এ
- ☐ Payment/premium code verification সার্ভারে, ক্লায়েন্টে নয়
- ☐ Public key (যেমন Firebase API key) থাকলে restriction সেট করা (package name + SHA-1)
- ☐ যাচাই: `git log -p | grep -i "key\|secret\|password"` ও MobSF স্ক্যান

### 4. Security Testing (OWASP)
- ☐ SQL Injection — সব query parameterized (`?` placeholder), string concat নয়
- ☐ XSS — WebView/ওয়েবে ইউজার ইনপুট escape, WebView-এ JS শুধু দরকার হলে
- ☐ CSRF — ওয়েব ফর্মে CSRF token / SameSite cookie
- ☐ Input validation (length, type, range) — client ও server দুই জায়গায়
- ☐ ProGuard/R8 obfuscation চালু
- ☐ MobSF দিয়ে APK স্ক্যান, High issue = 0
- OWASP Mobile Top 10 চেক: Improper Credential Usage, Insecure Auth, Insufficient Input Validation, Insecure Communication, Inadequate Privacy Controls, Insecure Data Storage, Insufficient Cryptography, Security Misconfiguration, Supply Chain (dependencies), Insufficient Binary Protection

### 5. Scalability (backend থাকলে)
- ☐ ১০,০০০ ইউজারে কী হবে লেখা আছে (DB limit, connection pool, free-tier quota)
- ☐ DB index আছে যেসব field দিয়ে search/filter হয়
- ☐ Pagination (সব ডেটা একসাথে লোড নয়)
- ☐ Rate limiting API-তে
- অফলাইন অ্যাপ হলে: বড় ফাইল/ডেটায় memory ও speed পরীক্ষা

### 6. Stress Testing & Performance
- ☐ Backend load test (k6 / JMeter) — breaking point লিখে রাখা: ____ users
- ☐ App startup time < 2s (cold start) — measured: ____
- ☐ ANR ও memory leak চেক (Android Profiler / LeakCanary)
- ☐ কম RAM-এর ফোনে (২-৩GB) টেস্ট
- ☐ Play Console Pre-launch Report / Firebase Test Lab পাস

### 7. Error Monitoring
- ☐ Firebase Crashlytics (বা Sentry) যুক্ত
- ☐ Non-fatal error log হয়, ইউজারের ব্যক্তিগত ডেটা log-এ যায় না
- ☐ Release build-এ `print`/debug log বন্ধ
- ☐ Crash alert ইমেইলে আসে
- লক্ষ্য: crash-free users ≥ 99.5%, ANR rate < 0.47%, crash rate < 1.09% (Play bad-behavior threshold)

### 8. Backup & Disaster Recovery
- ☐ Automatic backup চালু (cloud DB) / ইউজারের জন্য export-import (local DB)
- ☐ Restore একবার বাস্তবে পরীক্ষা করা হয়েছে
- ☐ RPO (কত সময়ের ডেটা হারানো চলবে): ____  RTO (কত সময়ে চালু হবে): ____
- ☐ DB migration-এ পুরনো ডেটা নষ্ট হয় না (migration test)

### 9. System Design, Database & Networking
- ☐ Architecture diagram আছে (UI → ViewModel/State → Repository → DB/API)
- ☐ DB schema ডকুমেন্টেড (table, field, relation, index)
- ☐ API list ডকুমেন্টেড (endpoint, method, auth, request/response)
- ☐ লেয়ার আলাদা — UI-তে সরাসরি DB/API কল নয়
- ☐ Offline/network-fail অবস্থায় অ্যাপ crash করে না, timeout + retry আছে

### 10. Google Play Policy
- ☐ Latest target API level
- ☐ শুধু প্রয়োজনীয় permission (প্রতিটির কারণ লেখা)
- ☐ Location: one-time precise এর জন্য location button; geofencing-এ foreground service নয় (Geofence API)
- ☐ READ_CALL_LOG দিয়ে phone verification নয় (SMS Retriever / Digital Credentials API)
- ☐ READ_CONTACTS শুধু Contact Picker না চললে + Console declaration
- ☐ Privacy Policy URL + Data Safety ফর্ম সঠিক
- ☐ Google-এর সর্বশেষ policy timeline চেক করা হয়েছে (তারিখ: ____)

---

## PART C — Priority নিয়ম (ফিক্স করার ক্রম)

| Level | উদাহরণ | কখন ঠিক করতে হবে |
|-------|--------|----------------|
| **CRITICAL** | Secret key ফাঁস, plain-text password, server-side auth নেই, ডেটা হারানোর ঝুঁকি, Play policy লঙ্ঘন | রিলিজ বন্ধ — আগে ঠিক |
| **HIGH** | Crash monitoring নেই, backup নেই, SQL injection সম্ভাবনা, encryption নেই | রিলিজের আগে |
| **MEDIUM** | Performance ধীর, pagination নেই, ডকুমেন্টেশন অসম্পূর্ণ | পরের আপডেটে |

---

## PART D — Testing Levels (ISO/IEC/IEEE 29119)

1. Unit test — প্রতিটি logic/function (`flutter test` / `./gradlew test`)
2. Integration test — DB + repository + API একসাথে
3. System test — পুরো অ্যাপ আসল ডিভাইসে
4. Acceptance test — আসল ইউজার (Play Closed Testing — ১২+ tester, ১৪ দিন, নতুন personal account হলে)
5. Regression test — প্রতিটি আপডেটে পুরনো ফিচার আবার টেস্ট
6. Security test — MobSF + manual OWASP চেক
7. Performance/Stress test — Profiler, k6/JMeter

---

## PART E — Release Sign-off

- ☐ Part A সব ধাপ সম্পন্ন
- ☐ Part B-তে কোনো CRITICAL/HIGH খোলা নেই
- ☐ Signed AAB, versionCode বাড়ানো হয়েছে
- ☐ Keystore নিরাপদ ব্যাকআপে (হারালে আপডেট দেওয়া যাবে না)
- ☐ Crashlytics dashboard চালু

Signed: ________________  Date: ________
