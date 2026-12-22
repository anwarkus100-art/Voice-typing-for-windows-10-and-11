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


# ---------- T1.30: dictated text stays out of Win + V and off the user's other devices ----------
def _insert(monkeypatch, text, previous="আগের লেখা", busy=0):
    """Run insert_text with a fake clipboard; return what happened, in order."""
    log = []
    monkeypatch.setattr(inserter, "CLIPBOARD_SETTLE", 0)
    monkeypatch.setattr(inserter, "CLIPBOARD_RESTORE_DELAY", 0)
    monkeypatch.setattr(inserter.pyperclip, "paste", lambda: previous)
    monkeypatch.setattr(inserter.pyperclip, "copy", lambda t: log.append(("public copy", t)))
    left = [busy]

    def private(t):
        if left[0]:
            left[0] -= 1
            raise inserter.winapi.ClipboardBusy("busy")
        log.append(("private copy", t))

    monkeypatch.setattr(inserter.winapi, "set_private_clipboard", private)
    monkeypatch.setattr(inserter.winapi, "send_ctrl_v", lambda: log.append(("paste",)))
    monkeypatch.setattr(inserter.winapi, "type_unicode", lambda t: log.append(("typed", t)))
    inserter.insert_text(text)
    return log


def test_dictated_text_and_the_restored_text_are_both_private(monkeypatch):
    log = _insert(monkeypatch, "গোপন কথা\nদুই লাইন")
    assert log == [("private copy", "গোপন কথা\r\nদুই লাইন"), ("paste",), ("private copy", "আগের লেখা")]


def test_a_busy_clipboard_is_tried_again_and_then_the_text_is_typed(monkeypatch):
    assert _insert(monkeypatch, "কথা", busy=2)[0] == ("private copy", "কথা")
    assert _insert(monkeypatch, "কথা", busy=9) == [("typed", "কথা")]  # never lost


def test_the_private_marker_goes_with_the_text():
    items = inserter.winapi.private_clipboard_items("বাংলা")
    # Name from Microsoft's documentation; with it no format reaches the history or the cloud.
    assert items[0][0] == "ExcludeClipboardContentFromMonitorProcessing" and items[0][1]
    assert items[1] == (13, "বাংলা\0".encode("utf-16-le"))
