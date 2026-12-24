"""Events from the worker threads to the Tk thread, without asking for them all the time (T1.38).

Until 1.5.0 the Tk thread looked into the event queue every 30 ms for the app's whole life, also while
it only waited in the tray: 33 wake-ups a second that keep a laptop's processor from resting. Now a small
thread sleeps until something arrives and then wakes the Tk thread once.

Pure (no Tk): the app passes in how to wake Tk. Worker threads, also the keyboard hook, only ever
``put``: that never waits for Tk.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from collections.abc import Callable

log = logging.getLogger(__name__)


class Events(queue.Queue):
    """A queue that also says when something arrived."""

    def __init__(self) -> None:
        super().__init__()
        self.arrived = threading.Event()

    def put(self, item, block: bool = True, timeout: float | None = None) -> None:
        super().put(item, block, timeout)
        self.arrived.set()  # after the item is in, so the woken thread always finds it


class Waker:
    """Calls ``wake`` (on its own thread) soon after events arrived; many at once = one call."""

    RETRY_SECONDS = 0.05

    def __init__(self, events: Events, wake: Callable[[], None]) -> None:
        self._events, self._wake = events, wake
        self._stopped = False
        self._thread = threading.Thread(target=self._run, name="waker", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stopped = True
        self._events.arrived.set()

    def _run(self) -> None:
        while True:
            self._events.arrived.wait()
            if self._stopped:
                return
            self._events.arrived.clear()  # before waking: what arrives from now on wakes again
            try:
                self._wake()
            except RuntimeError:  # Tk's main loop is not running yet (start-up): try again in a moment
                time.sleep(self.RETRY_SECONDS)
                self._events.arrived.set()
            except Exception:  # the window is gone: the app is closing
                if not self._stopped:
                    log.exception("could not wake the window")
                return
