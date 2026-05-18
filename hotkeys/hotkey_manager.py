"""
hotkeys/hotkey_manager.py
--------------------------
Global hotkey registration using the `keyboard` library.

Hotkeys are registered in a *daemon thread* so they work even when
the application window is not focused.  When config changes, call
reload() to unregister old hotkeys and re-register new ones.
"""

from __future__ import annotations

import threading
from typing import Callable, Dict

import keyboard

from core.config import HotkeyConfig
from core.logger import get_logger

log = get_logger(__name__)


class HotkeyManager:
    """
    Registers global hotkeys and calls the associated action callback.

    Usage:
        mgr = HotkeyManager(config.hotkeys, actions)
        mgr.start()
        # …
        mgr.stop()
    """

    def __init__(self, hotkeys: HotkeyConfig, actions: Dict[str, Callable]) -> None:
        """
        *actions* maps action name → callable.
        Expected keys: 'toggle_hook', 'duplicate_tab', 'reopen_closed'.
        """
        self._hotkeys = hotkeys
        self._actions = actions
        self._lock    = threading.Lock()
        self._active  = False

    def start(self) -> None:
        with self._lock:
            self._register_all()
            self._active = True
            log.info("HotkeyManager started.")

    def stop(self) -> None:
        with self._lock:
            keyboard.unhook_all_hotkeys()
            self._active = False
            log.info("HotkeyManager stopped.")

    def reload(self, new_hotkeys: HotkeyConfig) -> None:
        """Update hotkey bindings at runtime."""
        with self._lock:
            self._hotkeys = new_hotkeys
            keyboard.unhook_all_hotkeys()
            self._register_all()
            log.info("Hotkeys reloaded.")

    # ------------------------------------------------------------------

    def _register_all(self) -> None:
        mappings = {
            self._hotkeys.toggle_hook:   self._actions.get("toggle_hook",   lambda: None),
            self._hotkeys.duplicate_tab: self._actions.get("duplicate_tab", lambda: None),
            self._hotkeys.reopen_closed: self._actions.get("reopen_closed", lambda: None),
        }
        for combo, fn in mappings.items():
            try:
                keyboard.add_hotkey(combo, fn, suppress=False)
                log.debug("Hotkey registered: %s → %s", combo, fn.__name__ if hasattr(fn, '__name__') else fn)
            except Exception as exc:
                log.error("Failed to register hotkey '%s': %s", combo, exc)
