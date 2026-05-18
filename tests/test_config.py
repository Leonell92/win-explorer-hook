"""
tests/test_config.py
--------------------
Unit tests for core/config.py — load/save round-trip.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

import pytest
from core.config import AppConfig, HotkeyConfig, TimingConfig


def test_defaults():
    cfg = AppConfig()
    assert cfg.hook_enabled is True
    assert cfg.reuse_existing_tab is True
    assert cfg.autostart is False
    assert isinstance(cfg.hotkeys, HotkeyConfig)
    assert isinstance(cfg.timing, TimingConfig)


def test_round_trip(tmp_path, monkeypatch):
    # Redirect config dir to tmp
    monkeypatch.setenv("APPDATA", str(tmp_path))
    # Re-import so constants pick up new APPDATA
    import importlib, core.config as cc
    importlib.reload(cc)

    cfg = cc.AppConfig()
    cfg.hook_enabled = False
    cfg.hotkeys.toggle_hook = "ctrl+alt+h"
    cfg.save()

    loaded = cc.AppConfig.load()
    assert loaded.hook_enabled is False
    assert loaded.hotkeys.toggle_hook == "ctrl+alt+h"


def test_load_corrupt_returns_defaults(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    import importlib, core.config as cc
    importlib.reload(cc)

    cfg_dir = tmp_path / "WinExplorerHook"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "config.json").write_text("not valid json")

    loaded = cc.AppConfig.load()
    assert loaded.hook_enabled is True   # defaults
