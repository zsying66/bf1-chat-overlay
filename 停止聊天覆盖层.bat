@echo off
cd /d "%~dp0"
if exist "overlay.pid" (
  set /p OPID=<overlay.pid
  taskkill /F /PID %OPID% >nul 2>&1
  del "overlay.pid" >nul 2>&1
)
wmic process where "commandline like '%%%%overlay.py%%%%'" call terminate >nul 2>&1
del "overlay.pid" >nul 2>&1
exit