@echo off
chcp 65001 >nul
cd /d "%~dp0"
call "%~dp0_find_python.bat"
if errorlevel 1 (
  if "%~1"=="" pause
  exit /b 1
)
"%PY%" "%~dp0uninstall.py" %*
if "%~1"=="" pause
exit /b 0
