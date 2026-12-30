"""Global low-level keyboard hook (Windows).

* Detects the Ctrl + Alt chord (see chord.py) and posts ``("hotkey", "chord")``.
* While ``capture_keys`` is True (a dictation session is running), swallows
  Enter and Esc so they don't reach the focused app, and posts
  ``("hotkey", "enter")`` / ``("hotkey", "escape")`` instead.

The hook callback must return fast (Windows silently removes slow hooks), so
it only updates state and posts events; all real work happens elsewhere.
"""

from __future__ import annotations

import ctypes
import logging
import threading
import time
from collections.abc import Callable

from . import winapi
from .chord import ALT_KEYS, ARMED, CANCEL, CTRL_KEYS, FIRE, ChordDetector

log = logging.getLogger(__name__)

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
WM_QUIT = 0x0012
LLKHF_INJECTED = 0x10
VK_LCONTROL = 0xA2
ALTGR_FAKE_CTRL_SCAN = 0x200  # AltGr sends a fake LCtrl with this scan-code bit
# A held key comes again after at most 1 s, then ~30 times a second. A gap longer than this means a new press,
# also when Windows never told us about the release (Win + L, a UAC question).
HELD_SECONDS = 1.5


class KeyboardHook:
    def __init__(self, post: Callable[[tuple], None], hold_seconds: float = 0.25) -> None:
        self._post = post
        self.capture_keys = False
        self._detector = ChordDetector(hold_seconds)
        self._lock = threading.Lock()
        self._held: dict[int, float] = {}  # swallowed keys that are still down, and when they last came
        self._thread_id = 0
        self._hook = None
        self._ready = threading.Event()
        self._proc = None  # keep a reference: ctypes callbacks must not be garbage collected

    def start(self) -> bool:
        if not winapi.IS_WINDOWS:
            return False
        threading.Thread(target=self._run, name="keyboard-hook", daemon=True).start()
        self._ready.wait(5)
        return bool(self._hook)

    def stop(self) -> None:
        if self._thread_id:
            winapi.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)

    # ------------------------------------------------------------ hook thread
    def _run(self) -> None:
        from ctypes import wintypes

        user32, kernel32 = winapi.user32, winapi.kernel32
        hookproc = ctypes.WINFUNCTYPE(winapi.LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        user32.SetWindowsHookExW.argtypes = [ctypes.c_int, hookproc, wintypes.HINSTANCE, wintypes.DWORD]
        user32.SetWindowsHookExW.restype = wintypes.HHOOK
        user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        user32.CallNextHookEx.restype = winapi.LRESULT
        user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
        user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        kernel32.GetModuleHandleW.restype = wintypes.HMODULE

        def callback(n_code: int, w_param: int, l_param: int) -> int:
            try:
                if n_code >= 0:
                    kb = winapi.KBDLLHOOKSTRUCT.from_address(l_param)
                    if not kb.flags & LLKHF_INJECTED:
                        down = w_param in (WM_KEYDOWN, WM_SYSKEYDOWN)
                        if self._handle(kb.vkCode, kb.scanCode, down):
                            return 1
            except Exception:  # never let an exception escape into Windows
                log.exception("keyboard hook callback failed")
            return user32.CallNextHookEx(None, n_code, w_param, l_param)

        self._proc = hookproc(callback)
        self._thread_id = kernel32.GetCurrentThreadId()
        self._hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._proc, kernel32.GetModuleHandleW(None), 0)
        self._ready.set()
        if not self._hook:
            log.error("SetWindowsHookExW failed: %s", ctypes.get_last_error())
            return
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        user32.UnhookWindowsHookEx(self._hook)

    def _handle(self, vk: int, scan: int, down: bool) -> bool:
        """Return True to swallow the key."""
        now = time.monotonic()
        if vk in (winapi.VK_RETURN, winapi.VK_ESCAPE):
            last = self._held.pop(vk, None)
            if not down:
                return last is not None  # the release belongs to the press we took
            repeat = last is not None and now - last < HELD_SECONDS
            # A key pressed while speaking stays ours until it is released, also when the session is over
            # meanwhile: Esc ends it at once, and its repeats must not reach the user's app (T1.48, fix log #15).
            if repeat or self.capture_keys:
                self._held[vk] = now
                if not repeat:
                    self._post(("hotkey", "enter" if vk == winapi.VK_RETURN else "escape"))
                return True

        if vk == VK_LCONTROL and scan & ALTGR_FAKE_CTRL_SCAN:
            return False  # AltGr on European layouts is not our chord

        with self._lock:
            if down and (vk in CTRL_KEYS or vk in ALT_KEYS):
                self._detector.sync(winapi.is_key_down, exclude=vk)
            events = self._detector.key_down(vk, now) if down else self._detector.key_up(vk, now)
        self._dispatch(events)
        return False

    def _dispatch(self, events: list[str]) -> None:
        for event in events:
            if event == ARMED:
                # Off the hook thread: inject the mask key, then check the hold time.
                threading.Thread(target=winapi.tap, args=(winapi.VK_MASK,), daemon=True).start()
                timer = threading.Timer(self._detector.hold_seconds + 0.02, self._poll)
                timer.daemon = True
                timer.start()
            elif event == FIRE:
                self._post(("hotkey", "chord"))
            elif event == CANCEL:
                self._post(("hotkey", "chord_cancel"))

    def _poll(self) -> None:
        with self._lock:
            events = self._detector.poll(time.monotonic())
        self._dispatch(events)
