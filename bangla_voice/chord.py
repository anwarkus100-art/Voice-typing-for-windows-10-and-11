"""Detect the "press Ctrl + Alt together" hotkey from raw key events.

Pure state machine (no Windows imports) fed by the low-level keyboard hook.

* ``armed``: Ctrl and Alt are both down and no other key is involved yet.
  The hook then sends a harmless mask key so releasing Alt does not open the
  focused app's menu bar.
* ``fire``: start or stop dictation. Fires when the chord has been held for
  ``hold_seconds`` (found via ``poll``) or when it is released earlier (a
  quick tap). Never fires if another key was part of the combination, so
  Ctrl+Alt+Del, Ctrl+Alt+T and AltGr+letter keep working.
* ``cancel``: the chord already fired but another key was then pressed, so it
  was really a shortcut like Ctrl+Alt+Del. The just-started session should be
  discarded.
"""

from __future__ import annotations

from typing import Callable

CTRL_KEYS = frozenset({0x11, 0xA2, 0xA3})  # VK_CONTROL, VK_LCONTROL, VK_RCONTROL
ALT_KEYS = frozenset({0x12, 0xA4, 0xA5})  # VK_MENU, VK_LMENU, VK_RMENU

ARMED = "armed"
FIRE = "fire"
CANCEL = "cancel"


class ChordDetector:
    def __init__(self, hold_seconds: float = 0.25) -> None:
        self.hold_seconds = hold_seconds
        self._ctrl: set[int] = set()
        self._alt: set[int] = set()
        self._other: set[int] = set()
        self._active = False
        self._start = 0.0
        self._spoiled = False
        self._fired = False

    def key_down(self, vk: int, now: float) -> list[str]:
        if vk in CTRL_KEYS:
            self._ctrl.add(vk)
        elif vk in ALT_KEYS:
            self._alt.add(vk)
        else:
            self._other.add(vk)
            if self._active and not self._spoiled:
                self._spoiled = True
                if self._fired:
                    return [CANCEL]
            return []

        if self._ctrl and self._alt and not self._active:
            self._active = True
            self._start = now
            self._fired = False
            self._spoiled = bool(self._other)
            return [] if self._spoiled else [ARMED]
        return []

    def key_up(self, vk: int, now: float) -> list[str]:
        self._ctrl.discard(vk)
        self._alt.discard(vk)
        self._other.discard(vk)
        if self._active and not (self._ctrl and self._alt):
            self._active = False
            if not self._fired and not self._spoiled:
                return [FIRE]
        return []

    def poll(self, now: float) -> list[str]:
        if (
            self._active
            and not self._fired
            and not self._spoiled
            and now - self._start >= self.hold_seconds - 1e-9
        ):
            self._fired = True
            return [FIRE]
        return []

    def sync(self, is_down: Callable[[int], bool], exclude: int | None = None) -> None:
        """Forget keys whose key-up we never saw (e.g. after Ctrl+Alt+Del or Win+L)."""
        for keys in (self._ctrl, self._alt, self._other):
            for vk in list(keys):
                if vk != exclude and not is_down(vk):
                    keys.discard(vk)
        if self._active and not (self._ctrl and self._alt):
            self._active = False
