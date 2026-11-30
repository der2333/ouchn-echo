# -*- mode: python ; coding: utf-8 -*-
"""跨平台 PyInstaller 打包配置（支持 macOS 与 Windows）。

运行方式（macOS / Windows 通用）:
    uv run pyinstaller --clean ouchn-echo.spec

说明:
    - Playwright 内置的 PyInstaller hook 会自动收集运行所需的驱动文件（playwright/driver），
      不会打包任何浏览器内核。
    - 运行时通过 Playwright 原生 channel 自动调用用户本机的 Chrome 或 Edge。
"""

a = Analysis(
    ["run.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        "greenlet",
        "playwright.sync_api",
        "playwright._repo_version",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 排除与运行无关的打包工具及大型标准库 GUI/测试模块，减小体积
        "PyInstaller",
        "tkinter",
        "unittest",
        "pytest",
    ],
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
    name="ouchn-echo",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    # 关闭 UPX 以避免 macOS 签名失效及 Windows 杀毒软件误报
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
