"""
ui/widgets/shortcut_editor.py
------------------------------
A QLineEdit that captures the next key combination and displays it
in a human-readable format (e.g., "ctrl+shift+t").
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent, QKeySequence
from PySide6.QtWidgets import QLineEdit


class ShortcutEdit(QLineEdit):
    """
    Shortcut-capture widget.

    Click to enter capture mode; press any modifier+key combo to set it.
    Press Escape to cancel.  Emits shortcut_changed(str) when a combo is set.
    """

    shortcut_changed = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setReadOnly(True)
        self.setPlaceholderText("Click to capture shortcut…")
        self._capturing = False

    def mousePressEvent(self, event) -> None:
        self._capturing = True
        self.setPlaceholderText("Press key combo…")
        self.clear()
        self.setFocus()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if not self._capturing:
            return

        key = event.key()
        mods = event.modifiers()

        if key == Qt.Key.Key_Escape:
            self._capturing = False
            self.setPlaceholderText("Click to capture shortcut…")
            return

        # Ignore lone modifiers
        if key in (Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta):
            return

        parts: list[str] = []
        if mods & Qt.KeyboardModifier.ControlModifier:
            parts.append("ctrl")
        if mods & Qt.KeyboardModifier.ShiftModifier:
            parts.append("shift")
        if mods & Qt.KeyboardModifier.AltModifier:
            parts.append("alt")

        # Convert key to lowercase letter / name
        key_str = QKeySequence(key).toString().lower().replace("del", "delete")
        parts.append(key_str)

        combo = "+".join(parts)
        self.setText(combo)
        self._capturing = False
        self.setPlaceholderText("Click to capture shortcut…")
        self.shortcut_changed.emit(combo)
