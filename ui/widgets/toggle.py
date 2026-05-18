"""
ui/widgets/toggle.py
--------------------
Animated iOS-style pill toggle switch.
"""

from __future__ import annotations

from PySide6.QtCore import (
    Property, QEasingCurve, QPropertyAnimation, QRectF, Qt, Signal,
)
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QAbstractButton


class ToggleSwitch(QAbstractButton):
    """
    Animated pill toggle.  Emits toggled(bool).

    Usage:
        sw = ToggleSwitch()
        sw.setChecked(True)
        sw.toggled.connect(on_toggle)
    """

    toggled = Signal(bool)  # type: ignore[assignment]

    _TRACK_ON  = QColor("#0078D4")
    _TRACK_OFF = QColor("#48484E")
    _HANDLE    = QColor("#FFFFFF")

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(46, 26)
        self._offset = 4.0          # knob x offset (animated)
        self._animation = QPropertyAnimation(self, b"offset", self)
        self._animation.setDuration(180)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.clicked.connect(self._on_click)

    # ------------------------------------------------------------------
    # Animated property
    # ------------------------------------------------------------------
    def _get_offset(self) -> float:
        return self._offset

    def _set_offset(self, val: float) -> None:
        self._offset = val
        self.update()

    offset = Property(float, _get_offset, _set_offset)

    # ------------------------------------------------------------------
    def _on_click(self) -> None:
        checked = self.isChecked()
        self.toggled.emit(checked)
        target = self.width() - 22.0 if checked else 4.0
        self._animation.setStartValue(self._offset)
        self._animation.setEndValue(target)
        self._animation.start()

    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Track
        track_color = self._TRACK_ON if self.isChecked() else self._TRACK_OFF
        p.setBrush(track_color)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(0, 2, self.width(), self.height() - 4), 10, 10)

        # Knob
        p.setBrush(self._HANDLE)
        p.drawEllipse(QRectF(self._offset, 4, 18, 18))
        p.end()

    def setChecked(self, checked: bool) -> None:
        super().setChecked(checked)
        self._offset = self.width() - 22.0 if checked else 4.0
        self.update()
