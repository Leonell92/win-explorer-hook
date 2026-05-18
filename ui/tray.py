"""
ui/tray.py
----------
System tray icon with status indicator and context menu.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon


def _make_dot_icon(color: str, size: int = 22) -> QIcon:
    """Create a simple coloured circle icon on the fly."""
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(0x00000000)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor(color))
    p.setPen(QColor("#00000000"))
    margin = 2
    p.drawEllipse(margin, margin, size - 2 * margin, size - 2 * margin)
    p.end()
    return QIcon(QPixmap.fromImage(img.scaled(size, size)))


_ICONS = {
    "active":   "#30D158",  # green
    "inactive": "#FF453A",  # red
    "warning":  "#FFD60A",  # yellow
    "error":    "#FF6B35",  # orange
}


class TrayIcon(QSystemTrayIcon):
    """
    System tray icon.

    Signals:
        open_settings_requested()
        quit_requested()
    """

    open_settings_requested = Signal()
    quit_requested          = Signal()

    def __init__(self, parent: QObject = None) -> None:
        super().__init__(parent)
        self._status = "inactive"
        self._update_icon()
        self._build_menu()
        self.activated.connect(self._on_activated)

    # ------------------------------------------------------------------
    def set_status(self, status: str, tooltip: str = "") -> None:
        """status ∈ {'active', 'inactive', 'warning', 'error'}"""
        self._status = status
        self._update_icon()
        if tooltip:
            self.setToolTip(tooltip)

    def set_hook_toggle_label(self, active: bool) -> None:
        self._toggle_action.setText(
            "🟢 Disable Hook" if active else "🔴 Enable Hook"
        )

    # ------------------------------------------------------------------
    def _update_icon(self) -> None:
        color = _ICONS.get(self._status, _ICONS["inactive"])
        icon  = _make_dot_icon(color)
        self.setIcon(icon)
        self.setToolTip(f"Win Explorer Hook — {self._status.capitalize()}")

    def _build_menu(self) -> None:
        menu = QMenu()

        title_action = QAction("Win Explorer Hook", menu)
        title_action.setEnabled(False)
        menu.addAction(title_action)
        menu.addSeparator()

        self._toggle_action = QAction("🔴 Enable Hook", menu)
        self._toggle_action.triggered.connect(self._on_toggle)
        menu.addAction(self._toggle_action)

        settings_action = QAction("⚙  Settings", menu)
        settings_action.triggered.connect(self.open_settings_requested)
        menu.addAction(settings_action)

        menu.addSeparator()

        quit_action = QAction("✕  Quit", menu)
        quit_action.triggered.connect(self.quit_requested)
        menu.addAction(quit_action)

        self.setContextMenu(menu)

    def _on_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.open_settings_requested.emit()

    def _on_toggle(self) -> None:
        # The main window wires this to HookManager.toggle()
        # We emit open_settings_requested because the toggle is driven from there.
        # A dedicated signal is cleaner:
        pass   # wired externally via _toggle_action.triggered
