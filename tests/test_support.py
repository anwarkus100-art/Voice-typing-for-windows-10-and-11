"""ADR-008: the Donate option shows only with a valid bKash number."""

from bangla_voice import support


def test_number_validation():
    for good in ("01712345678", "01312345678", "01912345678"):
        assert support.is_valid_bkash_number(good)
    bad_numbers = ("", "0171234567", "017123456789", "01212345678", "+8801712345678", "01712-345678")
    for bad in (*bad_numbers, "০১৭১২৩৪৫৬৭৮", "017১২৩৪৫৬৭৮"):  # Bangla digits are not accepted either
        assert not support.is_valid_bkash_number(bad), bad


def test_donate_hidden_until_owner_sets_a_number():
    assert not support.donate_enabled("")
    assert support.donate_enabled(" 01712345678 ")


def test_configured_number_is_valid_or_empty():
    # A typo in BKASH_NUMBER must not ship: either still empty (hidden) or a real mobile number.
    assert support.BKASH_NUMBER == "" or support.is_valid_bkash_number(support.BKASH_NUMBER)


def test_donating_is_described_as_optional():
    assert "ফ্রি" in support.MESSAGE
    assert "আগের মতোই" in support.OPTIONAL
    # Owner (T1.23): "দান পরিবর্তন করে ডোনেট বসাও"
    assert support.OPTIONAL == "ডোনেট না করলেও অ্যাপের সব কিছু আগের মতোই চলবে।"


def test_donate_card_says_what_the_owner_chose():
    # Owner's choice "ক" (2026-12-16, ADR-019): honest, no "server" (the app has none).
    assert support.CARD_TITLE == "❤ বাক্‌লিপির পাশে থাকুন"
    assert "ওয়েবসাইট, ডোমেইন আর নতুন ফিচারের খরচ" in support.CARD_TEXT and "সার্ভার" not in support.CARD_TEXT
