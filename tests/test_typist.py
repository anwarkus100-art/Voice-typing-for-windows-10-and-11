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
