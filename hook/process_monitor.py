"""
hook/process_monitor.py
-----------------------
WMI-based fallback monitor for new explorer.exe processes.

Runs in a dedicated daemon thread (STA COM).  When a new explorer.exe
process starts, it waits briefly then enumerates Shell.Application
windows to find the new HWND and emits the same new_window signal as
ExplorerDetector.
"""

from __future__ import annotations

import queue
import threading
import time
from typing import Optional

from PySide6.QtCore import QObject, Signal

from core.logger import get_logger
from hook.explorer_detector import get_path_for_hwnd

log = get_logger(__name__)


class WmiProcessMonitor(QObject):
    """
    WMI Win32_Process creation watcher.

    Signals:
        new_window(hwnd: int, path: str)
    """

    new_window = Signal(int, str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._thread: Optional[threading.Thread] = None
        self._stop_flag = threading.Event()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_flag.clear()
        self._thread = threading.Thread(
            target=self._watch_thread, name="WmiMonitor", daemon=True
        )
        self._thread.start()
        log.info("WmiProcessMonitor started.")

    def stop(self) -> None:
        self._stop_flag.set()
        if self._thread:
            self._thread.join(timeout=5)
        log.info("WmiProcessMonitor stopped.")

    @property
    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    # ------------------------------------------------------------------
    def _watch_thread(self) -> None:
        """STA COM thread: wmi watch_for loop."""
        import pythoncom
        import wmi as _wmi

        pythoncom.CoInitialize()
        try:
            c = _wmi.WMI()
            watcher = c.Win32_Process.watch_for(
                notification_type="Creation",
                Name="explorer.exe",
            )
            log.debug("WMI watcher ready.")
            while not self._stop_flag.is_set():
                try:
                    proc = watcher(timeout_ms=200)
                    if proc:
                        log.info("WMI: new explorer.exe PID=%s", proc.ProcessId)
                        self._handle_new_process(proc.ProcessId)
                except Exception:
                    # Timeout or minor error — loop continues
                    pass
        except Exception as exc:
            log.error("WmiProcessMonitor fatal error: %s", exc)
        finally:
            pythoncom.CoUninitialize()

    def _handle_new_process(self, pid: int) -> None:
        """Wait for Explorer to populate its window, find HWND, emit signal."""
        import win32com.client as wc
        import pythoncom

        pythoncom.CoInitialize()
        try:
            # Give Explorer time to create the window
            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline and not self._stop_flag.is_set():
                time.sleep(0.15)
                try:
                    shell = wc.Dispatch("Shell.Application")
                    wins  = shell.Windows()
                    for i in range(wins.Count):
                        try:
                            w = wins.Item(i)
                            if w and w.HWND:
                                import win32process, win32api
                                _, wpid = win32process.GetWindowThreadProcessId(int(w.HWND))
                                if wpid == pid:
                                    hwnd = int(w.HWND)
                                    path = get_path_for_hwnd(hwnd) or ""
                                    log.info("WMI found hwnd=0x%08X path='%s'", hwnd, path)
                                    self.new_window.emit(hwnd, path)
                                    return
                        except Exception:
                            continue
                except Exception:
                    pass
        finally:
            pythoncom.CoUninitialize()
