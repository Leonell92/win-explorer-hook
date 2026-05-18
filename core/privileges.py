"""
core/privileges.py
------------------
Admin-privilege detection, UAC elevation, and OS-version checks.
"""

import ctypes
import os
import platform
import subprocess
import sys
from pathlib import Path

from core.constants import MIN_BUILD_FOR_TABS
from core.logger import get_logger

log = get_logger(__name__)


# ---------------------------------------------------------------------------
# Admin detection
# ---------------------------------------------------------------------------

def is_admin() -> bool:
    """Return True if the current process has administrator privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except AttributeError:
        return False


def request_elevation(wait: bool = False) -> None:
    """
    Re-launch the current executable with ShellExecuteEx 'runas' verb (UAC
    prompt).  If *wait* is False the current process exits immediately after
    spawning the elevated child.
    """
    if is_admin():
        log.debug("Already running as administrator.")
        return

    script = sys.executable if getattr(sys, "frozen", False) else sys.argv[0]
    args   = " ".join(f'"{a}"' for a in sys.argv[1:])

    log.info("Requesting UAC elevation …")
    ret = ctypes.windll.shell32.ShellExecuteW(
        None,       # hwnd
        "runas",    # verb
        sys.executable,
        f'"{script}" {args}',
        None,       # working dir
        1,          # SW_NORMAL
    )
    if int(ret) <= 32:
        log.error("ShellExecuteW failed with code %s – user may have cancelled UAC.", ret)
        return

    if not wait:
        sys.exit(0)


# ---------------------------------------------------------------------------
# OS version helpers
# ---------------------------------------------------------------------------

def get_windows_build() -> int:
    """Return the Windows build number as an integer (e.g. 22621 for 22H2)."""
    try:
        ver = sys.getwindowsversion()  # type: ignore[attr-defined]
        return ver.build
    except AttributeError:
        # Non-Windows or very old Python
        return 0


def is_windows_11_22h2_or_later() -> bool:
    """
    Return True if running on Windows 11 22H2 (build 22621) or later,
    which is the minimum build that ships with tabbed File Explorer.
    """
    build = get_windows_build()
    result = build >= MIN_BUILD_FOR_TABS
    if not result:
        log.warning(
            "Tabbed Explorer not available. Current build: %d; required: %d+",
            build,
            MIN_BUILD_FOR_TABS,
        )
    return result


def os_version_display() -> str:
    """Human-readable OS version string for the UI status badge."""
    try:
        ver = sys.getwindowsversion()  # type: ignore[attr-defined]
        return f"Windows {platform.release()} build {ver.build}"
    except Exception:
        return platform.version()
