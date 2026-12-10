"""Typist: texts are typed in order; nothing from a cancelled session is typed (Esc)."""

import threading

from bangla_voice import inserter


def _run(monkeypatch, items):
    typed = []
    monkeypatch.setattr(inserter, "insert_text", lambda text, mode, backspace, tracker: typed.append(text))
    typist = inserter.Typist(inserter.ForegroundTracker())
    for text, cancelled in items:
        typist.submit(text, "paste", False, is_cancelled=cancelled.is_set)
    finished = threading.Event()
    typist.after_pending(finished.set)
    assert finished.wait(5)
    typist.stop()
    return typed


def test_texts_typed_in_order(monkeypatch):
    live = threading.Event()
    assert _run(monkeypatch, [("আমি ", live), ("ভাত ", live), ("খাই ", live)]) == ["আমি ", "ভাত ", "খাই "]


def test_cancelled_session_text_is_not_typed(monkeypatch):
    # Bug found in review (fix log #6): text already queued when Esc was pressed was still typed.
    live, cancelled = threading.Event(), threading.Event()
    cancelled.set()
    assert _run(monkeypatch, [("রাখো ", live), ("বাদ ", cancelled), ("রাখো২ ", live)]) == ["রাখো ", "রাখো২ "]


def test_paste_only_when_the_clipboard_has_nothing_we_could_destroy():
    # (number of formats, has plain text, has rich content)
    assert not inserter.must_type("paste", (0, False, False))  # empty clipboard
    assert not inserter.must_type("paste", (4, True, False))  # plain text (Notepad): restored after paste
    assert inserter.must_type("type", (0, False, False))  # user chose typing


def test_formatted_or_non_text_clipboard_is_kept_by_typing():
    # Review ক-২ / fix log #7: text copied from Word or a browser also carries HTML/RTF.
    # Paste mode would restore only the plain text and lose bold, colours and pictures.
    assert inserter.must_type("paste", (9, True, True))  # Word or browser copy
    assert inserter.must_type("paste", (3, False, True))  # an image
    assert inserter.must_type("paste", (2, False, False))  # some other non-text data
