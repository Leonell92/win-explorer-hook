"""
core/constants.py
-----------------
Shared Windows API constants, window class names, COM GUIDs,
and application-level constants used throughout the project.
"""

import sys

# ---------------------------------------------------------------------------
# Application identity
# ---------------------------------------------------------------------------
APP_NAME = "WinExplorerHook"
APP_VERSION = "1.0.0"
APP_MUTEX_NAME = "Global\\WinExplorerHook_SingleInstance_Mutex"

# Config / log paths  (resolved at runtime in config.py / logger.py)
APP_DATA_SUBDIR = "WinExplorerHook"

# ---------------------------------------------------------------------------
# Windows Explorer window class names
# ---------------------------------------------------------------------------
EXPLORER_CABINET_CLASS = "CabinetWClass"   # Normal Explorer folder window
EXPLORER_EXPLORE_CLASS  = "ExploreWClass"  # Classic "Explore" view (rare)
EXPLORER_PROCESS_NAME   = "explorer.exe"

# ---------------------------------------------------------------------------
# WinEvent constants (used with SetWinEventHook)
# ---------------------------------------------------------------------------
EVENT_OBJECT_CREATE = 0x8000
EVENT_OBJECT_SHOW   = 0x8002
EVENT_OBJECT_FOCUS  = 0x8005
WINEVENT_OUTOFCONTEXT   = 0x0000
WINEVENT_SKIPOWNPROCESS = 0x0002
OBJID_WINDOW = 0x0000

# ---------------------------------------------------------------------------
# Windows message constants
# ---------------------------------------------------------------------------
WM_CLOSE    = 0x0010
WM_KEYDOWN  = 0x0100
WM_KEYUP    = 0x0101
WM_CHAR     = 0x0102

# Virtual key codes
VK_CONTROL = 0x11
VK_SHIFT   = 0x10
VK_T       = 0x54
VK_L       = 0x4C
VK_V       = 0x56
VK_W       = 0x57
VK_RETURN  = 0x0D
VK_ESCAPE  = 0x1B

# ShowWindow constants
SW_HIDE     = 0
SW_SHOW     = 5
SW_RESTORE  = 9
SW_MINIMIZE = 6

# SetWindowPos flags
SWP_NOSIZE     = 0x0001
SWP_NOMOVE     = 0x0002
SWP_NOZORDER   = 0x0004
HWND_TOP       = 0

# ---------------------------------------------------------------------------
# COM GUIDs (as string form for win32com / ctypes)
# ---------------------------------------------------------------------------
CLSID_SHELL_WINDOWS = "{9BA05972-F6A8-11CF-A442-00A0C90A8F39}"
IID_ISHELL_WINDOWS  = "{85CB6900-4D95-11CF-960C-0080C7F4EE85}"

# ---------------------------------------------------------------------------
# Minimum OS build for tabbed Explorer (Windows 11 22H2, build 22621)
# ---------------------------------------------------------------------------
MIN_BUILD_FOR_TABS = 22621

# ---------------------------------------------------------------------------
# Timing constants (milliseconds)
# ---------------------------------------------------------------------------
DEFAULT_INITIAL_DELAY_MS = 120   # Wait before hiding new window
TAB_OPEN_DELAY_MS        = 80    # After Ctrl+T before Ctrl+L
ADDRESS_BAR_DELAY_MS     = 50    # After Ctrl+L before pasting
PASTE_DELAY_MS           = 40    # After paste before Enter
HOOK_WATCHDOG_INTERVAL_S = 5     # How often to check hook health
MAX_HOOK_FAILURES        = 3     # Before falling back to WMI

# Debounce window: ignore duplicate HWND events within this window
DEBOUNCE_MS = 500

# Tab history capacity
TAB_HISTORY_MAX = 64
