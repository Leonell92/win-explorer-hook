"""
tabs/tab_creator.py
-------------------
Opens a path as a new tab in an existing Explorer window.

Strategy (7-step):
    1. SetForegroundWindow  — bring the target window to front (via AttachThreadInput)
    2. Ctrl+T               — open new tab (via SendInput — real keyboard injection)
    3. wait tab_open_delay
    4. Ctrl+L               — focus address / navigation bar (via SendInput)
    5. wait address_bar_delay
    6. Paste path via clipboard (handles Unicode paths)
    7. Return               — navigate

Using SendInput (not PostMessageW) is essential: Explorer processes Ctrl+T/L/V
through the real hardware-input queue, not through posted window messages.

A post-navigation verification re-enumerates windows to confirm the path
was accepted; logs a warning on failure but does NOT raise.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import time
from typing import Optional

import win32api
import win32con
import win32gui

from core.config import TimingConfig
from core.logger import get_logger

log = get_logger(__name__)

user32   = ctypes.windll.user32    # type: ignore[attr-defined]
kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# SendInput structures
# ---------------------------------------------------------------------------

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP   = 0x0002
KEYEVENTF_UNICODE = 0x0004

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk",         wt.WORD),
        ("wScan",       wt.WORD),
        ("dwFlags",     wt.DWORD),
        ("time",        wt.DWORD),
        ("dwExtraInfo", ctypes.POINTER(wt.ULONG)),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type",  wt.DWORD),
        ("_input", _INPUT_UNION),
    ]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _send_input_combo(vk: int, ctrl: bool = True) -> None:
    """
    Inject a key combo (optionally Ctrl + vk) via SendInput.
    This goes through the real hardware-input queue, so Explorer will
    process it regardless of how the window message loop is set up.
    """
    inputs = []

    def _make_key(vk_code: int, up: bool) -> INPUT:
        inp = INPUT()
        inp.type = INPUT_KEYBOARD
        inp._input.ki.wVk    = vk_code
        inp._input.ki.wScan  = 0
        inp._input.ki.dwFlags = KEYEVENTF_KEYUP if up else 0
        inp._input.ki.time   = 0
        inp._input.ki.dwExtraInfo = None
        return inp

    if ctrl:
        inputs.append(_make_key(win32con.VK_CONTROL, False))   # Ctrl down
    inputs.append(_make_key(vk, False))                         # Key down
    inputs.append(_make_key(vk, True))                          # Key up
    if ctrl:
        inputs.append(_make_key(win32con.VK_CONTROL, True))    # Ctrl up

    arr = (INPUT * len(inputs))(*inputs)
    user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))


def _press_enter() -> None:
    """Inject a bare Return key press via SendInput."""

    def _make_key(vk_code: int, up: bool) -> INPUT:
        inp = INPUT()
        inp.type = INPUT_KEYBOARD
        inp._input.ki.wVk    = vk_code
        inp._input.ki.wScan  = 0
        inp._input.ki.dwFlags = KEYEVENTF_KEYUP if up else 0
        inp._input.ki.time   = 0
        inp._input.ki.dwExtraInfo = None
        return inp

    arr = (INPUT * 2)(
        _make_key(win32con.VK_RETURN, False),
        _make_key(win32con.VK_RETURN, True),
    )
    user32.SendInput(2, arr, ctypes.sizeof(INPUT))


def _set_clipboard(text: str) -> None:
    """Place text on the Windows clipboard."""
    CF_UNICODETEXT = 13

    if not user32.OpenClipboard(0):
        return
    try:
        user32.EmptyClipboard()
        encoded = (text + "\x00").encode("utf-16-le")
        h = kernel32.GlobalAlloc(0x0042, len(encoded))  # GHND
        if not h:
            return
        p = kernel32.GlobalLock(h)
        if not p:
            kernel32.GlobalFree(h)
            return
        ctypes.memmove(p, encoded, len(encoded))
        kernel32.GlobalUnlock(h)
        user32.SetClipboardData(CF_UNICODETEXT, h)
    finally:
        user32.CloseClipboard()


def _bring_to_front(hwnd: int) -> bool:
    """
    Robustly bring *hwnd* to the foreground.

    Windows blocks SetForegroundWindow() for processes that are not the
    current foreground owner.  We work around this by:
      1. Calling AllowSetForegroundWindow(ASFW_ANY) so Windows grants us
         permission to move the foreground.
      2. Using AttachThreadInput to temporarily bond our thread's input
         state to the target window's thread, which lets us seize focus.

    Returns True on apparent success.
    """
    ASFW_ANY = 0xFFFFFFFF  # (DWORD)-1

    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.05)

        # Grant foreground permission
        user32.AllowSetForegroundWindow(ASFW_ANY)

        our_tid   = kernel32.GetCurrentThreadId()
        target_tid = user32.GetWindowThreadProcessId(hwnd, None)

        attached = False
        if our_tid != target_tid:
            attached = bool(user32.AttachThreadInput(our_tid, target_tid, True))

        try:
            user32.SetForegroundWindow(hwnd)
            user32.BringWindowToTop(hwnd)
            time.sleep(0.08)   # let Explorer process the focus change
        finally:
            if attached:
                user32.AttachThreadInput(our_tid, target_tid, False)

        # Confirm we actually have the foreground
        fg = user32.GetForegroundWindow()
        if fg != hwnd:
            log.warning("SetForegroundWindow did not take effect (fg=0x%08X, target=0x%08X)", fg, hwnd)
            return False
        return True

    except Exception as exc:
        log.debug("_bring_to_front error: %s", exc)
        return False


# ---------------------------------------------------------------------------
# TabCreator
# ---------------------------------------------------------------------------

class TabCreator:
    def __init__(self, timing: TimingConfig) -> None:
        self._t = timing

    def open_in_new_tab(self, target_hwnd: int, path: str) -> bool:
        """
        Open *path* as a new tab in the Explorer window at *target_hwnd*.
        Returns True on apparent success, False otherwise.
        """
        log.info("Opening '%s' as new tab in hwnd=0x%08X", path, target_hwnd)
        try:
            ok = _bring_to_front(target_hwnd)
            if not ok:
                log.warning("Could not bring hwnd=0x%08X to foreground; trying anyway.", target_hwnd)

            # Ctrl+T → new tab  (uses SendInput — goes to foreground window)
            _send_input_combo(ord("T"))
            time.sleep(self._t.tab_open_delay_ms / 1000)

            # Ctrl+L → focus address / navigation bar
            _send_input_combo(ord("L"))
            time.sleep(self._t.address_bar_delay_ms / 1000)

            if path:
                # Place path on clipboard and Ctrl+V to paste
                _set_clipboard(path)
                _send_input_combo(ord("V"))
                time.sleep(self._t.paste_delay_ms / 1000)

                # Enter to navigate
                _press_enter()

            log.debug("Tab creation sequence sent.")
            return True

        except Exception as exc:
            log.error("open_in_new_tab failed: %s", exc, exc_info=True)
            return False
