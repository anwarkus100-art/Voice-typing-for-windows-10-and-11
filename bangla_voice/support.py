"""Donations by bKash (ADR-008): the app is fully free; donating is optional and unlocks nothing.

Pure (no Tk or Windows imports). The window itself is in ``donate.py``.
"""

from __future__ import annotations

import re

from . import APP_NAME, APP_NAME_EN

# The owner's bKash number for Send Money, e.g. "01XXXXXXXXX". While it is empty the
# Donate item is hidden from the tray menu. To turn it on, change only this line.
BKASH_NUMBER = ""

MENU_LABEL = "❤ সাপোর্ট করুন (Donate)"
TITLE = "সাপোর্ট করুন"
MESSAGE = f"{APP_NAME} পুরো ফ্রি। ভালো লাগলে bKash এ Send Money করে সাপোর্ট করতে পারেন।"
STEPS = f'bKash অ্যাপ → Send Money → এই নম্বর → টাকার পরিমাণ → Reference এ লিখুন "{APP_NAME_EN}"'
# The Donate card in Settings (owner's choice "ক", T1.26, ADR-019), hidden like the menu item.
CARD_TITLE = f"❤ {APP_NAME}র পাশে থাকুন"
CARD_TEXT = f"{APP_NAME} সবার জন্য ফ্রি। আপনাদের ডোনেশনেই ওয়েবসাইট, ডোমেইন আর নতুন ফিচারের খরচ চলে।"
COPY, COPIED, NOT_COPIED = "কপি", "কপি হয়েছে ✓", "কপি হয়নি"
OPTIONAL = "ডোনেট না করলেও অ্যাপের সব কিছু আগের মতোই চলবে।"  # owner's words (T1.23)

_BD_MOBILE = re.compile(r"01[3-9][0-9]{8}")  # ASCII digits only (\d would also match ০-৯)


def is_valid_bkash_number(number: str) -> bool:
    """An 11-digit Bangladeshi mobile number (bKash works on all operators)."""
    return bool(_BD_MOBILE.fullmatch(number))


def donate_enabled(number: str | None = None) -> bool:
    """Show the Donate option only when a valid number is set."""
    number = BKASH_NUMBER if number is None else number
    return is_valid_bkash_number(number.strip())
