# -*- mode: python ; coding: utf-8 -*-
"""
WinExplorerHook.spec
PyInstaller packaging specification.

Build with:  pyinstaller WinExplorerHook.spec
"""

import sys
from pathlib import Path

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[],
    hiddenimports=[
        'win32com.client',
        'win32com.shell',
        'win32com.shell.shell',
        'pywintypes',
        'wmi',
        'pythoncom',
        'win32api',
        'win32con',
        'win32gui',
        'win32process',
        'keyboard',
        'psutil',
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='WinExplorerHook',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # No console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # Embed a UAC manifest that requests asInvoker (no auto-elevation)
    uac_admin=False,
    uac_uiaccess=False,
    icon=None,              # Add path to .ico here when available
)
