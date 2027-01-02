# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent

datas = [
    (str(ROOT / "dashboard"), "dashboard"),
    (str(ROOT / "hardware"), "hardware"),
    (str(ROOT / "firmware"), "firmware"),
    (str(ROOT / "media"), "media"),
    (str(ROOT / "docs"), "docs"),
    (str(ROOT / "simulation"), "simulation"),
    (str(ROOT / "desktop" / "queuesense.ico"), "desktop"),
]

# Include execution videos only when bundled explicitly (keeps core app fast & under 100MB,
# or include them in release zip alongside the exe!)
a = Analysis(
    [str(ROOT / "desktop" / "QueueSenseDesktop.py")],
    pathex=[str(ROOT / "backend")],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "serial.tools.list_ports",
        "serial.tools.list_ports_windows",
        "webview",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="QueueSense",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    icon=str(ROOT / "desktop" / "queuesense.ico") if sys.platform == "win32" else None,
    version=str(ROOT / "desktop" / "version_info.txt") if sys.platform == "win32" else None,
)
