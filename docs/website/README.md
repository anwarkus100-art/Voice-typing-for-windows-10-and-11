# ওয়েবসাইটে (arsolutionbd.com) কী তুলবেন

## প্রথমবার (1.7.0)
1. GitHub এ **Release 1.7.0**: [এই লিংকটা](https://github.com/anwarkus100-art/Voice-typing-for-windows-10-and-11/releases/new?tag=v1.7.0&target=ccr-66e784ce-yc8ypn&title=Baklipi%201.7.0) খুলে **Publish release** চাপুন (Claude এর এই সেশন ট্যাগ পাঠাতে পারে না)।
   GitHub নিজে সব পরীক্ষা চালিয়ে ~১৫ মিনিটে `Baklipi.exe` আর `update.json` রিলিজে যোগ করে।
   তারপর [`WEBSITE-AI.md`](WEBSITE-AI.md) এর লেখাটা ওয়েবসাইটের AI কে দিন; নিচের ২ আর ৩ সেখানেই লেখা আছে।
2. ওয়েবসাইটের ডাউনলোড বোতামে এই লিংক দিন। এটা সবসময় সবচেয়ে নতুন ভার্সন নামায়, আর কখনো বদলাতে হয় না:
   `https://github.com/anwarkus100-art/voice-typing-for-windows-10-and-11/releases/latest/download/Baklipi.exe`
   exe ফাইলটা সরাসরি ওয়েবসাইটে তোলার দরকার নেই: ~২৮ MB করে নামলে ফ্রি হোস্টিং এর সীমা শেষ হতে পারে।
3. রিলিজের সাথে পাওয়া **`update.json`** ফাইলটা ওয়েবসাইটের `baklipi` ফোল্ডারে তুলুন, যাতে এই ঠিকানা খোলে:
   `https://arsolutionbd.com/baklipi/update.json`

## এবার: 1.8.0
1. ল্যাপটপে পরীক্ষা (`docs/TEST-PLAN.md` A105–A111, দরকারি: A106, A109)।
2. [এই লিংকটা](https://github.com/anwarkus100-art/Voice-typing-for-windows-10-and-11/releases/new?tag=v1.8.0&target=ccr-66e784ce-yc8ypn&title=Baklipi%201.8.0) খুলে **Publish release**; ~১৫ মিনিট অপেক্ষা।
3. **শেষে** [`WEBSITE-AI.md`](WEBSITE-AI.md) এর "1.8.0 এর জন্য" লেখাটা ওয়েবসাইটের AI কে দিন।

## প্রতিটা নতুন ভার্সনে
1. নতুন ভার্সন ল্যাপটপে পরীক্ষা → Release।
2. **শেষে** ওই রিলিজের `update.json` ওয়েবসাইটে আগেরটার জায়গায় তুলুন। এটা তোলার পর থেকে সবার অ্যাপ এক দিনের মধ্যে নিজে আপডেট হবে।

`update.json` হাতে বদলাবেন না: এর ভেতরে exe ফাইলের "আঙুলের ছাপ" (SHA-256) আছে, না মিললে অ্যাপ আপডেট বসাবে না।
কোনো ভার্সনে সমস্যা দেখলে আগের `update.json` টা ফিরিয়ে দিন: যারা তখনো আপডেট হয়নি তারা আর হবে না।

**নিরাপত্তা:** GitHub অ্যাকাউন্টে দুই ধাপের লগইন (2FA) চালু রাখুন। অ্যাকাউন্টটা কেউ নিলে সে সবার কম্পিউটারে নিজের প্রোগ্রাম পাঠানোর চেষ্টা করতে পারে।
