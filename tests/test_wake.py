"""The Tk thread is woken when something happens and left alone otherwise (T1.38)."""

import threading
import time

from bangla_voice.wake import Events, Waker


def _until(condition, seconds=3):
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.005)
    assert condition()


def test_every_event_is_handled_soon_and_in_order():
    events, got = Events(), []

    def wake():  # what the app's handler does: empty the queue
        while not events.empty():
            got.append(events.get_nowait())

    waker = Waker(events, wake)
    waker.start()
    for i in range(200):
        events.put(i)
        if i % 50 == 0:
            time.sleep(0.01)
    _until(lambda: len(got) == 200)
    assert got == list(range(200))
    waker.stop()


def test_nothing_wakes_the_app_while_nothing_happens():
    events, calls = Events(), []
    waker = Waker(events, lambda: calls.append(1))
    waker.start()
    time.sleep(0.4)
    assert calls == []  # the old way: 13 wake-ups in this time
    events.put("one")
    time.sleep(0.2)
    assert calls == [1]
    waker.stop()


def test_an_event_that_comes_while_the_app_is_being_woken_is_not_forgotten():
    events, calls, busy, go_on = Events(), [], threading.Event(), threading.Event()

    def wake():
        calls.append(1)
        busy.set()
        go_on.wait(2)

    waker = Waker(events, wake)
    waker.start()
    events.put("first")
    assert busy.wait(2)
    events.put("second")  # the app is still busy with the first one
    go_on.set()
    _until(lambda: len(calls) == 2)
    waker.stop()


def test_it_tries_again_while_the_window_is_still_starting():
    events, calls = Events(), []

    def wake():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("main thread is not in main loop")

    waker = Waker(events, wake)
    waker.start()
    events.put("early")
    _until(lambda: len(calls) == 3)
    time.sleep(0.15)
    assert len(calls) == 3
    waker.stop()


def test_putting_an_event_never_waits_for_the_window():
    # The keyboard hook puts events; Windows removes a hook that is slow (ADR: never block in the hook).
    events, go_on = Events(), threading.Event()
    waker = Waker(events, lambda: go_on.wait(3))
    waker.start()
    events.put("a")
    time.sleep(0.05)  # the waker now waits for a busy window
    began = time.perf_counter()
    for _ in range(100):
        events.put("b")
    assert time.perf_counter() - began < 0.1
    go_on.set()
    waker.stop()


def test_stop_ends_the_thread_and_a_closed_window_does_too():
    events = Events()
    waker = Waker(events, lambda: None)
    waker.start()
    waker.stop()
    waker._thread.join(2)
    assert not waker._thread.is_alive()

    def gone():
        raise ValueError("application has been destroyed")  # Tk's TclError is no RuntimeError either

    events = Events()
    waker = Waker(events, gone)
    waker.start()
    events.put("late")
    waker._thread.join(2)
    assert not waker._thread.is_alive()
