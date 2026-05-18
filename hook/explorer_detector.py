"""
hook/explorer_detector.py
-------------------------
Consumes raw HWND events from WinEventHook, debounces duplicates,
extracts the folder path navigated by the new window, and emits a
Qt signal new_window(hwnd: int, path: str).

Runs on a QThread so signals can be connected to the Qt event loop
without thread-safety gymnastics.
"""

from __future__ import annotations

import queue
import time
from typing import Optional
from urllib.parse import unquote, urlparse

import win32com.client as wc
from PySide6.QtCore import QThread, Signal

from core.constants import DEBOUNCE_MS
from core.logger import get_logger

log = get_logger(__name__)


def _extract_path_from_url(url: str) -> str:
    """Convert a file:// URL (or plain path) returned by LocationURL."""
    if url.lower().startswith("file:"):
        parsed = urlparse(url)
        path = unquote(parsed.path).lstrip("/").replace("/", "\\")
        # On Windows the path may be '/C:/Users/…' — strip leading slash
        if len(path) >= 2 and path[1] == ":":
            return path
        return path
    return url


def _get_shell_windows():
    """Return the Shell.Application Windows() collection or None."""
    try:
        shell = wc.Dispatch("Shell.Application")
        return shell.Windows()
    except Exception as exc:
        log.warning("Could not get Shell.Application.Windows(): %s", exc)
        return None


def get_path_for_hwnd(hwnd: int) -> Optional[str]:
    """
    Walk IShellWindows and find the window whose HWND matches.
    Returns the folder path string or None.
    """
    wins = _get_shell_windows()
    if wins is None:
        return None
    try:
        for i in range(wins.Count):
            try:
                w = wins.Item(i)
                if w is None:
                    continue
                if int(w.HWND) == hwnd:
                    url = str(w.LocationURL)
                    return _extract_path_from_url(url) if url else None
            except Exception:
                continue
    except Exception as exc:
        log.debug("Error iterating shell windows: %s", exc)
    return None


class ExplorerDetector(QThread):
    """
    Consumer thread for WinEventHook.event_queue.

    Signals:
        new_window(hwnd: int, path: str)
    """

    new_window = Signal(int, str)

    def __init__(self, event_queue: queue.Queue, parent=None) -> None:
        super().__init__(parent)
        self._queue = event_queue
        self._stop  = False
        self._seen: dict[int, float] = {}   # hwnd -> timestamp

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        log.debug("ExplorerDetector running.")
        while not self._stop:
            try:
                hwnd = self._queue.get(timeout=0.2)
            except queue.Empty:
                self._clean_seen()
                continue

            now = time.monotonic()
            # Debounce: skip if we already handled this hwnd recently
            if hwnd in self._seen and (now - self._seen[hwnd]) < (DEBOUNCE_MS / 1000):
                log.debug("Debounce skip hwnd=0x%08X", hwnd)
                continue
            self._seen[hwnd] = now

            # Give Explorer a moment to set its URL/title
            self.msleep(80)

            path = get_path_for_hwnd(hwnd) or ""
            log.info("New Explorer window: hwnd=0x%08X path='%s'", hwnd, path)
            self.new_window.emit(hwnd, path)

    def _clean_seen(self) -> None:
        """Evict entries older than 2 × DEBOUNCE_MS from the seen map."""
        cutoff = time.monotonic() - (DEBOUNCE_MS / 500)
        self._seen = {k: v for k, v in self._seen.items() if v > cutoff}
