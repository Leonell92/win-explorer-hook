"""
hook/hook_manager.py
--------------------
Orchestrator for the detection layer.

• Starts WinEventHook (primary) + ExplorerDetector consumer.
• Watchdog QTimer checks hook health every 5 s.
• Falls back to WmiProcessMonitor after MAX_HOOK_FAILURES consecutive failures.
• Emits status_changed(bool) and new_window(hwnd,path) Qt signals.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QObject, QTimer, Signal

from core.config import AppConfig
from core.constants import HOOK_WATCHDOG_INTERVAL_S, MAX_HOOK_FAILURES
from core.logger import get_logger
from hook.explorer_detector import ExplorerDetector
from hook.process_monitor import WmiProcessMonitor
from hook.win_event_hook import WinEventHook

log = get_logger(__name__)


class HookManager(QObject):
    """
    Public API:
        start()  — enable hooks per config.hook_enabled
        stop()   — disable all hooks
        toggle() — flip hook_enabled, start/stop accordingly
        is_active — property
    Signals:
        status_changed(active: bool)
        new_window(hwnd: int, path: str)
        error_occurred(message: str)
    """

    status_changed = Signal(bool)
    new_window     = Signal(int, str)
    error_occurred = Signal(str)

    def __init__(self, config: AppConfig, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._config = config

        # Primary hook
        self._win_hook     = WinEventHook()
        self._detector     = ExplorerDetector(self._win_hook.event_queue)
        self._detector.new_window.connect(self.new_window)

        # Fallback
        self._wmi_monitor  = WmiProcessMonitor()
        self._wmi_monitor.new_window.connect(self.new_window)

        # Watchdog
        self._watchdog     = QTimer(self)
        self._watchdog.setInterval(HOOK_WATCHDOG_INTERVAL_S * 1000)
        self._watchdog.timeout.connect(self._check_health)

        self._failures     = 0
        self._using_wmi    = False
        self._active       = False

    # ------------------------------------------------------------------
    # Public control
    # ------------------------------------------------------------------

    def start(self) -> None:
        if self._active:
            return
        log.info("HookManager.start()")
        self._failures = 0
        self._using_wmi = False
        ok = self._start_primary()
        if not ok:
            log.warning("Primary hook failed to start — activating WMI fallback.")
            self._activate_wmi_fallback()
        self._watchdog.start()
        self._active = True
        self.status_changed.emit(True)

    def stop(self) -> None:
        if not self._active:
            return
        log.info("HookManager.stop()")
        self._watchdog.stop()
        self._stop_primary()
        self._stop_wmi()
        self._active = False
        self.status_changed.emit(False)

    def toggle(self) -> None:
        self._config.hook_enabled = not self._config.hook_enabled
        self._config.save()
        if self._config.hook_enabled:
            self.start()
        else:
            self.stop()

    @property
    def is_active(self) -> bool:
        return self._active

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _start_primary(self) -> bool:
        try:
            ok = self._win_hook.start()
            if ok:
                self._detector.start()
                return True
        except Exception as exc:
            log.error("Primary hook start error: %s", exc)
            self.error_occurred.emit(str(exc))
        return False

    def _stop_primary(self) -> None:
        try:
            self._detector.stop()
            self._detector.wait(3000)
            self._win_hook.stop()
        except Exception as exc:
            log.warning("Error stopping primary hook: %s", exc)

    def _activate_wmi_fallback(self) -> None:
        if not self._using_wmi:
            self._using_wmi = True
            self._wmi_monitor.start()
            log.info("WMI fallback activated.")

    def _stop_wmi(self) -> None:
        if self._using_wmi:
            self._wmi_monitor.stop()
            self._using_wmi = False

    def _check_health(self) -> None:
        """Watchdog: restart primary hook if it died."""
        if self._using_wmi:
            # Already on fallback; nothing to restart
            return
        if not self._win_hook.is_running:
            self._failures += 1
            log.warning("Watchdog: hook not running (failure #%d).", self._failures)
            if self._failures >= MAX_HOOK_FAILURES:
                log.error("Too many hook failures — switching to WMI fallback.")
                self.error_occurred.emit(
                    "Primary hook failed repeatedly. Switched to WMI fallback."
                )
                self._activate_wmi_fallback()
            else:
                log.info("Watchdog: attempting hook restart.")
                self._stop_primary()
                self._start_primary()
        else:
            self._failures = 0  # reset on healthy check
