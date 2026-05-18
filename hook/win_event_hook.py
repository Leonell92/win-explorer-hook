"""
hook/win_event_hook.py
----------------------
SetWinEventHook wrapper using ctypes.

Monitors EVENT_OBJECT_SHOW events on the desktop and filters for
CabinetWClass windows in explorer.exe.  Detected events are posted
to a thread-safe queue consumed by ExplorerDetector.

The hook lives on a dedicated message-pump thread so it does NOT
block the Qt event loop.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import queue
import threading
from typing import Callable, Optional

from core.constants import (
    DEBOUNCE_MS,
    EVENT_OBJECT_SHOW,
    EXPLORER_CABINET_CLASS,
    EXPLORER_EXPLORE_CLASS,
    EXPLORER_PROCESS_NAME,
    OBJID_WINDOW,
    WINEVENT_OUTOFCONTEXT,
    WINEVENT_SKIPOWNPROCESS,
)
from core.logger import get_logger

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# ctypes types
# ---------------------------------------------------------------------------
user32  = ctypes.windll.user32   # type: ignore[attr-defined]
kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
psapi   = ctypes.windll.psapi    # type: ignore[attr-defined]

WinEventProc = ctypes.WINFUNCTYPE(
    None,                    # return type
    ctypes.c_void_p,         # hWinEventHook
    wt.DWORD,                # event
    wt.HWND,                 # hwnd
    wt.LONG,                 # idObject
    wt.LONG,                 # idChild
    wt.DWORD,                # idEventThread
    wt.DWORD,                # dwmsEventTime
)

# We need PM_REMOVE for GetMessage / PeekMessage
PM_REMOVE = 0x0001


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_window_class(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def _get_process_name(hwnd: int) -> str:
    pid = wt.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    buf = ctypes.create_unicode_buffer(260)
    size = wt.DWORD(260)
    try:
        psapi.GetModuleFileNameExW(h, None, buf, size)
    except Exception:
        pass
    finally:
        kernel32.CloseHandle(h)
    return buf.value.split("\\")[-1].lower()


# ---------------------------------------------------------------------------
# WinEventHook
# ---------------------------------------------------------------------------

class WinEventHook:
    """
    OS-level window event hook.

    Public API:
        start()     — install the hook (non-blocking, starts pump thread)
        stop()      — remove the hook and join the pump thread
        is_running  — property
        event_queue — threading.Queue[int]  (HWND values)
    """

    def __init__(self) -> None:
        self.event_queue: queue.Queue[int] = queue.Queue()
        self._hook_handle: Optional[ctypes.c_void_p] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._proc_ref: Optional[WinEventProc] = None   # keep reference!

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def start(self) -> bool:
        if self._thread and self._thread.is_alive():
            log.warning("WinEventHook.start() called while already running.")
            return True
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._pump_thread, name="WinEventPump", daemon=True
        )
        self._thread.start()
        log.info("WinEventHook started.")
        return True

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=3)
        log.info("WinEventHook stopped.")

    @property
    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive() and not self._stop_event.is_set())

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _pump_thread(self) -> None:
        """Dedicated thread: installs hook, runs GetMessage loop, unhooks on exit."""

        def _callback(
            hook, event, hwnd, id_object, id_child, event_thread, event_time
        ) -> None:
            if id_object != OBJID_WINDOW or not hwnd:
                return
            cls = _get_window_class(hwnd)
            if cls not in (EXPLORER_CABINET_CLASS, EXPLORER_EXPLORE_CLASS):
                return
            proc = _get_process_name(hwnd)
            if proc != EXPLORER_PROCESS_NAME:
                return
            log.debug("Hook fired: hwnd=0x%08X class=%s", hwnd, cls)
            self.event_queue.put(int(hwnd))

        self._proc_ref = WinEventProc(_callback)

        self._hook_handle = user32.SetWinEventHook(
            EVENT_OBJECT_SHOW,          # eventMin
            EVENT_OBJECT_SHOW,          # eventMax
            None,                       # hmodWinEventProc (out-of-proc)
            self._proc_ref,             # callback
            0,                          # idProcess (all)
            0,                          # idThread (all)
            WINEVENT_OUTOFCONTEXT | WINEVENT_SKIPOWNPROCESS,
        )

        if not self._hook_handle:
            log.error("SetWinEventHook failed — hook handle is NULL.")
            return

        log.debug("Hook handle: 0x%X", self._hook_handle)

        # Message pump — required for out-of-context hooks
        msg = wt.MSG()
        while not self._stop_event.is_set():
            ret = user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE)
            if ret:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
            else:
                # Sleep briefly to avoid busy-loop
                self._stop_event.wait(timeout=0.01)

        user32.UnhookWinEvent(self._hook_handle)
        self._hook_handle = None
        log.debug("Hook uninstalled.")
