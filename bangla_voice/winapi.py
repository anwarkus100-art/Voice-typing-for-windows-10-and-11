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


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", ctypes.c_uint32)]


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
    user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.COLORREF, wintypes.BYTE, wintypes.DWORD]
    user32.GetLayeredWindowAttributes.argtypes = [
        *(wintypes.HWND, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p),
    ]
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
    user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    user32.MonitorFromPoint.restype = wintypes.HMONITOR
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.c_void_p]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
    user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
    user32.CountClipboardFormats.restype = ctypes.c_int
    user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
    user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
    user32.RegisterClipboardFormatW.restype = wintypes.UINT
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.CreateWindowExW.argtypes = [
        *(wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD),
        *(ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int),
        *(wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p),
    ]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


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
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
LWA_ALPHA = 0x00000002
SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
HWND_TOPMOST = -1


SWP_NOSIZE = 0x0001
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWA_CAPTION_COLOR = 35


def _dwm_set_int(hwnd: int, attribute: int, value: int) -> None:
    try:  # Windows 11 only; Windows 10 ignores or rejects these attributes
        data = ctypes.c_int(value)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data))
    except (AttributeError, OSError):
        pass


def make_overlay(hwnd: int) -> None:
    """A floating window that never takes keyboard focus or shows in Alt+Tab."""
    if not IS_WINDOWS or not hwnd:
        return
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST)
    _dwm_set_int(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, 2)  # DWMWCP_ROUND: Windows 11 rounded corners


def _colorref(color: str) -> int:
    """ "#rrggbb" as Windows wants it: 0x00BBGGRR."""
    return int(color[1:3], 16) | int(color[3:5], 16) << 8 | int(color[5:7], 16) << 16


def set_border_color(hwnd: int, color: str) -> None:
    """Thin window border in ``color`` ("#rrggbb"); Windows 11 only."""
    if IS_WINDOWS and hwnd:
        _dwm_set_int(hwnd, DWMWA_BORDER_COLOR, _colorref(color))


def set_alpha(hwnd: int, alpha: float) -> None:
    """Let the whole window show ``1 - alpha`` of what is behind it (1 = solid). Clicks still land on it."""
    if not IS_WINDOWS or not hwnd:
        return
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    if alpha >= 1.0:
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style & ~WS_EX_LAYERED)
        return
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED)
    user32.SetLayeredWindowAttributes(hwnd, 0, round(alpha * 255), LWA_ALPHA)


def window_alpha(hwnd: int) -> float:
    """What ``set_alpha`` did (for the smoke test)."""
    if not IS_WINDOWS or not user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_LAYERED:
        return 1.0
    value = ctypes.c_ubyte(255)
    user32.GetLayeredWindowAttributes(hwnd, None, ctypes.byref(value), None)
    return value.value / 255


def style_title_bar(hwnd: int, dark: bool, color: str) -> None:
    """Give a normal window's title bar the window's own colour (Windows 11) or dark mode (Windows 10)."""
    if IS_WINDOWS and hwnd:
        _dwm_set_int(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, int(dark))
        _dwm_set_int(hwnd, DWMWA_CAPTION_COLOR, _colorref(color))


def move_window(hwnd: int, x: int, y: int) -> None:
    """Move without resizing, keeping it topmost and without taking focus (dragging the panel)."""
    if IS_WINDOWS and hwnd:
        user32.SetWindowPos(hwnd, HWND_TOPMOST, x, y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)


def window_rect(hwnd: int) -> tuple[int, int, int, int] | None:
    if not IS_WINDOWS or not hwnd:
        return None
    rect = RECT()
    if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return rect.left, rect.top, rect.right, rect.bottom
    return None


def point_on_screen(x: int, y: int) -> bool:
    """True if (x, y) is on any connected monitor."""
    if not IS_WINDOWS:
        return True
    return bool(user32.MonitorFromPoint(wintypes.POINT(x, y), 0))  # MONITOR_DEFAULTTONULL


def show_no_activate(hwnd: int, x: int, y: int, width: int, height: int) -> None:
    """Show topmost at the given position without stealing keyboard focus."""
    if IS_WINDOWS and hwnd:
        user32.SetWindowPos(hwnd, HWND_TOPMOST, x, y, width, height, SWP_NOACTIVATE | SWP_SHOWWINDOW)
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)


def hide(hwnd: int) -> None:
    if IS_WINDOWS and hwnd:
        user32.ShowWindow(hwnd, SW_HIDE)


def work_area(point: tuple[int, int] | None = None) -> tuple[int, int, int, int] | None:
    """A screen without its taskbar: (left, top, right, bottom). The main one, or the one nearest to ``point``."""
    if not IS_WINDOWS:
        return None
    if point is not None:
        info = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
        monitor = user32.MonitorFromPoint(wintypes.POINT(*point), 2)  # MONITOR_DEFAULTTONEAREST
        if monitor and user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            return info.rcWork.left, info.rcWork.top, info.rcWork.right, info.rcWork.bottom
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


# ---------------------------------------------------------------- theme
def _read_dword(path: str, name: str) -> int | None:
    if not IS_WINDOWS:
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            value, kind = winreg.QueryValueEx(key, name)
    except OSError:
        return None
    return value if kind == winreg.REG_DWORD else None


def transparency_effects() -> bool:
    """Windows Settings → Personalization → Colors → Transparency effects (on is Windows' default)."""
    value = _read_dword(r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency")
    return value != 0


def apps_use_light_theme() -> bool:
    """Windows Settings → Personalization → Colors → app mode (Light is Windows' default)."""
    value = _read_dword(r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AppsUseLightTheme")
    return value != 0


# ---------------------------------------------------------------- misc
CF_BITMAP = 2
CF_DIB = 8
CF_UNICODETEXT = 13
CF_ENHMETAFILE = 14
CF_HDROP = 15
CF_DIBV5 = 17
RICH_NAMED_FORMATS = ("HTML Format", "Rich Text Format")


def clipboard_state() -> tuple[int, bool, bool]:
    """(number of formats, has plain text, has rich content) for the current clipboard.

    "Rich" = formatting (Word/browser HTML or RTF), images or files: things paste mode
    could not put back, because it only restores plain text. Reading this does not open
    the clipboard.
    """
    if not IS_WINDOWS:
        return 0, False, False
    count = user32.CountClipboardFormats()
    has_text = bool(user32.IsClipboardFormatAvailable(CF_UNICODETEXT))
    formats = [CF_BITMAP, CF_DIB, CF_DIBV5, CF_ENHMETAFILE, CF_HDROP]
    formats += [user32.RegisterClipboardFormatW(name) for name in RICH_NAMED_FORMATS]
    has_rich = any(fmt and user32.IsClipboardFormatAvailable(fmt) for fmt in formats)
    return count, has_text, has_rich


# Windows' own marker for "keep this out of the clipboard history (Win + V) and off my other devices".
# https://learn.microsoft.com/windows/win32/dataxchg/clipboard-formats#cloud-clipboard-and-clipboard-history-formats
PRIVATE_FORMAT = "ExcludeClipboardContentFromMonitorProcessing"
GMEM_MOVEABLE = 0x0002


class ClipboardBusy(OSError):
    """Another program holds the clipboard open right now, or Windows refused the text."""


def _global_copy(data: bytes) -> int:
    """``data`` in memory that the clipboard can take over."""
    handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
    if not handle:
        raise ClipboardBusy("no memory for the clipboard")
    pointer = kernel32.GlobalLock(handle)
    if not pointer:
        kernel32.GlobalFree(handle)
        raise ClipboardBusy("could not lock the clipboard memory")
    ctypes.memmove(pointer, data, len(data))
    kernel32.GlobalUnlock(handle)
    return handle


def private_clipboard_items(text: str) -> list[tuple[int | str, bytes]]:
    """What goes on the clipboard for ``text``: the "keep it private" marker first, then the text."""
    return [(PRIVATE_FORMAT, b"\0\0\0\0"), (CF_UNICODETEXT, (text + "\0").encode("utf-16-le"))]


def set_private_clipboard(text: str) -> None:
    """Put ``text`` on the clipboard without it landing in Win + V or on the user's other devices (T1.30)."""
    if not IS_WINDOWS:
        return
    items = [
        (user32.RegisterClipboardFormatW(f) if isinstance(f, str) else f, d) for f, d in private_clipboard_items(text)
    ]
    # Windows only takes data from a clipboard that a window opened, so a hidden one stands in.
    owner = user32.CreateWindowExW(0, "STATIC", None, 0, 0, 0, 0, 0, None, None, None, None)
    try:
        if not user32.OpenClipboard(owner):
            raise ClipboardBusy("the clipboard is open in another program")
        try:
            if not user32.EmptyClipboard():
                raise ClipboardBusy("the clipboard could not be emptied")
            for number, data in items:
                handle = _global_copy(data)
                if not user32.SetClipboardData(number, handle):  # on success Windows owns the memory
                    kernel32.GlobalFree(handle)
                    raise ClipboardBusy("Windows did not take the text")
        finally:
            user32.CloseClipboard()
    finally:
        if owner:
            user32.DestroyWindow(owner)


def clipboard_is_private() -> bool:
    """True if the text now on the clipboard is marked to stay out of Win + V (for the smoke test)."""
    return IS_WINDOWS and bool(user32.IsClipboardFormatAvailable(user32.RegisterClipboardFormatW(PRIVATE_FORMAT)))


_mutex = None


def microphones_now() -> tuple[int, int]:
    """How many microphones Windows has and which one is its own choice. Costs nothing: no device is opened."""
    if not IS_WINDOWS:
        return 0, -1
    winmm = ctypes.WinDLL("winmm")
    mapper, preferred_get = wintypes.HANDLE(0xFFFFFFFF), 0x2015  # WAVE_MAPPER, DRVM_MAPPER_PREFERRED_GET
    winmm.waveInMessage.argtypes = [wintypes.HANDLE, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p]
    chosen, flags = wintypes.DWORD(0xFFFFFFFF), wintypes.DWORD()
    winmm.waveInMessage(mapper, preferred_get, ctypes.byref(chosen), ctypes.byref(flags))
    return winmm.waveInGetNumDevs(), ctypes.c_int32(chosen.value).value


def acquire_single_instance(name: str) -> bool:
    """False if another copy of the app is already running."""
    global _mutex
    if not IS_WINDOWS:
        return True
    _mutex = kernel32.CreateMutexW(None, False, f"Local\\{name}")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


def release_single_instance() -> None:
    """Let another copy start: the new version takes over (T1.40)."""
    global _mutex
    if IS_WINDOWS and _mutex:
        kernel32.CloseHandle(_mutex)
    _mutex = None


def message_box(text: str, title: str, error: bool = False) -> None:
    if IS_WINDOWS:
        user32.MessageBoxW(None, text, title, 0x10 if error else 0x40)  # MB_ICONERROR / MB_ICONINFORMATION
    else:
        print(f"{title}: {text}", file=sys.stderr)
