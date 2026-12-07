"""Windows-specific overlay styling (click-through, no-activate, topmost) and global hotkeys."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import sys
from typing import Callable, Optional

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Signal

# Win32 constants
GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008
WS_EX_NOACTIVATE = 0x08000000

HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
SWP_NOOWNERZORDER = 0x0200

QUNS_RUNNING_D3D_FULL_SCREEN = 3

WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

VK_P = 0x50
VK_S = 0x53

HOTKEY_TOGGLE_OVERLAY = 1
HOTKEY_DISMISS_ALERT = 2

_SPECIAL_VKS: dict[str, int] = {
    **{f"F{i}": 0x6F + i for i in range(1, 13)},
    **{f"NUM{i}": 0x60 + i for i in range(0, 10)},
    **{f"NUMPAD{i}": 0x60 + i for i in range(0, 10)},
    "SPACE": 0x20,
    "TAB": 0x09,
    "INSERT": 0x2D,
    "INS": 0x2D,
    "DELETE": 0x2E,
    "DEL": 0x2E,
    "HOME": 0x24,
    "END": 0x23,
    "PAGEUP": 0x21,
    "PGUP": 0x21,
    "PAGEDOWN": 0x22,
    "PGDN": 0x22,
    "PAUSE": 0x13,
    "BACKSPACE": 0x08,
    "ENTER": 0x0D,
    "UP": 0x26,
    "DOWN": 0x28,
    "LEFT": 0x25,
    "RIGHT": 0x27,
    "MINUS": 0xBD,
    "EQUAL": 0xBB,
    "BRACKETLEFT": 0xDB,
    "BRACKETRIGHT": 0xDD,
    "SEMICOLON": 0xBA,
    "QUOTE": 0xDE,
    "COMMA": 0xBC,
    "PERIOD": 0xBE,
    "SLASH": 0xBF,
    "BACKQUOTE": 0xC0,
}


def parse_hotkey(spec: str) -> Optional[tuple[int, int]]:
    """Parse a human-readable hotkey like 'Ctrl+Alt+S' or 'F9' into (win32_mods, vk)."""
    if not spec or not isinstance(spec, str):
        return None
    parts = [p.strip() for p in spec.replace(" ", "").split("+") if p.strip()]
    if not parts:
        return None

    mods = MOD_NOREPEAT
    key_token = ""
    for part in parts:
        up = part.upper()
        if up in ("CTRL", "CONTROL"):
            mods |= MOD_CONTROL
        elif up == "ALT":
            mods |= MOD_ALT
        elif up == "SHIFT":
            mods |= MOD_SHIFT
        elif up in ("WIN", "META", "SUPER"):
            mods |= MOD_WIN
        else:
            key_token = up

    if not key_token:
        return None
    if len(key_token) == 1 and ("A" <= key_token <= "Z" or "0" <= key_token <= "9"):
        return (mods, ord(key_token))
    if key_token in _SPECIAL_VKS:
        return (mods, _SPECIAL_VKS[key_token])
    return None


def _get_user32():
    if sys.platform != "win32":
        return None
    return ctypes.windll.user32


def _get_window_long_ptr(hwnd: int, index: int) -> int:
    user32 = _get_user32()
    if user32 is None:
        return 0
    if hasattr(user32, "GetWindowLongPtrW"):
        func = user32.GetWindowLongPtrW
        func.argtypes = [wintypes.HWND, ctypes.c_int]
        func.restype = ctypes.c_ssize_t
        return int(func(wintypes.HWND(hwnd), index))
    func = user32.GetWindowLongW
    func.argtypes = [wintypes.HWND, ctypes.c_int]
    func.restype = ctypes.c_long
    return int(func(wintypes.HWND(hwnd), index))


def _set_window_long_ptr(hwnd: int, index: int, value: int) -> int:
    user32 = _get_user32()
    if user32 is None:
        return 0
    if hasattr(user32, "SetWindowLongPtrW"):
        func = user32.SetWindowLongPtrW
        func.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        func.restype = ctypes.c_ssize_t
        return int(func(wintypes.HWND(hwnd), index, value))
    func = user32.SetWindowLongW
    func.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    func.restype = ctypes.c_long
    return int(func(wintypes.HWND(hwnd), index, value))


def apply_click_through_no_activate(hwnd: int) -> None:
    """Make a window click-through, topmost, non-activating, and hidden from Alt+Tab."""
    user32 = _get_user32()
    if user32 is None or not hwnd:
        return
    try:
        ex_style = _get_window_long_ptr(hwnd, GWL_EXSTYLE)
        new_style = (
            ex_style
            | WS_EX_TOPMOST
            | WS_EX_TRANSPARENT
            | WS_EX_TOOLWINDOW
            | WS_EX_NOACTIVATE
        )
        _set_window_long_ptr(hwnd, GWL_EXSTYLE, new_style)
        user32.SetWindowPos(
            wintypes.HWND(hwnd),
            wintypes.HWND(HWND_TOPMOST),
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW,
        )
    except Exception:
        pass


def is_exclusive_fullscreen() -> bool:
    """Return True when Windows reports a Direct3D exclusive fullscreen app is active."""
    if sys.platform != "win32":
        return False
    try:
        state = ctypes.c_int(0)
        hr = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
        return hr == 0 and state.value == QUNS_RUNNING_D3D_FULL_SCREEN
    except Exception:
        return False


def keep_topmost_no_activate(hwnd: int) -> None:
    """Reassert HWND_TOPMOST gently without stealing focus."""
    user32 = _get_user32()
    if user32 is None or not hwnd:
        return
    try:
        user32.SetWindowPos(
            wintypes.HWND(hwnd),
            wintypes.HWND(HWND_TOPMOST),
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_NOOWNERZORDER,
        )
    except Exception:
        pass


class _MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", wintypes.POINT),
    ]


class HotkeyEmitter(QObject):
    toggle_requested = Signal()
    dismiss_requested = Signal()


class NativeHotkeyFilter(QAbstractNativeEventFilter):
    """Registers global Win32 hotkeys (Ctrl+Alt+P, Ctrl+Alt+S) and emits Qt signals."""

    def __init__(self) -> None:
        super().__init__()
        self.emitter = HotkeyEmitter()
        self._registered_ids: list[int] = []

    def register_all(
        self,
        toggle_spec: str = "Ctrl+Alt+P",
        dismiss_spec: str = "Ctrl+Alt+S",
    ) -> dict[str, bool]:
        self.unregister_all()
        results = {"toggle": False, "dismiss": False}
        user32 = _get_user32()
        if user32 is None:
            return results

        toggle_parsed = parse_hotkey(toggle_spec) or (MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_P)
        dismiss_parsed = parse_hotkey(dismiss_spec) or (MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_S)

        try:
            if user32.RegisterHotKey(None, HOTKEY_TOGGLE_OVERLAY, toggle_parsed[0], toggle_parsed[1]):
                self._registered_ids.append(HOTKEY_TOGGLE_OVERLAY)
                results["toggle"] = True
            if user32.RegisterHotKey(None, HOTKEY_DISMISS_ALERT, dismiss_parsed[0], dismiss_parsed[1]):
                self._registered_ids.append(HOTKEY_DISMISS_ALERT)
                results["dismiss"] = True
        except Exception:
            pass
        return results

    def unregister_all(self) -> None:
        user32 = _get_user32()
        if user32 is None:
            return
        for hk_id in list(self._registered_ids):
            try:
                user32.UnregisterHotKey(None, hk_id)
            except Exception:
                pass
        self._registered_ids.clear()

    def nativeEventFilter(self, eventType, message):
        if sys.platform == "win32" and eventType in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            try:
                addr = int(message)
                msg = ctypes.cast(addr, ctypes.POINTER(_MSG)).contents
                if msg.message == WM_HOTKEY:
                    hk_id = int(msg.wParam)
                    if hk_id == HOTKEY_TOGGLE_OVERLAY:
                        self.emitter.toggle_requested.emit()
                        return True, 0
                    if hk_id == HOTKEY_DISMISS_ALERT:
                        self.emitter.dismiss_requested.emit()
                        return True, 0
            except Exception:
                pass
        return False, 0


def set_windows_startup(enabled: bool, command: str) -> bool:
    """Register or remove Aqim Overlay from HKCU Run key."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, "AqimOverlay", 0, winreg.REG_SZ, command)
            else:
                try:
                    winreg.DeleteValue(key, "AqimOverlay")
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False
