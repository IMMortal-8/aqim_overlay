@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================================
echo   تثبيت إضافة أَقِمْ لأجهزة Mirabox N4 / Stream Dock
echo ========================================================

set "INSTALLED=0"
set "SRC=%~dp0com.nawwaf.aqim.sdPlugin"

for %%D in (
    "%APPDATA%\HotSpot\StreamDock\plugins"
    "%APPDATA%\Mirabox\StreamDock\plugins"
    "%APPDATA%\VSDinside\StreamDock\plugins"
    "%APPDATA%\Elgato\StreamDeck\Plugins"
) do (
    if exist "%%~D" (
        echo [+] Installing to: %%~D\com.nawwaf.aqim.sdPlugin
        xcopy "%SRC%" "%%~D\com.nawwaf.aqim.sdPlugin\" /E /I /Y >nul
        set "INSTALLED=1"
    )
)

if "%INSTALLED%"=="0" (
    echo [!] لم يتم العثور على مجلد Stream Dock تلقائياً.
    echo     انسخ المجلد "com.nawwaf.aqim.sdPlugin" يدوياً إلى مجلد Plugins في برنامج Mirabox.
) else (
    echo.
    echo [OK] تم التثبيت بنجاح! أعد تشغيل برنامج Mirabox Stream Dock وستجد قسم «أَقِمْ».
)
pause
