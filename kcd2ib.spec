# -*- mode: python ; coding: utf-8 -*-

import datetime
_build_date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
with open("build_info.py", "w") as _f:
    _f.write(f'BUILD_DATE = "{_build_date}"\n')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('settings.py', '.'), ('icon.ico', '.'), ('icon_image.jpeg', '.')],
    hiddenimports=[],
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
    name='kcd2ib',
    icon='icon.ico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
