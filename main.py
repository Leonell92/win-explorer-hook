"""
main.py
-------
Win Explorer Hook — application entry point.

Responsibilities:
  1. Single-instance enforcement (Windows mutex).
  2. Admin privilege detection  (no auto-elevation; user opt-in via UI).
  3. Config load.
  4. Qt application + dark theme.
  5. Component wiring: HookManager ↔ TabManager ↔ HotkeyManager ↔ TrayIcon ↔ SettingsWindow.
  6. Start hooks if config.hook_enabled.
  7. Run Qt event loop.
"""

from __future__ import annotations

import sys
import ctypes
import threading

# Ensure the project root is on sys.path when run directly
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from PySide6.QtCore import Qt, QThread
from PySide6.QtWidgets import QApplication, QMessageBox

from core.config import AppConfig
from core.constants import APP_MUTEX_NAME, APP_NAME
from core.logger import get_logger
from core.privileges import is_admin, is_windows_11_22h2_or_later

log = get_logger(__name__)


# ---------------------------------------------------------------------------
# Single-instance guard
# ---------------------------------------------------------------------------

def _acquire_mutex() -> ctypes.c_void_p:
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, APP_MUTEX_NAME)
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        return None
    return mutex


# ---------------------------------------------------------------------------
# Wiring helpers
# ---------------------------------------------------------------------------

def _connect_components(hook_mgr, tab_mgr, hotkey_mgr, tray, window, config):
    """Wire all inter-component signals and hooks."""
    from tabs.tab_manager import TabManager

    # Hook → TabManager (run in background thread to avoid blocking Qt)
    def _dispatch(hwnd: int, path: str) -> None:
        t = threading.Thread(target=tab_mgr.handle_new_window, args=(hwnd, path), daemon=True)
        t.start()

    hook_mgr.new_window.connect(_dispatch)

    # HookManager → UI status
    hook_mgr.status_changed.connect(tray.set_hook_toggle_label)
    hook_mgr.status_changed.connect(window.update_hook_status)
    hook_mgr.error_occurred.connect(
        lambda msg: tray.showMessage(APP_NAME, msg, msecs=5000)
    )

    # Settings window → HookManager toggle
    window.hook_toggle_changed.connect(
        lambda enabled: hook_mgr.start() if enabled else hook_mgr.stop()
    )

    # Settings window config_changed → reload hotkeys
    window.config_changed.connect(
        lambda: hotkey_mgr.reload(config.hotkeys)
    )

    # Tray
    tray.open_settings_requested.connect(lambda: (window.show(), window.raise_()))
    tray.contextMenu().findChild(
        __import__("PySide6.QtGui", fromlist=["QAction"]).QAction,
        ""
    )  # no-op; toggle is wired below

    # Tray toggle action — find and wire it
    for action in tray.contextMenu().actions():
        if "hook" in action.text().lower():
            action.triggered.connect(hook_mgr.toggle)
            break

    tray.quit_requested.connect(_on_quit(hook_mgr, hotkey_mgr, config))


def _on_quit(hook_mgr, hotkey_mgr, config):
    def _quit():
        log.info("Quit requested.")
        hook_mgr.stop()
        hotkey_mgr.stop()
        config.save()
        QApplication.quit()
    return _quit


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    # ── High process priority ────────────────────────────────────────────
    # HIGH_PRIORITY_CLASS = 0x0080
    handle = ctypes.windll.kernel32.GetCurrentProcess()
    ctypes.windll.kernel32.SetPriorityClass(handle, 0x0080)
    log.info("Process priority set to HIGH.")

    # ── Single instance ─────────────────────────────────────────────────
    mutex = _acquire_mutex()
    if mutex is None:
        # Already running — try to surface existing instance
        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.information(
            None,
            APP_NAME,
            f"{APP_NAME} is already running.\nFind it in the system tray.",
        )
        sys.exit(0)

    log.info("=" * 60)
    log.info("%s starting. Admin=%s", APP_NAME, is_admin())

    # ── Qt application ───────────────────────────────────────────────────
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)  # keep running in tray

    # Dark stylesheet
    from ui.theme import DARK_STYLESHEET
    app.setStyleSheet(DARK_STYLESHEET)

    # ── Config ───────────────────────────────────────────────────────────
    config = AppConfig.load()

    # Restore closed-tab history into TabHistory
    from tabs.tab_history import TabHistory
    history = TabHistory()
    history.load_from_list(config.closed_tab_history)

    # ── Components ───────────────────────────────────────────────────────
    from hook.hook_manager   import HookManager
    from tabs.tab_manager    import TabManager
    from tabs.tab_creator    import TabCreator
    from tabs.com_helper     import get_explorer_windows
    from hotkeys.hotkey_manager import HotkeyManager
    from hotkeys.actions     import make_actions
    from ui.tray             import TrayIcon
    from ui.main_window      import SettingsWindow

    hook_mgr  = HookManager(config)
    tab_mgr   = TabManager(config, history)
    creator   = TabCreator(config.timing)

    actions   = make_actions(hook_mgr, creator, history, get_explorer_windows)
    hotkey_mgr = HotkeyManager(config.hotkeys, actions)

    tray   = TrayIcon()
    window = SettingsWindow(config)

    # ── Wire everything ──────────────────────────────────────────────────
    _connect_components(hook_mgr, tab_mgr, hotkey_mgr, tray, window, config)

    # ── Start ────────────────────────────────────────────────────────────
    tray.show()
    tray.showMessage(
        APP_NAME,
        "Running in the system tray. Double-click to open settings.",
        msecs=3000,
    )

    if config.hook_enabled:
        hook_mgr.start()
        tray.set_status("active")
        tray.set_hook_toggle_label(True)
    else:
        tray.set_status("inactive")

    hotkey_mgr.start()

    log.info("%s started successfully.", APP_NAME)

    # ── Save history on exit ─────────────────────────────────────────────
    def _save_history() -> None:
        config.closed_tab_history = history.to_list()
        config.save()
        log.info("History saved. Exiting.")

    app.aboutToQuit.connect(_save_history)

    code = app.exec()

    # Release mutex
    ctypes.windll.kernel32.ReleaseMutex(mutex)
    ctypes.windll.kernel32.CloseHandle(mutex)
    sys.exit(code)


if __name__ == "__main__":
    main()
