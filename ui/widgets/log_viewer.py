"""
ui/widgets/log_viewer.py
------------------------
Live log file viewer using QFileSystemWatcher.
Tails new lines from the log file and appends coloured text.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QFileSystemWatcher
from PySide6.QtGui import QColor, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

_LEVEL_COLORS = {
    "DEBUG":    "#606065",
    "INFO":     "#E0E0E0",
    "WARNING":  "#FFD60A",
    "ERROR":    "#FF453A",
    "CRITICAL": "#FF453A",
}


class LogViewer(QWidget):
    """Scrolling log-tail widget that follows a rotating log file."""

    MAX_LINES = 500

    def __init__(self, log_path: Path, parent=None) -> None:
        super().__init__(parent)
        self._path = log_path
        self._pos  = 0  # byte position read so far

        self._edit = QPlainTextEdit()
        self._edit.setReadOnly(True)
        self._edit.setMaximumBlockCount(self.MAX_LINES)
        self._edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        clear_btn = QPushButton("Clear View")
        clear_btn.setObjectName("secondary")
        clear_btn.clicked.connect(self._edit.clear)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._edit)
        layout.addWidget(clear_btn, 0, Qt.AlignmentFlag.AlignRight)

        self._watcher = QFileSystemWatcher()
        if log_path.exists():
            self._watcher.addPath(str(log_path))
        self._watcher.fileChanged.connect(self._on_file_changed)

        # Initial load
        self._read_new_lines()

    # ------------------------------------------------------------------

    def _on_file_changed(self, _path: str) -> None:
        self._read_new_lines()
        # Re-add path in case of log rotation (file may have been recreated)
        if self._path.exists() and str(self._path) not in self._watcher.files():
            self._watcher.addPath(str(self._path))

    def _read_new_lines(self) -> None:
        if not self._path.exists():
            return
        try:
            with open(self._path, "r", encoding="utf-8", errors="replace") as f:
                f.seek(self._pos)
                new_text = f.read()
                self._pos = f.tell()
        except Exception:
            return

        if not new_text.strip():
            return

        cursor = self._edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)

        for line in new_text.splitlines():
            fmt = QTextCharFormat()
            color = "#E0E0E0"
            for level, col in _LEVEL_COLORS.items():
                if f"[{level}" in line or f" {level} " in line:
                    color = col
                    break
            fmt.setForeground(QColor(color))
            cursor.insertText(line + "\n", fmt)

        self._edit.setTextCursor(cursor)
        self._edit.ensureCursorVisible()
