@echo off
title MAX Checker - Build

echo.
echo  ================================================
echo   MAX Checker - Build + Installer
echo  ================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found!
    pause
    exit /b 1
)

echo  [1/4] Installing PyInstaller...
pip install pyinstaller -q
echo  [1/4] PyInstaller OK

echo  [2/4] Installing dependencies...
pip install -r requirements.txt -q
echo  [2/4] Dependencies OK

set /p VERSION=<version.txt
echo  Version: %VERSION%

echo  [3/4] Building EXE...
echo.
pyinstaller ^
    --onefile ^
    --windowed ^
    --name "MAX Checker" ^
    --icon app_icon.ico ^
    --add-data "config.py;." ^
    --add-data "checker.py;." ^
    --add-data "max_client.py;." ^
    --add-data "parser.py;." ^
    --add-data "fio_match.py;." ^
    --add-data "proxy_pool.py;." ^
    --add-data "exporter.py;." ^
    --add-data "updater.py;." ^
    --add-data "account_pool.py;." ^
    --add-data "version.txt;." ^
    --hidden-import websockets ^
    --hidden-import aiofiles ^
    --hidden-import python_socks ^
    --hidden-import openpyxl ^
    --hidden-import PyQt6 ^
    --hidden-import PyQt6.QtCore ^
    --hidden-import PyQt6.QtGui ^
    --hidden-import PyQt6.QtWidgets ^
    gui.py

if errorlevel 1 (
    echo  [ERROR] Build failed.
    pause
    exit /b 1
)

copy config.py "dist\config.py" >nul 2>&1
copy version.txt "dist\version.txt" >nul 2>&1
if exist "dist\settings.json" del "dist\settings.json"

echo  [3/4] EXE built: dist\MAX Checker.exe

echo  [4/4] Building installer...
echo.

set ISCC=""
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set ISCC="C:\Program Files\Inno Setup 6\ISCC.exe"

if %ISCC%=="" (
    echo  [SKIP] Inno Setup not found.
) else (
    %ISCC% installer.iss
    if errorlevel 1 (
        echo  [ERROR] Installer build failed.
    ) else (
        echo  [4/4] Installer: output\MAX_Checker_Setup_v%VERSION%.exe
    )
)

echo.
echo  ================================================
echo   Done!  v%VERSION%
echo  ================================================
echo.
pause
