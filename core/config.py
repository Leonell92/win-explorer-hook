"""
core/config.py
--------------
Application configuration — dataclass-backed, JSON-persisted under
%APPDATA%\WinExplorerHook\config.json.

Usage:
    from core.config import AppConfig
    cfg = AppConfig.load()
    cfg.hook_enabled = False
    cfg.save()
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from core.constants import (
    APP_DATA_SUBDIR,
    DEFAULT_INITIAL_DELAY_MS,
    TAB_HISTORY_MAX,
    TAB_OPEN_DELAY_MS,
    ADDRESS_BAR_DELAY_MS,
    PASTE_DELAY_MS,
)
from core.logger import get_logger

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Config file location
# ---------------------------------------------------------------------------
_CONFIG_DIR  = Path(os.environ.get("APPDATA", "~")) / APP_DATA_SUBDIR
_CONFIG_FILE = _CONFIG_DIR / "config.json"


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class HotkeyConfig:
    """Keyboard shortcut strings in the format accepted by the keyboard lib."""
    toggle_hook:     str = "ctrl+shift+h"
    duplicate_tab:   str = "ctrl+shift+d"
    reopen_closed:   str = "ctrl+shift+t"


@dataclass
class TimingConfig:
    """Timing tweaks (milliseconds) for the tab-creation sequence."""
    initial_delay_ms:  int = DEFAULT_INITIAL_DELAY_MS
    tab_open_delay_ms: int = TAB_OPEN_DELAY_MS
    address_bar_delay_ms: int = ADDRESS_BAR_DELAY_MS
    paste_delay_ms:    int = PASTE_DELAY_MS


@dataclass
class AppConfig:
    # Core behaviour
    hook_enabled:       bool = True
    reuse_existing_tab: bool = True   # switch focus if path already open as tab
    autostart:          bool = False

    # Sub-configs
    hotkeys: HotkeyConfig  = field(default_factory=HotkeyConfig)
    timing:  TimingConfig   = field(default_factory=TimingConfig)

    # UI state
    window_geometry: dict[str, int] = field(default_factory=dict)

    # Closed-tab history (persisted paths, most-recent last)
    closed_tab_history: list[str] = field(default_factory=list)

    # ---------------------------------------------------------------------------
    # Persistence
    # ---------------------------------------------------------------------------
    @classmethod
    def load(cls) -> "AppConfig":
        """Load config from disk. Returns defaults if file is missing/corrupt."""
        try:
            _CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            if _CONFIG_FILE.exists():
                raw = json.loads(_CONFIG_FILE.read_text(encoding="utf-8"))
                return cls._from_dict(raw)
        except Exception as exc:
            log.warning("Could not load config (%s) — using defaults.", exc)
        return cls()

    def save(self) -> None:
        """Persist current config to disk atomically."""
        try:
            _CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            tmp = _CONFIG_FILE.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(self._to_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            tmp.replace(_CONFIG_FILE)
            log.debug("Config saved to %s", _CONFIG_FILE)
        except Exception as exc:
            log.error("Failed to save config: %s", exc)

    # ---------------------------------------------------------------------------
    # Serialisation helpers
    # ---------------------------------------------------------------------------
    def _to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d

    @classmethod
    def _from_dict(cls, d: dict[str, Any]) -> "AppConfig":
        cfg = cls()
        cfg.hook_enabled       = bool(d.get("hook_enabled",       cfg.hook_enabled))
        cfg.reuse_existing_tab = bool(d.get("reuse_existing_tab", cfg.reuse_existing_tab))
        cfg.autostart          = bool(d.get("autostart",          cfg.autostart))
        cfg.window_geometry    = dict(d.get("window_geometry",    {}))
        cfg.closed_tab_history = list(d.get("closed_tab_history", []))

        if hk := d.get("hotkeys"):
            cfg.hotkeys = HotkeyConfig(
                toggle_hook=hk.get("toggle_hook",     cfg.hotkeys.toggle_hook),
                duplicate_tab=hk.get("duplicate_tab", cfg.hotkeys.duplicate_tab),
                reopen_closed=hk.get("reopen_closed", cfg.hotkeys.reopen_closed),
            )
        if tm := d.get("timing"):
            cfg.timing = TimingConfig(
                initial_delay_ms=int(tm.get("initial_delay_ms",  cfg.timing.initial_delay_ms)),
                tab_open_delay_ms=int(tm.get("tab_open_delay_ms", cfg.timing.tab_open_delay_ms)),
                address_bar_delay_ms=int(tm.get("address_bar_delay_ms", cfg.timing.address_bar_delay_ms)),
                paste_delay_ms=int(tm.get("paste_delay_ms", cfg.timing.paste_delay_ms)),
            )
        return cfg
