@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run scripts\setup.ps1 before the first launch.
    pause
    exit /b 1
)
set "PYTHONPATH=%CD%\backend"
set "PYTHONUTF8=1"
if not defined ATLAS_DATA set "ATLAS_DATA=%LOCALAPPDATA%\OblivionAtlasDev"
".venv\Scripts\python.exe" -m atlas.desktop
if errorlevel 1 pause
