"""Baklipi (বাক্‌লিপি): Bangla voice typing for Windows 10 and 11."""

__version__ = "1.5.0"

# The name users see (owner, 2026-12-10, ADR-010). Internal ids (the %APPDATA%\BanglaVoiceTyping
# folder, the single-instance mutex, the auto-start registry value, the Python package name) keep
# the old name on purpose, so settings and auto-start carry over from earlier versions.
APP_NAME = "বাক্‌লিপি"
APP_NAME_EN = "Baklipi"
# The words people search for go next to the name wherever it is seen (owner, T1.20, ADR-015);
# the name itself stays বাক্‌লিপি.
APP_TAGLINE = "বাংলা ভয়েস টাইপিং"
APP_TAGLINE_EN = "Bangla Voice Typing for Windows"
APP_TITLE = f"{APP_NAME} — {APP_TAGLINE}"
