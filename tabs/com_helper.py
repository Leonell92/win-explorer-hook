"""
tabs/com_helper.py
------------------
Thread-safe COM wrapper around Shell.Application / IShellWindows.

Provides:
    get_explorer_windows()  — list[ExplorerWindow]
    get_active_tab_path()   — path of the focused tab in the frontmost Explorer
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Optional
from urllib.parse import unquote, urlparse

from core.logger import get_logger

log = get_logger(__name__)

_com_lock = threading.Lock()   # Serialise COM calls from different threads


@dataclass
class ExplorerWindow:
    hwnd: int
    pid:  int
    path: str      # Current folder path (may be empty)
    title: str


def _url_to_path(url: str) -> str:
    """Convert file:///C:/foo/bar URL to C:\\foo\\bar."""
    if not url:
        return ""
    if url.lower().startswith("file:"):
        path = unquote(urlparse(url).path).lstrip("/").replace("/", "\\")
        if len(path) >= 2 and path[1] == ":":
            return path
    return url


def get_explorer_windows(exclude_hwnd: int = 0) -> list[ExplorerWindow]:
    """
    Return a list of currently open File Explorer windows via COM.
    *exclude_hwnd* lets callers omit the newly-created window being handled.
    """
    import pythoncom
    import win32com.client as wc
    import win32process

    windows: list[ExplorerWindow] = []

    with _com_lock:
        try:
            pythoncom.CoInitialize()
            shell = wc.Dispatch("Shell.Application")
            wins  = shell.Windows()
            for i in range(wins.Count):
                try:
                    w = wins.Item(i)
                    if w is None:
                        continue
                    hwnd = int(w.HWND)
                    if hwnd == exclude_hwnd or hwnd == 0:
                        continue
                    url = str(w.LocationURL or "")
                    path = _url_to_path(url)
                    title = str(w.LocationName or "")
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    windows.append(ExplorerWindow(hwnd=hwnd, pid=pid, path=path, title=title))
                except Exception as e:
                    log.debug("Skipping window %d: %s", i, e)
        except Exception as exc:
            log.error("get_explorer_windows error: %s", exc)
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass

    return windows


def get_active_tab_path(hwnd: int) -> Optional[str]:
    """
    Return the path of the active (visible) tab in the Explorer window
    identified by *hwnd*.  Uses IShellWindows enumeration.
    """
    for w in get_explorer_windows():
        if w.hwnd == hwnd:
            return w.path or None
    return None
