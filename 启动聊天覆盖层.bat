@echo off
chcp 65001 >nul
cd /d "%~dp0"
call "%~dp0_find_python.bat"
if errorlevel 1 (
  pause
  exit /b 1
)
if exist "overlay.pid" (
  set /p OPID=<overlay.pid
  taskkill /F /PID %OPID% >nul 2>&1
  del "overlay.pid" >nul 2>&1
)
start "" "%PYW%" "%~dp0overlay.py"
exit /b 0
