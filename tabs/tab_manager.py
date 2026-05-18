"""
tabs/tab_manager.py
-------------------
Core orchestrator for tab redirection.

When a new Explorer window is detected:
  1. Check preconditions (enabled, OS supports tabs).
  2. Find the best existing Explorer window.
  3. If reuse_existing_tab AND path already open → just focus.
  4. Hide the new window immediately.
  5. Open path as new tab in the existing window.
  6. Push the displaced path to TabHistory.
  7. If no existing window → unhide new window (passthrough).
"""

from __future__ import annotations

import ctypes
import time
from typing import Optional

import win32con
import win32gui

from core.config import AppConfig
from core.logger import get_logger
from core.privileges import is_windows_11_22h2_or_later
from tabs.com_helper import ExplorerWindow, get_explorer_windows
from tabs.tab_creator import TabCreator
from tabs.tab_history import TabHistory

log = get_logger(__name__)

user32 = ctypes.windll.user32  # type: ignore[attr-defined]


def _hide_window(hwnd: int) -> None:
    user32.ShowWindow(hwnd, 0)  # SW_HIDE


def _show_window(hwnd: int) -> None:
    user32.ShowWindow(hwnd, 5)  # SW_SHOW


def _close_window(hwnd: int) -> None:
    user32.PostMessageW(hwnd, win32con.WM_CLOSE, 0, 0)


class TabManager:
    """Handle new Explorer window events and redirect to an existing window."""

    def __init__(self, config: AppConfig, history: TabHistory) -> None:
        self._cfg     = config
        self._history = history
        self._creator = TabCreator(config.timing)
        self._os_ok   = is_windows_11_22h2_or_later()

    def handle_new_window(self, hwnd: int, path: str) -> None:
        """
        Main entry point. Called from the Qt main thread via signal connection.
        Runs quickly; heavy work offloaded to threading if needed.
        """
        # Hide immediately to prevent the flash, before any delays.
        # We will _show_window again if we decide to pass through.
        if win32gui.IsWindow(hwnd):
            _hide_window(hwnd)
        else:
            log.debug("HWND 0x%08X no longer valid — skipping.", hwnd)
            return

        # Respect the initial delay from config before acting
        delay_s = self._cfg.timing.initial_delay_ms / 1000
        if delay_s > 0:
            time.sleep(delay_s)

        # Re-validate window still exists after the delay
        if not win32gui.IsWindow(hwnd):
            log.debug("HWND 0x%08X gone after delay — skipping.", hwnd)
            return

        if not self._cfg.hook_enabled:
            log.debug("Hook disabled — passthrough for hwnd=0x%08X.", hwnd)
            _show_window(hwnd)
            return

        if not self._os_ok:
            log.warning("OS does not support tabbed Explorer — passthrough.")
            _show_window(hwnd)
            return

        existing = get_explorer_windows(exclude_hwnd=hwnd)

        if not existing:
            # No existing window to tab into — let new window show normally
            log.info("No existing Explorer window — allowing new window hwnd=0x%08X.", hwnd)
            _show_window(hwnd)
            return

        target = self._pick_target(existing, path)

        if target is None:
            _show_window(hwnd)
            return

        # If path already open as a tab and reuse is enabled → just focus
        if self._cfg.reuse_existing_tab and self._path_already_open(existing, path, hwnd):
            log.info("Path already open as tab — focusing existing window.")
            time.sleep(0.05)
            _close_window(hwnd)
            user32.SetForegroundWindow(target.hwnd)
            return

        # Record its path in history before it disappears
        if path:
            self._history.push(path)

        ok = self._creator.open_in_new_tab(target.hwnd, path)
        if ok:
            log.info("Tab created for '%s' in hwnd=0x%08X", path, target.hwnd)
            # Silently close the hidden empty window after a moment
            time.sleep(0.3)
            _close_window(hwnd)
        else:
            # Tab creation failed → restore window
            log.error("Tab creation failed — restoring original window.")
            _show_window(hwnd)

    # ------------------------------------------------------------------
    def _pick_target(
        self, windows: list[ExplorerWindow], path: str
    ) -> Optional[ExplorerWindow]:
        """
        Choose the best target window.
        Prefer the most recently active one (first in Windows() enumeration
        is not guaranteed; we take the last in the list as a proxy for most
        recently active, which matches common shell behaviour).
        """
        if not windows:
            return None
        return windows[-1]

    def _path_already_open(
        self, windows: list[ExplorerWindow], path: str, exclude_hwnd: int
    ) -> bool:
        if not path:
            return False
        path_norm = path.rstrip("\\").lower()
        for w in windows:
            if w.hwnd == exclude_hwnd:
                continue
            if w.path.rstrip("\\").lower() == path_norm:
                return True
        return False
