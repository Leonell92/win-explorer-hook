"""
utils/window_utils.py
---------------------
Thin pywin32 / ctypes wrappers for common window operations.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
from typing import Optional

import win32con
import win32gui
import win32process

from core.logger import get_logger

log = get_logger(__name__)

user32   = ctypes.windll.user32    # type: ignore[attr-defined]
kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
psapi    = ctypes.windll.psapi     # type: ignore[attr-defined]


def get_window_class(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def get_window_title(hwnd: int) -> str:
    length = user32.GetWindowTextLengthW(hwnd)
    if length == 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def get_process_name_for_hwnd(hwnd: int) -> str:
    """Return the executable name (lowercase) for the process owning *hwnd*."""
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    h = kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return ""
    buf  = ctypes.create_unicode_buffer(260)
    size = wt.DWORD(260)
    try:
        psapi.GetModuleFileNameExW(h, None, buf, size)
    finally:
        kernel32.CloseHandle(h)
    return buf.value.split("\\")[-1].lower()


def hide_window(hwnd: int) -> None:
    user32.ShowWindow(hwnd, win32con.SW_HIDE)


def show_window(hwnd: int) -> None:
    user32.ShowWindow(hwnd, win32con.SW_SHOW)


def restore_window(hwnd: int) -> None:
    user32.ShowWindow(hwnd, win32con.SW_RESTORE)


def close_window(hwnd: int) -> None:
    user32.PostMessageW(hwnd, win32con.WM_CLOSE, 0, 0)


def set_foreground(hwnd: int) -> None:
    try:
        if win32gui.IsIconic(hwnd):
            restore_window(hwnd)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
    except Exception as exc:
        log.debug("set_foreground error for hwnd=0x%08X: %s", hwnd, exc)


def is_window_visible(hwnd: int) -> bool:
    return bool(user32.IsWindowVisible(hwnd))
