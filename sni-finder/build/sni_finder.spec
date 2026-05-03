# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

# Collect web files
web_files = []
web_dir = os.path.join(os.path.dirname(SPEC), 'web')
for f in os.listdir(web_dir):
    web_files.append((os.path.join(web_dir, f), 'web'))

a = Analysis(
    ['../app/main.py'],
    pathex=[os.path.dirname(SPEC)],
    binaries=[],
    datas=[
        ('../server.py', '.'),
        *web_files,
    ],
    hiddenimports=[
        'flask',
        'flask.json',
        'webview',
        'webview.platforms.winforms',
        'webview.platforms.gtk',
        'webview.platforms.cocoa',
        'clr_loader',
        'engineio',
        'engineio.async_drivers',
        'jinja2',
        'werkzeug',
        'click',
        'itsdangerous',
        'ssl',
        'socket',
        'threading',
        'subprocess',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name='SNI-Finder',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,   # set True for debugging
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
