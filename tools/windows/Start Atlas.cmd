@echo off
setlocal
title Oblivion Atlas
cd /d "%~dp0"
if not exist "App\runtime\python.exe" (
  echo Please extract the entire ZIP first. Keep the App folder with this launcher.
  pause
  exit /b 1
)
"App\runtime\python.exe" -I -B -m atlas.desktop
if errorlevel 1 (
  echo Could not start Atlas. See the message above and Read me.txt.
  pause
  exit /b 1
)
