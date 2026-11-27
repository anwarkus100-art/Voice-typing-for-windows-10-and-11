# Bangla Voice Typing for Windows 10 & 11 — বাংলা ভয়েস টাইপিং

Speak Bangla (or English) and the text is typed into **any** Windows app:
Word, Notepad, Chrome, Facebook, WhatsApp Desktop, Excel and others.

মাইক্রোফোনে বাংলায় কথা বলুন, লেখা সরাসরি যেকোনো অ্যাপে টাইপ হয়ে যাবে।

## Features

- 🎤 Bangla speech recognition (বাংলাদেশ `bn-BD` / ভারত `bn-IN`) plus English
- ⌨️ Global hotkey **Ctrl + Shift + B** starts/stops listening from any app
- 🪟 Small always-on-top window; the mic button types into the app you were using
- ✍️ Spoken punctuation: দাঁড়ি → `।`, কমা → `,`, প্রশ্নবোধক → `?`, বিস্ময়সূচক → `!`, নতুন লাইন, নতুন অনুচ্ছেদ
- 🔢 Optional Bangla digits (25 → ২৫)
- Two insert modes: **Paste** (default, most reliable for যুক্তাক্ষর) or **Type** (for apps that block pasting)
- Settings are saved to `%APPDATA%\BanglaVoiceTyping\settings.json`

> Needs an internet connection: recognition uses Google's free web speech service.

## Install & run (with Python)

1. Install **Python 3.9+** from <https://www.python.org/downloads/> and tick **“Add python.exe to PATH”**.
2. Download this repository (Code → Download ZIP) and unzip it.
3. Double-click **`install.bat`**.
4. Double-click **`start.bat`**.

Or from a terminal:

```bat
pip install -r requirements.txt
python -m bangla_voice
```

## Build a standalone .exe

Double-click **`build_exe.bat`**. The result is `dist\BanglaVoiceTyping.exe`, which runs on any
Windows 10/11 PC without Python. Every push to GitHub also builds it automatically
(Actions tab → latest run → *BanglaVoiceTyping-windows* artifact).

## How to use — ব্যবহারের নিয়ম

1. Click where you want to write (Word, browser and so on).
2. Press **Ctrl + Shift + B** or click **🎤 বলা শুরু করুন**.
3. Speak clearly. Each phrase is typed when you pause.
4. Press **Ctrl + Shift + B** again (or **⏹ থামান**) to stop.

| বলুন (Say) | লেখা হবে |
|---|---|
| দাঁড়ি / পূর্ণচ্ছেদ | । |
| কমা | , |
| প্রশ্নবোধক / প্রশ্ন চিহ্ন | ? |
| বিস্ময়সূচক | ! |
| কোলন / সেমিকোলন | : / ; |
| হাইফেন / ড্যাশ | - |
| নতুন লাইন | line break |
| নতুন অনুচ্ছেদ / নতুন প্যারা | blank line |

English mode supports *comma, full stop, period, question mark, exclamation mark, colon,
semicolon, new line, new paragraph*.

## Troubleshooting

- **“মাইক্রোফোন পাওয়া যায়নি”**: Settings → Privacy & security → Microphone → allow
  *desktop apps* to access the microphone, and check the default input device.
- **Nothing is typed in some programs**: apps running *as administrator* only accept input
  from programs that also run as administrator. Run this app as administrator too.
- **Text pastes wrong or not at all in one app**: switch *লেখার পদ্ধতি* to **টাইপ**.
- **Bangla letters show as boxes**: use a Bangla font in the target app (Nirmala UI is built into Windows).
- **PyAudio install fails**: use Python 3.9–3.13 64-bit, which has ready-made PyAudio wheels.
- **Want to change the hotkey?** Edit `"hotkey"` in `%APPDATA%\BanglaVoiceTyping\settings.json`
  (e.g. `"ctrl+alt+v"`) and restart the app.

## Development

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests
```

Code layout:

- `bangla_voice/text_processing.py`: voice commands, spacing and digit conversion (pure, tested)
- `bangla_voice/engine.py`: microphone capture and recognition in background threads
- `bangla_voice/inserter.py`: types or pastes into the focused window
- `bangla_voice/app.py`: Tkinter window, hotkey and settings
