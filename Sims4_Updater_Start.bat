@echo off
chcp 65001 >nul
title Sims 4 Mod-Updater
cd /d "C:\Sims4Updater"

echo ========================================================
echo   SIMS 4 MOD-UPDATER (VOLLAUTOMATISCH)
echo ========================================================
echo.

tasklist /FI "IMAGENAME eq TS4_x64.exe" 2>NUL | find /I /N "TS4_x64.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo [WARNUNG] Die Sims 4 laeuft gerade!
    echo Bitte schliesse das Spiel zuerst, damit Dateien nicht gesperrt sind.
    pause
    exit /b
)

echo [1/4] Erfasse aktuelle Mod-Ordner aus dem Sims-4-Verzeichnis...
py .\export_mods.py

echo.
echo [2/4] Suche und lade Mod-Updates herunter...
py .\update_mods.py

echo.
echo [3/4] Entpacke und installiere heruntergeladene Updates...
py .\apply_updates.py

echo.
echo [4/4] Oeffne Uebersicht fuer manuelle Pruefung...
if exist "Manuell_Pruefen.html" start "" "Manuell_Pruefen.html"

echo.
echo ========================================================
echo   ALLE SCHRITTE ABGESCHLOSSEN!
echo ========================================================
pause
