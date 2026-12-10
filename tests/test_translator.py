"""T1.11: Bangla speech → English text (experimental). No network here: the request is faked."""

import io
import urllib.error
import urllib.parse

import pytest

from bangla_voice import translator


def test_url_is_https_bangla_to_english():
    url = translator.build_url("আমি ভাত খাই")
    assert url.startswith("https://translate.googleapis.com/")
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert query["sl"] == ["bn"] and query["tl"] == ["en"] and query["q"] == ["আমি ভাত খাই"]


def test_answer_is_read_and_sentences_joined():
    body = '[[["I eat rice. ","আমি ভাত খাই। ",null,null,10],["He goes to school.","সে স্কুলে যায়।",null,null,10]],null,"bn"]'
    assert translator.parse_response(body) == "I eat rice. He goes to school."


@pytest.mark.parametrize("body", ["<html>blocked</html>", "{}", "[]", "[null]", '[[[null,"আমি"]]]', '[[["  "]]]'])
def test_odd_answers_are_errors_not_garbage(body):
    with pytest.raises(translator.TranslationError):
        translator.parse_response(body)


def test_network_failure_becomes_translation_error(monkeypatch):
    def fail(*_args, **_kwargs):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(translator.urllib.request, "urlopen", fail)
    with pytest.raises(translator.TranslationError):
        translator.translate_line("আমি ভাত খাই")


def test_request_is_sent_and_answer_returned(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"], seen["timeout"] = request.full_url, timeout
        return io.BytesIO('[[["I eat rice","আমি ভাত খাই"]]]'.encode())

    monkeypatch.setattr(translator.urllib.request, "urlopen", fake_urlopen)
    assert translator.translate_line("আমি ভাত খাই", timeout=3) == "I eat rice"
    assert seen["url"].startswith("https://") and seen["timeout"] == 3


def test_voice_commands_become_punctuation_before_translating():
    # "দাঁড়ি" must become "।", not be translated as the word "beard"; each line is translated alone.
    sent = []

    def fake(line, timeout):
        sent.append(line)
        return {"আমি ভাত খাই।": "I eat rice.", "সে স্কুলে যায়": "He goes to school"}[line]

    out = translator.translate_phrase("আমি ভাত খাই দাঁড়ি নতুন লাইন সে স্কুলে যায়", translate_one=fake)
    assert sent == ["আমি ভাত খাই।", "সে স্কুলে যায়"]
    assert out == "I eat rice.\nHe goes to school"


def test_lines_without_words_are_not_sent():
    def fake(line, timeout):
        raise AssertionError(f"should not translate {line!r}")

    assert translator.translate_phrase("দাঁড়ি", translate_one=fake) == "."
    assert translator.translate_phrase("১২৩", translate_one=fake) == "123"
    assert not translator.needs_translation("। , ?")
    assert translator.needs_translation("ভাত")


def test_leftover_danda_and_bangla_digits_become_english():
    out = translator.translate_phrase("আমার ৩টা বই", translate_one=lambda line, timeout: "I have ৩ books।")
    assert out == "I have 3 books."


@pytest.mark.parametrize(
    ("english", "bangla", "expected"),
    [
        ("i eat rice", "আমি ভাত খাই।", "I eat rice."),  # seen from Google in CI (2026-12-10)
        ("I eat rice.", "আমি ভাত খাই।", "I eat rice."),  # already fine: unchanged
        ("how are you", "কেমন আছো?", "How are you?"),
        ("wow! i won", "বাহ! আমি জিতেছি!", "Wow! I won!"),
        ("i'm home", "আমি বাড়িতে", "I'm home"),  # no end mark in the Bangla: none added
        ("yesterday i ate rice", "গতকাল আমি ভাত খেয়েছি", "Yesterday I ate rice"),  # "I" mid-sentence
        ("see notes, i.e. page two", "নোট দেখুন", "See notes, i.e. page two"),
    ],
)
def test_google_output_is_tidied_without_rewording(english, bangla, expected):
    assert translator.polish(english, bangla) == expected


def test_polish_is_applied_to_each_line():
    out = translator.translate_phrase("আমি ভাত খাই দাঁড়ি", translate_one=lambda line, timeout: "i eat rice")
    assert out == "I eat rice."


def test_new_sentence_inside_a_line_gets_a_capital():
    assert translator.polish("i eat rice. he goes to school", "") == "I eat rice. He goes to school"
    assert translator.polish("the U.S. army", "") == "The U.S. army"
