"""Thin ctypes wrappers for the Win32 calls this app needs.

Importable on any OS. Struct layouts are defined with plain ctypes types so
their sizes can be checked in tests on Linux; the functions are no-ops (or
return neutral values) outside Windows.
"""

from __future__ import annotations

import ctypes
import os
import sys
import time

IS_WINDOWS = sys.platform == "win32"

ULONG_PTR = ctypes.c_size_t
LRESULT = ctypes.c_ssize_t

# Virtual-key codes
VK_BACK = 0x08
VK_RETURN = 0x0D
VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_ESCAPE = 0x1B
VK_V = 0x56
VK_LWIN = 0x5B
VK_RWIN = 0x5C
VK_MASK = 0xE8  # unassigned; used to stop Alt release from opening menus

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_uint16),
        ("wScan", ctypes.c_uint16),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_int32),
        ("dy", ctypes.c_int32),
        ("mouseData", ctypes.c_uint32),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.c_uint32), ("wParamL", ctypes.c_uint16), ("wParamH", ctypes.c_uint16)]


class _INPUTUNION(ctypes.Union):
    # MOUSEINPUT must be present: it is the largest member and sets sizeof(INPUT).
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", ctypes.c_uint32), ("u", _INPUTUNION)]


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", ctypes.c_uint32),
        ("scanCode", ctypes.c_uint32),
        ("flags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", ULONG_PTR),
    ]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_int32),
        ("top", ctypes.c_int32),
        ("right", ctypes.c_int32),
        ("bottom", ctypes.c_int32),
    ]


if IS_WINDOWS:
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    user32.SendInput.restype = wintypes.UINT
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = ctypes.c_short
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = wintypes.LONG
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.LONG]
    user32.SetWindowLongW.restype = wintypes.LONG
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetWindowPos.argtypes = [
        wintypes.HWND,
        wintypes.HWND,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ]
    user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
    user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
    user32.CountClipboardFormats.restype = ctypes.c_int
    user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE


# ---------------------------------------------------------------- keyboard
def _key_input(vk: int = 0, scan: int = 0, flags: int = 0) -> INPUT:
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.ki = KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=0)
    return inp


def _send(inputs: list[INPUT]) -> None:
    if not IS_WINDOWS or not inputs:
        return
    array = (INPUT * len(inputs))(*inputs)
    user32.SendInput(len(inputs), array, ctypes.sizeof(INPUT))


def tap(vk: int) -> None:
    _send([_key_input(vk), _key_input(vk, flags=KEYEVENTF_KEYUP)])


def send_ctrl_v() -> None:
    _send(
        [
            _key_input(VK_CONTROL),
            _key_input(VK_V),
            _key_input(VK_V, flags=KEYEVENTF_KEYUP),
            _key_input(VK_CONTROL, flags=KEYEVENTF_KEYUP),
        ]
    )


def unicode_inputs(text: str) -> list[INPUT]:
    """KEYEVENTF_UNICODE key presses for ``text``; '\\n' becomes Enter."""
    inputs: list[INPUT] = []
    for ch in text:
        if ch == "\r":
            continue
        if ch == "\n":
            inputs += [_key_input(VK_RETURN), _key_input(VK_RETURN, flags=KEYEVENTF_KEYUP)]
            continue
        data = ch.encode("utf-16-le")
        for i in range(0, len(data), 2):
            unit = int.from_bytes(data[i : i + 2], "little")
            inputs.append(_key_input(scan=unit, flags=KEYEVENTF_UNICODE))
            inputs.append(_key_input(scan=unit, flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))
    return inputs


def type_unicode(text: str) -> None:
    inputs = unicode_inputs(text)
    for start in range(0, len(inputs), 64):  # small batches keep slow apps happy
        _send(inputs[start : start + 64])
        time.sleep(0.005)


def is_key_down(vk: int) -> bool:
    if not IS_WINDOWS:
        return False
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


def wait_modifiers_released(timeout: float = 2.0) -> None:
    """Don't paste while the user still holds Ctrl/Alt/Shift/Win (Ctrl+Alt+V ≠ paste)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not any(is_key_down(vk) for vk in (VK_SHIFT, VK_CONTROL, VK_MENU, VK_LWIN, VK_RWIN)):
            return
        time.sleep(0.03)


# ---------------------------------------------------------------- windows
SHELL_CLASSES = {
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "NotifyIconOverflowWindow",
    "TopLevelWindowForOverflowXamlIsland",
}


def foreground_window() -> int:
    return (user32.GetForegroundWindow() or 0) if IS_WINDOWS else 0


def set_foreground(hwnd: int) -> bool:
    return bool(user32.SetForegroundWindow(hwnd)) if IS_WINDOWS and hwnd else False


def is_window(hwnd: int) -> bool:
    return bool(user32.IsWindow(hwnd)) if IS_WINDOWS and hwnd else False


def window_pid(hwnd: int) -> int:
    if not IS_WINDOWS or not hwnd:
        return 0
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def class_name(hwnd: int) -> str:
    if not IS_WINDOWS or not hwnd:
        return ""
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def is_own_or_shell(hwnd: int) -> bool:
    return window_pid(hwnd) == os.getpid() or class_name(hwnd) in SHELL_CLASSES


GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
HWND_TOPMOST = -1


def make_overlay(hwnd: int) -> None:
    """A floating window that never takes keyboard focus or shows in Alt+Tab."""
    if not IS_WINDOWS or not hwnd:
        return
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST)
    try:  # Windows 11 rounded corners; ignored on Windows 10
        preference = ctypes.c_int(2)  # DWMWCP_ROUND
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference))
    except (AttributeError, OSError):
        pass


def show_no_activate(hwnd: int, x: int, y: int, width: int, height: int) -> None:
    """Show topmost at the given position without stealing keyboard focus."""
    if IS_WINDOWS and hwnd:
        user32.SetWindowPos(hwnd, HWND_TOPMOST, x, y, width, height, SWP_NOACTIVATE | SWP_SHOWWINDOW)
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)


def hide(hwnd: int) -> None:
    if IS_WINDOWS and hwnd:
        user32.ShowWindow(hwnd, SW_HIDE)


def work_area() -> tuple[int, int, int, int] | None:
    """Screen area without the taskbar: (left, top, right, bottom)."""
    if not IS_WINDOWS:
        return None
    rect = RECT()
    if user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):  # SPI_GETWORKAREA
        return rect.left, rect.top, rect.right, rect.bottom
    return None


def set_dpi_aware() -> None:
    if not IS_WINDOWS:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # system DPI aware
    except (AttributeError, OSError):
        try:
            user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


# ---------------------------------------------------------------- misc
def clipboard_has_non_text() -> bool:
    """True if the clipboard holds data (an image, files…) that is not text.

    Paste mode would destroy it, so the caller falls back to typing.
    """
    if not IS_WINDOWS:
        return False
    CF_UNICODETEXT = 13
    return user32.CountClipboardFormats() > 0 and not user32.IsClipboardFormatAvailable(CF_UNICODETEXT)


_mutex = None


def acquire_single_instance(name: str) -> bool:
    """False if another copy of the app is already running."""
    global _mutex
    if not IS_WINDOWS:
        return True
    _mutex = kernel32.CreateMutexW(None, False, f"Local\\{name}")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


def message_box(text: str, title: str, error: bool = False) -> None:
    if IS_WINDOWS:
        user32.MessageBoxW(None, text, title, 0x10 if error else 0x40)  # MB_ICONERROR / MB_ICONINFORMATION
    else:
        print(f"{title}: {text}", file=sys.stderr)
