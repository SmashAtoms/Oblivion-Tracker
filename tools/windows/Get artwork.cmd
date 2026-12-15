@echo off
setlocal
title Oblivion Atlas - Optional artwork
cd /d "%~dp0"
echo This downloads quest images from the Elder Scrolls Wiki and backdrops from Steam.
echo Internet is needed only for this step. You can stop with Ctrl+C.
echo.
set "failed=0"
"App\runtime\python.exe" -I -B -m atlas.quest_scenes
if errorlevel 1 set "failed=1"
"App\runtime\python.exe" -I -B -m atlas.scenery
if errorlevel 1 set "failed=1"
if "%failed%"=="1" (
  echo Some images are unavailable. Run this again to retry.
) else (
  echo Artwork ready. Refresh your open journal with Ctrl+F5.
)
pause
exit /b %failed%
