@echo off
setlocal
title Oblivion Atlas - Local guide builder
cd /d "%~dp0"
echo First build your Classic catalog in Atlas. This step adds loot, People
echo and Cities using your local game and about 350 MB from UESP archives.
echo It may take several minutes. The optional Prima PDF stays on this PC.
echo.
"App\runtime\python.exe" -I -B -u -m tools.community
if errorlevel 1 (
  echo Guide import did not finish. Check your catalog and connection and try again.
  pause
  exit /b 1
)
pause
