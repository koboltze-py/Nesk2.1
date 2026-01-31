# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['C:\\Users\\DRKairport\\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\\Nesk\\Nesk2\\Main\\main.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\DRKairport\\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\\Nesk\\Nesk2\\Database\\nesk.db', 'Database'), ('C:\\Users\\DRKairport\\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\\Nesk\\Nesk2\\Json', 'Json')],
    hiddenimports=['customtkinter', 'PIL._tkinter_finder', 'babel.numbers'],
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
    name='Nesk2',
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
