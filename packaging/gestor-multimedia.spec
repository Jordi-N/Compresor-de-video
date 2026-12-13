# -*- mode: python ; coding: utf-8 -*-
# Construir:  pyinstaller --noconfirm packaging/gestor-multimedia.spec
# Antes:      python scripts/get_tools.py   (mete ffmpeg / dovi_tool / MKVToolNix en ./herramientas)
import os
import sys

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
WIN = sys.platform == "win32"
NAME = "Gestor multimedia" if WIN else "gestor-multimedia"

binaries, datas = [], [(os.path.join(ROOT, "assets"), "assets")]
tools = os.path.join(ROOT, "herramientas")
for dirpath, _, files in os.walk(tools):
    for f in files:
        rel = os.path.relpath(dirpath, ROOT)
        is_bin = f.endswith(".exe") or "." not in f
        (binaries if is_bin else datas).append((os.path.join(dirpath, f), rel))

a = Analysis(
    [os.path.join(ROOT, "app.py")],
    pathex=[ROOT],
    binaries=binaries,
    datas=datas,
    excludes=["PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtPdf", "PySide6.Qt3DCore",
              "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtMultimedia", "tkinter"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=NAME,
    console=False,
    upx=False,
    icon=os.path.join(ROOT, "assets", "icon.ico") if WIN else None,
)
# Windows: un .exe de ventana no escribe en la consola, así que la CLI va en otro .exe de consola.
# En Linux el mismo binario sirve para las dos cosas.
extra = [EXE(pyz, a.scripts, [], exclude_binaries=True, name="gestor-multimedia-cli", console=True, upx=False,
             icon=os.path.join(ROOT, "assets", "icon.ico"))] if WIN else []
coll = COLLECT(exe, *extra, a.binaries, a.datas, upx=False, name=NAME)
