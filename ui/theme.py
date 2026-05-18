"""
ui/theme.py
-----------
Dark-mode QSS stylesheet with Windows-blue (#0078D4) accent.
"""

DARK_STYLESHEET = """
/* ─── Global ─────────────────────────────────────── */
* {
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 10pt;
    color: #E0E0E0;
}

QMainWindow, QDialog, QWidget {
    background-color: #1C1C1E;
}

/* ─── Group boxes ─────────────────────────────────── */
QGroupBox {
    background-color: #2A2A2E;
    border: 1px solid #3A3A3E;
    border-radius: 8px;
    margin-top: 14px;
    padding: 10px 8px 8px 8px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    top: -2px;
    color: #A0A0A5;
    font-size: 9pt;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* ─── Labels ──────────────────────────────────────── */
QLabel {
    background: transparent;
}
QLabel#status_label_active {
    color: #30D158;   /* green */
    font-weight: 700;
}
QLabel#status_label_inactive {
    color: #FF453A;   /* red */
    font-weight: 700;
}
QLabel#status_label_warning {
    color: #FFD60A;   /* yellow */
    font-weight: 700;
}

/* ─── Push buttons ────────────────────────────────── */
QPushButton {
    background-color: #0078D4;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 6px 18px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #1884D9;
}
QPushButton:pressed {
    background-color: #006CBD;
}
QPushButton:disabled {
    background-color: #3A3A3E;
    color: #606065;
}
QPushButton#secondary {
    background-color: #3A3A3E;
    color: #E0E0E0;
}
QPushButton#secondary:hover {
    background-color: #48484E;
}

/* ─── Line edits ──────────────────────────────────── */
QLineEdit {
    background-color: #2A2A2E;
    border: 1px solid #48484E;
    border-radius: 5px;
    padding: 4px 8px;
    selection-background-color: #0078D4;
}
QLineEdit:focus {
    border-color: #0078D4;
}

/* ─── Sliders ─────────────────────────────────────── */
QSlider::groove:horizontal {
    height: 4px;
    background: #3A3A3E;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 14px;
    height: 14px;
    margin: -5px 0;
    background: #0078D4;
    border-radius: 7px;
}
QSlider::sub-page:horizontal {
    background: #0078D4;
    border-radius: 2px;
}

/* ─── Checkboxes ──────────────────────────────────── */
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid #48484E;
    background: #2A2A2E;
}
QCheckBox::indicator:checked {
    background: #0078D4;
    border-color: #0078D4;
    image: url(none);
}

/* ─── Tabs ────────────────────────────────────────── */
QTabWidget::pane {
    border: 1px solid #3A3A3E;
    border-radius: 6px;
    background: #1C1C1E;
}
QTabBar::tab {
    background: #2A2A2E;
    color: #A0A0A5;
    padding: 8px 20px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background: #1C1C1E;
    color: #E0E0E0;
    border-bottom: 2px solid #0078D4;
}
QTabBar::tab:hover:!selected {
    background: #33333A;
    color: #C0C0C5;
}

/* ─── Scroll bars ─────────────────────────────────── */
QScrollBar:vertical {
    width: 8px;
    background: transparent;
}
QScrollBar::handle:vertical {
    background: #48484E;
    border-radius: 4px;
    min-height: 20px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

/* ─── Plain text / log viewer ─────────────────────── */
QPlainTextEdit {
    background-color: #111113;
    border: 1px solid #3A3A3E;
    border-radius: 6px;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 9pt;
}

/* ─── System tray menu ────────────────────────────── */
QMenu {
    background-color: #2A2A2E;
    border: 1px solid #48484E;
    border-radius: 6px;
    padding: 4px;
}
QMenu::item {
    padding: 6px 20px;
    border-radius: 4px;
}
QMenu::item:selected {
    background-color: #0078D4;
    color: #FFFFFF;
}
QMenu::separator {
    height: 1px;
    background: #48484E;
    margin: 3px 8px;
}
"""
