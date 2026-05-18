"""
utils/autostart.py
------------------
Read / write the Windows registry Run key to control auto-start.

Key: HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run\\WinExplorerHook
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import winreg

from core.constants import APP_NAME
from core.logger import get_logger

log = get_logger(__name__)

_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_VALUE_NAME = APP_NAME


def _get_exe_path() -> str:
    """Return the path to launch on startup.

    Always resolves to main.py at the project root regardless of how
    the interpreter was invoked (e.g. ``python -c ...``).
    """
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve())
    main_py = Path(__file__).resolve().parent.parent / "main.py"
    return f'"{sys.executable}" "{main_py}"'


def set_autostart(enabled: bool) -> None:
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            _RUN_KEY,
            0,
            winreg.KEY_SET_VALUE,
        )
        with key:
            if enabled:
                path = _get_exe_path()
                winreg.SetValueEx(key, _VALUE_NAME, 0, winreg.REG_SZ, path)
                log.info("Autostart enabled -> %s", path)
            else:
                try:
                    winreg.DeleteValue(key, _VALUE_NAME)
                    log.info("Autostart disabled.")
                except FileNotFoundError:
                    pass
    except Exception as exc:
        log.error("Failed to set autostart: %s", exc)


def is_autostart_enabled() -> bool:
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            _RUN_KEY,
            0,
            winreg.KEY_READ,
        )
        with key:
            winreg.QueryValueEx(key, _VALUE_NAME)
            return True
    except FileNotFoundError:
        return False
    except Exception as exc:
        log.warning("Could not read autostart key: %s", exc)
        return False
