# Win Explorer Hook

**Win Explorer Hook** is a production-grade Windows desktop utility that intercepts new File Explorer windows and redirects them as tabs inside an existing Explorer window.

---

## Requirements

- Windows 11 22H2 (build 22621+) for tabbed Explorer
- Python 3.11+

## Installation

```powershell
# 1. Clone / copy the project folder
cd "c:\Users\Dell\Desktop\My Software\Win Explorer Hook"

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run (dev mode)
python main.py
```

> **Note:** The `keyboard` library requires running as administrator (or with appropriate permissions) to register global hotkeys.

---

## Running as Administrator (if needed)

Right-click `main.py` → *Run as administrator*, or:
```powershell
Start-Process python -ArgumentList "main.py" -Verb RunAs
```

---

## Usage

- **Tray icon** appears in the system tray. Green dot = active, red = disabled.
- **Double-click** the tray icon to open settings.
- **Right-click** for quick toggle / quit.

### Default Hotkeys

| Action | Shortcut |
|---|---|
| Toggle Hook | `Ctrl+Shift+H` |
| Duplicate Current Tab | `Ctrl+Shift+D` |
| Reopen Last Closed Tab | `Ctrl+Shift+T` |

All hotkeys are configurable in Settings → Shortcuts.

---

## Build (standalone .exe)

```powershell
.\build.ps1 -Install -Clean
# Output: dist\WinExplorerHook.exe
```

---

## Project Structure

```
Win Explorer Hook/
├── main.py                    # Entry point
├── requirements.txt
├── pyproject.toml
├── WinExplorerHook.spec       # PyInstaller spec
├── build.ps1                  # Build script
├── core/
│   ├── config.py              # AppConfig dataclass + JSON persistence
│   ├── constants.py           # Windows API constants, timing values
│   ├── logger.py              # Rotating file logger
│   └── privileges.py          # Admin check, UAC elevation, OS version
├── hook/
│   ├── win_event_hook.py      # SetWinEventHook via ctypes (primary detection)
│   ├── explorer_detector.py   # QThread consumer — debounce + path resolution
│   ├── process_monitor.py     # WMI fallback monitor (STA COM thread)
│   └── hook_manager.py        # Orchestrator + watchdog auto-restart
├── tabs/
│   ├── com_helper.py          # IShellWindows enumeration via win32com
│   ├── tab_creator.py         # 7-step keyboard sequence to create tab
│   ├── tab_history.py         # Ring buffer for closed tab paths
│   └── tab_manager.py         # Core redirection logic
├── hotkeys/
│   ├── hotkey_manager.py      # Global hotkey registration (keyboard lib)
│   └── actions.py             # toggle_hook, duplicate_tab, reopen_closed
├── ui/
│   ├── theme.py               # Dark-mode QSS stylesheet
│   ├── tray.py                # System tray icon
│   ├── main_window.py         # 5-tab PySide6 settings window
│   └── widgets/
│       ├── toggle.py          # Animated iOS-style toggle switch
│       ├── shortcut_editor.py # Click-to-capture hotkey editor
│       └── log_viewer.py      # Live log tail viewer
├── utils/
│   ├── autostart.py           # Registry Run key helper
│   └── window_utils.py        # pywin32/ctypes window helpers
└── tests/
    ├── test_config.py
    └── test_tab_history.py
```

---

## Configuration

Config is stored at `%APPDATA%\WinExplorerHook\config.json`.  
Logs are stored at `%APPDATA%\WinExplorerHook\logs\app.log` (rotating, 5 MB × 3 files).

---

## Architecture

| Layer | Technology | Purpose |
|---|---|---|
| Detection | `ctypes` SetWinEventHook | Real-time OS-level window event (primary) |
| Fallback | `wmi` Win32_Process | Process creation watcher for robustness |
| COM enumeration | `pywin32` IShellWindows | Find existing Explorer windows + paths |
| Tab creation | PostMessage + clipboard | Ctrl+T → Ctrl+L → paste → Enter |
| Hotkeys | `keyboard` lib | Global system-wide hotkeys |
| UI | PySide6 | System tray + dark-mode settings window |
| Config | JSON | Atomic write to `%APPDATA%` |

---

## Known Limitations

1. **Windows 11 22H2+ only** for tabbed Explorer. On older builds the utility passes through (new windows open normally).
2. No official Windows API for tab creation. Keyboard simulation is the only reliable approach.
3. New windows may flash briefly (~50–150 ms) before redirect on very slow systems (configurable via initial delay in Settings → Timing).
4. The `keyboard` library may require administrator privileges for global hotkey registration.
