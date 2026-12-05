@echo off
chcp 65001 >nul
cd /d "%~dp0.."

echo ========================================
echo   Building Aqim Overlay (EXE + Setup)
echo ========================================

python -m PyInstaller --noconfirm --clean installer\AqimOverlay.spec
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed!
    exit /b 1
)

set "ISCC="
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if defined ISCC (
    echo Building Windows Installer via Inno Setup...
    "%ISCC%" installer\AqimOverlay.iss
    if errorlevel 1 (
        echo [ERROR] Inno Setup compilation failed!
        exit /b 1
    )
    echo [OK] Installer ready in dist\installer\AqimOverlay_Setup.exe
) else (
    echo [INFO] Inno Setup not found. Standalone EXE ready in dist\AqimOverlay\AqimOverlay.exe
)
