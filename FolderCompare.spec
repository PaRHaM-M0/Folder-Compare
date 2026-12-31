# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec — Windows x64 onedir build (see build.bat)."""

block_cipher = None

datas = [
    ("assets/fonts", "assets/fonts"),
    ("assets/icons", "assets/icons"),
    ("assets/icon.png", "assets"),
    ("assets/icon.ico", "assets"),
    ("assets/icon.svg", "assets"),
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Heavy PySide6 Addons this app never imports (belt & braces: they
        # are already kept out by installing PySide6-Essentials only).
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
        "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets",
        "PySide6.QtCharts", "PySide6.QtDataVisualization",
        "PySide6.QtQuick", "PySide6.QtQuickWidgets", "PySide6.QtQml",
        "PySide6.QtPdf", "PySide6.QtPdfWidgets",
        "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.Qt3DInput",
        "PySide6.Qt3DLogic", "PySide6.Qt3DExtras", "PySide6.Qt3DAnimation",
        "PySide6.QtPositioning", "PySide6.QtRemoteObjects",
        "PySide6.QtWebChannel", "PySide6.QtNetworkAuth",
        "PySide6.QtSpatialAudio", "PySide6.QtTextToSpeech",
        "PySide6.QtBluetooth", "PySide6.QtNfc", "PySide6.QtSensors",
        "PySide6.QtSerialBus", "PySide6.QtSerialPort", "PySide6.QtGraphs",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
# Drop any heavy unused Qt binaries/datas that hooks may have collected
# (e.g. QtWebEngineCore.dll on Windows when the full Addons are present).
_UNUSED_QT = (
    "webengine", "multimedia", "charts", "datavisualization", "quick",
    "qml", "pdf", "virtualkeyboard", "3dcore", "3drender", "positioning",
    "remoteobjects", "webchannel", "networkauth", "spatialaudio",
    "texttospeech", "bluetooth", "nfcplugin", "sensors", "serialbus",
    "serialport", "graphs",
)
a.binaries = [b for b in a.binaries if not any(x in b[0].lower() for x in _UNUSED_QT)]
a.datas = [d for d in a.datas if not any(x in d[0].lower() for x in _UNUSED_QT)]

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FolderCompare",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version="version_info.txt",
    icon="assets/icon.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="FolderCompare",
)
