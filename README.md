# বাক্‌লিপি (Baklipi) — বাংলা ভয়েস টাইপিং, Windows 10 & 11

Windows এর নিজের ভয়েস টাইপিং (`Win + H`) বাংলা বোঝে না। এই ছোট অ্যাপটি সেই কাজ করে।
**Ctrl + Alt** চাপুন, বাংলায় বলুন, আর লেখা সরাসরি যেকোনো অ্যাপে বসে যাবে:
Word, Chrome, Facebook, WhatsApp, Notepad, Excel…

Recognition uses Google's free speech service (the same engine family as Gboard voice typing),
so an internet connection is required.

**প্রাইভেসি:**
- আপনি যখন বলেন, শুধু তখনই কণ্ঠ এনক্রিপ্ট করা সংযোগে (HTTPS) Google এ যায়, লেখায় রূপান্তরের জন্য।
- মাইক শুধু প্যানেল খোলা থাকার সময় চালু থাকে।
- অ্যাপ আপনার কণ্ঠ বা বলা লেখা কোথাও সেভ করে না, লগেও রাখে না।

## ডাউনলোড (Download)

> ধাপে ধাপে পুরো নির্দেশনা (ডাউনলোড, ইন্সটল, মাইকের অনুমতি, আপডেট, মুছে ফেলা): **[`docs/INSTALL.md`](docs/INSTALL.md)**

**সহজ উপায়: তৈরি `.exe`**

1. GitHub এ রিপোজিটরির **Releases** পাতা খুলুন (ডান পাশে "Releases")।
2. সবচেয়ে নতুন ভার্সন থেকে **`Baklipi.exe`** ডাউনলোড করুন।
3. ফাইলটা একটা স্থায়ী ফোল্ডারে রাখুন (যেমন `Documents\Baklipi`), তারপর ডাবল-ক্লিক করুন।

> Release এখনো না থাকলে: রিপোজিটরির **Actions** ট্যাব → সবুজ ✓ দেওয়া সর্বশেষ
> "Test and build Windows exe" রান → নিচে **Artifacts** → `Baklipi-windows`।
> একটা zip নামবে, তার ভেতরে `dist` ফোল্ডারে exe আছে। এর জন্য GitHub এ লগইন থাকতে হবে।

**Windows SmartScreen সতর্কতা:** অ্যাপটা code-signed না, তাই প্রথমবার Windows
"Windows protected your PC" দেখাতে পারে। **More info → Run anyway** চাপুন।

প্রথমবার চালালে:
- অ্যাপটা টাস্কবারের ডান কোণে (system tray) একটা সবুজ মাইক আইকন হিসেবে বসে থাকবে।
- Windows চালু হলে নিজে চালু হবে। এটা tray মেনু থেকে বন্ধ করা যায়।

## ব্যবহার (How to use)

1. যেখানে লিখতে চান সেখানে ক্লিক করুন।
2. **Ctrl + Alt** একসাথে চাপুন (চেপে ধরা বা একবার চাপা, দুটোই চলবে)। স্ক্রিনের নিচে ডান কোণে ছোট প্যানেল আসবে।
   প্যানেলটা মাউসে ধরে যেকোনো জায়গায় টেনে রাখা যায়; পরের বার সেখানেই আসবে।
3. বাংলায় বলুন। সাথে সাথে বা ২–৩ সেকেন্ড পরে শুরু করলেও চলবে (৮ সেকেন্ড পর্যন্ত অপেক্ষা করে)।
4. প্রতিবার **১ সেকেন্ড থামলে** সেই অংশটা লেখা হয়ে যায়। আপনি বলতে থাকুন।
5. **৪ সেকেন্ড চুপ** থাকলে নিজে থেকে বন্ধ হয়।
   - আগে শেষ করতে: **Enter** চাপুন (বা আবার Ctrl + Alt, বা প্যানেলের মাইকে ক্লিক)।
   - বাতিল করতে: **Esc** (বা প্যানেলের ✕)।

ভয়েস টাইপিং চলার সময় Enter অ্যাপে যায় না, শুধু ভয়েস টাইপিং শেষ করে। তাই WhatsApp এ
ভুল করে অর্ধেক মেসেজ চলে যায় না। মেসেজ পাঠাতে লেখা শেষ হওয়ার পর আবার Enter চাপুন।

| বলুন | লেখা হবে |
|---|---|
| দাঁড়ি / পূর্ণচ্ছেদ | । |
| কমা | , |
| প্রশ্নবোধক / প্রশ্ন চিহ্ন | ? |
| বিস্ময়সূচক | ! |
| কোলন / সেমিকোলন | : / ; |
| হাইফেন / ড্যাশ | - |
| নতুন লাইন | নতুন লাইন |
| নতুন অনুচ্ছেদ / নতুন প্যারা | ফাঁকা লাইনসহ নতুন অনুচ্ছেদ |

**Tray মেনু** (মাইক আইকনে ডান-ক্লিক):
- ভাষা: বাংলা (বাংলাদেশ) [ডিফল্ট], বাংলা (ভারত), English
- লেখার পদ্ধতি
- সংখ্যা বাংলা অঙ্কে লেখা (25 → ২৫)
- Windows এর সাথে চালু
- প্যানেল আগের জায়গায় ফেরাও (নিচে ডান কোণে)
- সাহায্য
- ❤ সাপোর্ট করুন (Donate): অ্যাপ পুরো ফ্রি; ভালো লাগলে bKash এ সাপোর্ট করা যায় (নম্বর বসানোর পর দেখা যাবে)
- বন্ধ করুন

### সময় বদলানো (ঐচ্ছিক)

`%APPDATA%\BanglaVoiceTyping\settings.json` ফাইলে (নাম বদলালেও ফোল্ডারের নাম আগেরটাই, যাতে পুরনো সেটিংস থাকে):

| key | ডিফল্ট | মানে |
|---|---|---|
| `pause_seconds` | `1.0` | কতক্ষণ থামলে বলা অংশটা লেখা হবে (০.৫–৩) |
| `silence_timeout` | `4.0` | শেষ কথার পর কতক্ষণ চুপ থাকলে বন্ধ হবে (২–১৫) |
| `initial_timeout` | `8.0` | শুরুতে প্রথম কথার জন্য কতক্ষণ অপেক্ষা করবে (৩–৩০) |

বদলানোর পর অ্যাপটা বন্ধ করে আবার চালু করুন।

## সমস্যা হলে (Troubleshooting)

- **"মাইক নেই"** (মাইক্রোফোন পাওয়া যায়নি): Settings → Privacy & security → Microphone → *Let desktop apps access
  your microphone* চালু করুন। আর ঠিক মাইকটা default input কিনা দেখুন।
- **"নেট নেই"** (ইন্টারনেট সংযোগ নেই): ইন্টারনেট চেক করুন। Google এর ফ্রি সার্ভিস মাঝে মাঝে সীমা দেয়, একটু পরে আবার চেষ্টা করুন।
- **কিছু অ্যাপে লেখা বসে না**: যে অ্যাপ *Run as administrator* দিয়ে চলছে, তাতে লিখতে হলে এই অ্যাপটাও administrator হিসেবে চালাতে হবে।
- **কোনো অ্যাপে পেস্ট কাজ করে না**: tray মেনু → লেখার পদ্ধতি → **টাইপ**। সাবধান: টাইপ মোডে "নতুন লাইন" বললে Enter চাপা হয়, তাই WhatsApp এ মেসেজ চলে যায়।
- **কথা শুরুর আগেই বন্ধ হয়ে যায়, বা থামার পরও শুনতে থাকে**: উপরের `settings.json` এ সময়গুলো বদলান। অনেক শব্দ আছে এমন জায়গায় হেডসেট মাইক ব্যবহার করুন।
- **লগ ফাইল**: `%APPDATA%\BanglaVoiceTyping\app.log`। সমস্যা জানাতে এটা পাঠান।

## Developers

```bat
pip install -r requirements-dev.txt
python -m pytest -q tests          :: unit tests (also run on Linux)
python tools\windows_smoke_test.py :: Windows API smoke test
python -m bangla_voice             :: run from source
build_exe.bat                      :: build dist\Baklipi.exe
```

Every push runs CI on Windows. CI runs the tests, the smoke test, a speech-recognition self-test
of the built exe, and a startup check, then uploads the exe. Pushing a tag like `v1.2.0` also
attaches the exe to a GitHub Release. See `CLAUDE.md` for the code layout and `PLAN.md` for the
roadmap.
