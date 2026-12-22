# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Aqim Overlay (standalone Windows build, no Python required)."""

from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
PKG = ROOT / "aqim_overlay"

a = Analysis(
    [str(PKG / "main.py")],
    pathex=[str(ROOT), str(PKG)],
    binaries=[],
    datas=[
        (str(PKG / "web"), "web"),
        (str(PKG / "assets"), "assets"),
    ],
    hiddenimports=[
        "aqim_overlay",
        "aqim_overlay.config",
        "aqim_overlay.discord_rpc",
        "aqim_overlay.island",
        "aqim_overlay.live_server",
        "aqim_overlay.main",
        "aqim_overlay.overlay_widget",
        "aqim_overlay.prayer_times",
        "aqim_overlay.sound",
        "aqim_overlay.updater",
        "aqim_overlay.version",
        "aqim_overlay.web_window",
        "aqim_overlay.win32_overlay",
        "PySide6.QtWebChannel",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "tzdata",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "customtkinter",
        "numpy",
        "PIL",
        "flask",
        "sqlalchemy",
        "pytest",
        "pywebview",
        "pynput",
        "mss",
        "bs4",
        "PySide6.Qt3DCore",
        "PySide6.Qt3DRender",
        "PySide6.QtCharts",
        "PySide6.QtDataVisualization",
        "PySide6.QtGraphs",
        "PySide6.QtMultimedia",
        "PySide6.QtPdf",
        "PySide6.QtQuick3D",
        "PySide6.QtSensors",
        "PySide6.QtSerialPort",
        "PySide6.QtSql",
        "PySide6.QtSvgWidgets",
        "PySide6.QtTest",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AqimOverlay",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(PKG / "assets" / "aqim.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="AqimOverlay",
)
