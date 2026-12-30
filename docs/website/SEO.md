# Google এ খুঁজলে যেন বাক্‌লিপি আসে (T1.49)

**অবস্থা (২০২৬-১২-৩০):** মালিক দেখেছেন, Google এ "Baklipi" লিখলে আমাদের পাতা আসে, কিন্তু "Bengali voice typing in Windows" লিখলে আসে না।
মানে Google পাতাটা চেনে; কোন কোন কথার জন্য দেখাতে হবে সেটা এখনো ভালো বোঝে না, আর পাতাটা নতুন।

**পাতা পড়ে যা পাওয়া গেছে** (`https://arsolutionbd.com/baklipi/`, ২০২৬-১২-৩০):
| মানুষ যা লিখে খোঁজে | পাতায় কতবার আছে |
|---|---|
| Bengali | ০ |
| উইন্ডোজ, কম্পিউটার, ল্যাপটপ | ০ |
| বাক্‌লিপি (বাংলায় নাম) | ০ (শুধু লুকানো তথ্যে) |
| voice typing / ভয়েস টাইপিং | ২ বার করে, বড় শিরোনামে (H1) নেই |

আর বাংলা ও ইংরেজি একই ঠিকানায়। Google বলে, প্রতিটা ভাষার আলাদা ঠিকানা দিতে আর দুই ভাষা পাশাপাশি না রাখতে
([Google এর নিয়ম](https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites))।

**বাংলাদেশে মানুষ আসলে যা লিখে খোঁজে** (Google এর নিজের সাজেশন, ২০২৬-১২-৩০): `bangla voice typing for pc`, `bangla voice typing software for pc free download`,
`bangla voice typing in windows 11` / `windows 10`, `bangla voice typing for windows`, `laptop bangla voice typing`, `bangla voice typing app for pc`, `কম্পিউটারে বাংলা ভয়েস টাইপিং`।
"PC" আর "কম্পিউটারে" কথাটা "Windows" এর চেয়ে বেশি চলে; "Bengali … Windows" লিখলে কোনো সাজেশনই আসে না, তাই "Bangla" আর "PC" আগে।

## ১) ওয়েবসাইটের কাজ: ✅ তৈরি, প্রকাশ বাকি (২০২৬-১২-৩০)
মালিক কাজটা Claude কে দিয়েছেন ("ওয়েবসাইটে তুলে দাও")। দুই পাতাই ওয়েবসাইটের রিপোর `claude/baklipi-search-1.8.0` ব্রাঞ্চে তৈরি আর পরীক্ষা করা; 1.8.0 প্রকাশের পরে
ভার্সন নম্বর আর `update.json` বসিয়ে একসাথে সাইটে যাবে। তাই নিচের লেখাটা আর কাউকে দিতে হবে না, শুধু নোট হিসেবে থাকল। পাতার লেখা নিচের থেকে একটু আলাদা:
নাম সবখানে ইংরেজিতে "Baklipi" (ওয়েবসাইটের নিয়ম), আর "কীভাবে করব" প্রশ্নের বদলে সেই অংশের শিরোনাম "উইন্ডোজে যেভাবে বাংলায় বলে লিখবেন"।

```text
কাজ: Google এ "bangla voice typing for pc", "bangla voice typing in windows 11", "bengali voice typing for windows" বা "কম্পিউটারে বাংলা ভয়েস টাইপিং" লিখে খুঁজলে যেন আমাদের Baklipi পাতা পাওয়া যায়।

নিয়ম:
- ডিজাইন, রঙ, ডাউনলোডের লিংক, ভার্সন নম্বর আর baklipi/update.json বদলাবে না। পুরনো কোনো ঠিকানা বদলাবে না।
- নিচের লেখা হুবহু বসাও। একই শব্দ বারবার গুঁজে দেবে না, লুকানো লেখা দেবে না, নকল রিভিউ বা রেটিং দেবে না।

১) এখনকার পাতা: https://arsolutionbd.com/baklipi/ (এখানে শুধু বাংলা থাকবে, ইংরেজি অংশগুলো ২ নম্বরের নতুন পাতায় যাবে)
Title: কম্পিউটারে বাংলা ভয়েস টাইপিং অ্যাপ (Windows 10, 11) ফ্রি | Baklipi
Meta description: উইন্ডোজ কম্পিউটার (PC) আর ল্যাপটপে বাংলা ভয়েস টাইপিং। Ctrl + Alt চেপে বাংলায় বলুন, লেখা বসে যাবে Word, Chrome, Facebook, WhatsApp-এ। ফ্রি ডাউনলোড।
বড় শিরোনাম (H1): কম্পিউটারে বাংলা ভয়েস টাইপিং
তার নিচে (H1 নয়, ছোট করে): বাংলায় বলুন, লেখা বসে যাবে
তার নিচে এই অনুচ্ছেদ: বাক্‌লিপি (Baklipi) উইন্ডোজ কম্পিউটার আর ল্যাপটপের জন্য ফ্রি বাংলা ভয়েস টাইপিং সফটওয়্যার। Windows-এর নিজের ভয়েস টাইপিং (Win + H) বাংলা বোঝে না, বাক্‌লিপি সেই কাজটা করে।
"সাধারণ প্রশ্ন" অংশের শুরুতে এই দুটো যোগ করো (পাতার FAQPage structured data-তেও):
প্রশ্ন: কম্পিউটারে (Windows 10 বা 11) বাংলা ভয়েস টাইপিং কীভাবে করব?
উত্তর: Baklipi.exe নামিয়ে চালু করুন। যেখানে লিখতে চান সেখানে ক্লিক করে Ctrl + Alt চাপুন, "শুনছি…" দেখালে বাংলায় বলুন। একটু থামলেই লেখা বসে যাবে।
প্রশ্ন: Win + H দিয়ে বাংলায় লেখা যায় না কেন?
উত্তর: Windows-এর নিজের ভয়েস টাইপিংয়ের ভাষার তালিকায় বাংলা নেই। তাই আলাদা একটা অ্যাপ লাগে।

২) নতুন ইংরেজি পাতা: https://arsolutionbd.com/en/baklipi/
- এখনকার পাতার মতোই দেখতে, কিন্তু শুধু ইংরেজি লেখা (এখনকার পাতার ইংরেজি অংশগুলো), <html lang="en">, canonical নিজের ঠিকানা।
Title: Bangla Voice Typing App for PC, Windows 11 & 10: Free Download | Baklipi
Meta description: Free Bangla (Bengali) voice typing software for Windows PCs and laptops. Press Ctrl + Alt, speak Bangla, and the text appears in Word, Chrome, Facebook and WhatsApp.
H1: Bangla (Bengali) voice typing for Windows PC
Under it (not a heading): Speak Bangla, and it types
Then this paragraph: Baklipi is free Bangla (Bengali) voice typing software for Windows PCs and laptops. The voice typing built into Windows (Win + H) does not support Bangla, so Baklipi does that job.
First two questions in "Common questions" (also in the FAQPage structured data):
Q: How do I use Bangla voice typing in Windows 11 or 10?
A: Download Baklipi.exe and open it. Click where you want to write, press Ctrl + Alt, and speak Bangla when you see "শুনছি…" (listening). Pause, and the text appears.
Q: Why can't I type Bangla with Win + H?
A: Bangla is not in the list of languages of Windows' own voice typing, so you need a separate app.
- দুই পাতাতেই hreflang দাও: bn → /baklipi/ , en → /en/baklipi/ , x-default → /en/baklipi/
- দুই পাতার উপরের "English / বাংলা" বোতাম একে অন্যের পাতায় নিয়ে যাবে (সাধারণ <a href> লিংক)।

৩) হোমপেজ আর ফুটারে যে লিংকগুলো /baklipi/ এ যায়, সেগুলোর লেখায় শুধু "Baklipi" নয়, এটা দাও:
বাংলায়: Baklipi: কম্পিউটারে বাংলা ভয়েস টাইপিং
ইংরেজিতে: Baklipi: Bangla voice typing for PC

৪) sitemap.xml এ https://arsolutionbd.com/en/baklipi/ যোগ করো, আর /baklipi/ এর lastmod আজকের তারিখ করো।

৫) প্রকাশের পরে দেখে আমাকে জানাও: দুটো পাতাই খোলে, দুটোতেই একটা করে H1 আছে, ডাউনলোড বোতাম কাজ করে, আর https://arsolutionbd.com/baklipi/update.json আগের মতোই আছে।
```

## ২) তারপর মালিকের কাজ
1. **Google কে জানানো:** [Search Console](https://search.google.com/search-console) → উপরের ঘরে `https://arsolutionbd.com/baklipi/` → **Request indexing**।
   তারপর একই কাজ `https://arsolutionbd.com/en/baklipi/` দিয়ে। **Sitemaps** এ `sitemap.xml` একবার জমা দেওয়া।
2. **GitHub পাতার পরিচয়:** রিপোর পাতা → ডানে **About** এর পাশে ⚙ →
   - Description: `Free Bangla (Bengali) voice typing for PC (Windows 10 and 11). Press Ctrl + Alt, speak Bangla, and the text appears in almost any app. বাংলা ভয়েস টাইপিং`
   - Website: `https://arsolutionbd.com/baklipi/`
   - Topics: `bangla` `bengali` `voice-typing` `speech-to-text` `dictation` `windows`
3. **ছোট ভিডিও (১ মিনিট) YouTube এ:** Ctrl + Alt চেপে Word এ বাংলায় বলে দেখানো।
   নাম: `কম্পিউটারে বাংলা ভয়েস টাইপিং (ফ্রি) | Bangla Voice Typing for PC, Windows 11 & 10 | Baklipi`। বর্ণনার প্রথম লাইনে পাতার লিংক।
4. **অন্যের পাতায় লিংক:** Facebook পোস্ট, টেক গ্রুপ, পরিচিত ব্লগ। আসল মানুষ আসল কথা লিখলে তবেই। টাকা দিয়ে লিংক বা নকল রিভিউ কখনো নয়: Google শাস্তি দেয়।
5. **Microsoft Store (T1.42):** খোঁজার ফলে Store এর অ্যাপগুলো উপরের দিকে আসে।

## ৩) ফল দেখা
বদলের ফল আসতে সাধারণত কয়েক সপ্তাহ, কখনো কয়েক মাস লাগে ([Google এর গাইড](https://developers.google.com/search/docs/fundamentals/seo-starter-guide))।
Search Console → **Performance**: মানুষ কী লিখে খুঁজে আমাদের দেখেছে, আর গড়ে কত নম্বরে। ৩–৪ সপ্তাহ পরে মালিক ওই তালিকার ছবি দিলে তখন ঠিক হবে
পরের কাজ: "কম্পিউটারে বাংলায় কথা বলে লেখার উপায়" নামে একটা গাইড পাতা লাগবে কিনা। কত নম্বরে আসবে সেটার নিশ্চয়তা কেউ দিতে পারে না।
