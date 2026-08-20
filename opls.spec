# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for a one-file opls binary."""

from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = collect_all("textual")
rich_datas, rich_binaries, rich_hidden = collect_all("rich")
datas += rich_datas
binaries += rich_binaries
hiddenimports += rich_hidden

a = Analysis(
    ["src/opls/__main__.py"],
    pathex=["src"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports + [
        "opls",
        "opls.app",
        "opls.cli",
        "opls.config",
        "opls.documents",
        "opls.widgets",
        "opls.widgets.file_browser",
        "opls.widgets.tab_bar",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="opls",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
