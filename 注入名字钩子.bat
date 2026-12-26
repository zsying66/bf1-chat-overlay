@echo off
chcp 65001 >nul
cd /d "%~dp0"
call "%~dp0_find_python.bat"
if errorlevel 1 (
  pause
  exit /b 1
)
"%PY%" "%~dp0inject_name_hook.py"
pause
