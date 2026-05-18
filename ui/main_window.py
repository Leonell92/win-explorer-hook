"""
ui/main_window.py
-----------------
Settings window with five tabs: General, Shortcuts, Timing, Logs, About.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent, QFont
from PySide6.QtWidgets import (
    QCheckBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
    QMainWindow, QSlider, QSizePolicy, QSpacerItem, QTabWidget,
    QVBoxLayout, QWidget,
)

from core.config import AppConfig
from core.logger import get_log_file_path
from core.privileges import is_windows_11_22h2_or_later, os_version_display
from core.constants import APP_NAME, APP_VERSION
from ui.widgets.log_viewer import LogViewer
from ui.widgets.shortcut_editor import ShortcutEdit
from ui.widgets.toggle import ToggleSwitch
from utils.autostart import is_autostart_enabled, set_autostart


class SettingsWindow(QMainWindow):
    """
    Signals:
        hook_toggle_changed(enabled: bool)
        config_changed()       — emitted whenever any setting is saved
    """

    hook_toggle_changed = Signal(bool)
    config_changed      = Signal()

    def __init__(self, config: AppConfig, parent=None) -> None:
        super().__init__(parent)
        self._cfg = config
        self.setWindowTitle(f"{APP_NAME} — Settings")
        self.setMinimumSize(560, 500)
        self.resize(
            config.window_geometry.get("w", 620),
            config.window_geometry.get("h", 560),
        )

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        # Header
        header = self._make_header()
        root.addWidget(header)

        # Tab widget
        self._tabs = QTabWidget()
        self._tabs.addTab(self._make_general_tab(),   "⚙  General")
        self._tabs.addTab(self._make_shortcuts_tab(), "⌨  Shortcuts")
        self._tabs.addTab(self._make_timing_tab(),    "⏱  Timing")
        self._tabs.addTab(self._make_logs_tab(),      "📋  Logs")
        self._tabs.addTab(self._make_about_tab(),     "ℹ  About")
        root.addWidget(self._tabs)

    # ------------------------------------------------------------------
    # Header
    # ------------------------------------------------------------------
    def _make_header(self) -> QWidget:
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 0, 0, 0)

        title = QLabel(APP_NAME)
        f = QFont()
        f.setPointSize(14)
        f.setWeight(QFont.Weight.Bold)
        title.setFont(f)
        row.addWidget(title)

        row.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))

        # Status badge
        tabs_ok = is_windows_11_22h2_or_later()
        self._status_badge = QLabel("● HOOK ACTIVE" if self._cfg.hook_enabled else "● HOOK DISABLED")
        self._status_badge.setObjectName("status_label_active" if self._cfg.hook_enabled else "status_label_inactive")
        row.addWidget(self._status_badge)

        return w

    # ------------------------------------------------------------------
    # General tab
    # ------------------------------------------------------------------
    def _make_general_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setSpacing(16)

        # ── Hook control ─────────────────────────────────────
        hook_box = QGroupBox("Hook")
        hb_lay   = QFormLayout(hook_box)

        self._hook_toggle = ToggleSwitch()
        self._hook_toggle.setChecked(self._cfg.hook_enabled)
        self._hook_toggle.toggled.connect(self._on_hook_toggled)
        hb_lay.addRow("Enable tab redirection hook:", self._hook_toggle)

        self._reuse_toggle = ToggleSwitch()
        self._reuse_toggle.setChecked(self._cfg.reuse_existing_tab)
        self._reuse_toggle.toggled.connect(self._on_reuse_toggled)
        hb_lay.addRow("Switch to tab if path already open:", self._reuse_toggle)

        layout.addWidget(hook_box)

        # ── Startup ───────────────────────────────────────────
        start_box  = QGroupBox("Startup")
        start_lay  = QFormLayout(start_box)

        self._autostart_cb = QCheckBox("Start with Windows")
        self._autostart_cb.setChecked(is_autostart_enabled())
        self._autostart_cb.stateChanged.connect(self._on_autostart_changed)
        start_lay.addRow(self._autostart_cb)

        layout.addWidget(start_box)

        # ── OS compatibility ──────────────────────────────────
        os_box  = QGroupBox("System")
        os_lay  = QFormLayout(os_box)
        tabs_ok = is_windows_11_22h2_or_later()
        os_ver  = QLabel(os_version_display())
        tabs_supported = QLabel("✔ Tabbed Explorer supported" if tabs_ok else "✘ Tabbed Explorer NOT supported (Win 11 22H2+ required)")
        tabs_supported.setObjectName("status_label_active" if tabs_ok else "status_label_warning")
        os_lay.addRow("OS:", os_ver)
        os_lay.addRow("", tabs_supported)
        layout.addWidget(os_box)

        layout.addStretch()
        return w

    # ------------------------------------------------------------------
    # Shortcuts tab
    # ------------------------------------------------------------------
    def _make_shortcuts_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignTop)

        box = QGroupBox("Global Hotkeys")
        fl  = QFormLayout(box)

        self._hk_toggle = ShortcutEdit()
        self._hk_toggle.setText(self._cfg.hotkeys.toggle_hook)
        self._hk_toggle.shortcut_changed.connect(
            lambda s: self._update_hotkey("toggle_hook", s))
        fl.addRow("Toggle Hook:", self._hk_toggle)

        self._hk_dup = ShortcutEdit()
        self._hk_dup.setText(self._cfg.hotkeys.duplicate_tab)
        self._hk_dup.shortcut_changed.connect(
            lambda s: self._update_hotkey("duplicate_tab", s))
        fl.addRow("Duplicate Tab:", self._hk_dup)

        self._hk_reopen = ShortcutEdit()
        self._hk_reopen.setText(self._cfg.hotkeys.reopen_closed)
        self._hk_reopen.shortcut_changed.connect(
            lambda s: self._update_hotkey("reopen_closed", s))
        fl.addRow("Reopen Closed Tab:", self._hk_reopen)

        lay.addWidget(box)
        note = QLabel("Click a field, then press your desired key combination.")
        note.setStyleSheet("color: #808085; font-size: 9pt;")
        lay.addWidget(note)
        lay.addStretch()
        return w

    # ------------------------------------------------------------------
    # Timing tab
    # ------------------------------------------------------------------
    def _make_timing_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignTop)

        box = QGroupBox("Timing (ms)")
        fl  = QFormLayout(box)

        self._delay_slider, self._delay_label = self._make_slider(
            0, 500, self._cfg.timing.initial_delay_ms
        )
        self._delay_slider.valueChanged.connect(
            lambda v: (self._delay_label.setText(f"{v} ms"),
                       setattr(self._cfg.timing, "initial_delay_ms", v),
                       self._cfg.save()))
        fl.addRow("Initial window delay:", self._row_with_label(self._delay_slider, self._delay_label))

        self._tab_slider, self._tab_label = self._make_slider(
            20, 300, self._cfg.timing.tab_open_delay_ms
        )
        self._tab_slider.valueChanged.connect(
            lambda v: (self._tab_label.setText(f"{v} ms"),
                       setattr(self._cfg.timing, "tab_open_delay_ms", v),
                       self._cfg.save()))
        fl.addRow("After Ctrl+T:", self._row_with_label(self._tab_slider, self._tab_label))

        self._addr_slider, self._addr_label = self._make_slider(
            10, 200, self._cfg.timing.address_bar_delay_ms
        )
        self._addr_slider.valueChanged.connect(
            lambda v: (self._addr_label.setText(f"{v} ms"),
                       setattr(self._cfg.timing, "address_bar_delay_ms", v),
                       self._cfg.save()))
        fl.addRow("After Ctrl+L:", self._row_with_label(self._addr_slider, self._addr_label))

        self._paste_slider, self._paste_label = self._make_slider(
            10, 200, self._cfg.timing.paste_delay_ms
        )
        self._paste_slider.valueChanged.connect(
            lambda v: (self._paste_label.setText(f"{v} ms"),
                       setattr(self._cfg.timing, "paste_delay_ms", v),
                       self._cfg.save()))
        fl.addRow("After paste:", self._row_with_label(self._paste_slider, self._paste_label))

        lay.addWidget(box)
        note = QLabel("Increase these values on slower machines if tab creation is unreliable.")
        note.setStyleSheet("color: #808085; font-size: 9pt;")
        lay.addWidget(note)
        lay.addStretch()
        return w

    # ------------------------------------------------------------------
    # Logs tab
    # ------------------------------------------------------------------
    def _make_logs_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        log_path = get_log_file_path()
        viewer = LogViewer(log_path)
        lay.addWidget(viewer)
        return w

    # ------------------------------------------------------------------
    # About tab
    # ------------------------------------------------------------------
    def _make_about_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignTop)
        lay.setSpacing(8)

        def lbl(text, bold=False, small=False):
            l = QLabel(text)
            l.setWordWrap(True)
            if bold:
                f = QFont()
                f.setWeight(QFont.Weight.Bold)
                l.setFont(f)
            if small:
                l.setStyleSheet("color: #808085; font-size: 9pt;")
            return l

        lay.addWidget(lbl(APP_NAME, bold=True))
        lay.addWidget(lbl(f"Version {APP_VERSION}"))
        lay.addWidget(lbl(""))
        lay.addWidget(lbl(
            "Forces new File Explorer windows to open as tabs in an existing window. "
            "Uses Windows SetWinEventHook at the OS level, COM IShellWindows enumeration, "
            "and keyboard simulation for tab creation.",
            small=True
        ))
        lay.addWidget(lbl(""))
        lay.addWidget(lbl("Limitations:", bold=True))
        limitations = [
            "• Tabbed Explorer requires Windows 11 22H2 (build 22621) or later.",
            "• No official Windows API exists for programmatic tab creation; "
              "keyboard simulation is used as the reliable alternative.",
            "• New windows may flash briefly (~50–150 ms) before being redirected "
              "on very slow machines.",
            "• The keyboard library requires running without strict UAC isolation.",
        ]
        for line in limitations:
            lay.addWidget(lbl(line, small=True))

        lay.addStretch()
        return w

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _make_slider(self, min_v, max_v, current):
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(min_v, max_v)
        s.setValue(current)
        l = QLabel(f"{current} ms")
        l.setFixedWidth(55)
        return s, l

    def _row_with_label(self, slider, label):
        c = QWidget()
        r = QHBoxLayout(c)
        r.setContentsMargins(0, 0, 0, 0)
        r.addWidget(slider)
        r.addWidget(label)
        return c

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_hook_toggled(self, enabled: bool) -> None:
        self._cfg.hook_enabled = enabled
        self._cfg.save()
        self.hook_toggle_changed.emit(enabled)
        badge_text = "● HOOK ACTIVE" if enabled else "● HOOK DISABLED"
        self._status_badge.setText(badge_text)
        self._status_badge.setObjectName(
            "status_label_active" if enabled else "status_label_inactive"
        )
        self._status_badge.style().unpolish(self._status_badge)
        self._status_badge.style().polish(self._status_badge)

    def _on_reuse_toggled(self, enabled: bool) -> None:
        self._cfg.reuse_existing_tab = enabled
        self._cfg.save()

    def _on_autostart_changed(self, state: int) -> None:
        enabled = state == Qt.CheckState.Checked.value
        self._cfg.autostart = bool(enabled)
        set_autostart(bool(enabled))
        self._cfg.save()

    def _update_hotkey(self, field: str, combo: str) -> None:
        setattr(self._cfg.hotkeys, field, combo)
        self._cfg.save()
        self.config_changed.emit()

    # ------------------------------------------------------------------

    def closeEvent(self, event: QCloseEvent) -> None:
        """Hide to tray instead of quitting."""
        event.ignore()
        self.hide()

    def update_hook_status(self, active: bool) -> None:
        """Called by HookManager.status_changed signal."""
        self._hook_toggle.setChecked(active)
        badge_text = "● HOOK ACTIVE" if active else "● HOOK DISABLED"
        self._status_badge.setText(badge_text)
        self._status_badge.setObjectName(
            "status_label_active" if active else "status_label_inactive"
        )
        self._status_badge.style().unpolish(self._status_badge)
        self._status_badge.style().polish(self._status_badge)
