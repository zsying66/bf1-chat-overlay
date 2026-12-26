@echo off
setlocal EnableDelayedExpansion
set "PY="
set "PYW="
set "PY_BUNDLED=0"
if exist "%~dp0runtime\python\pythonw.exe" (
  set "PY=%~dp0runtime\python\python.exe"
  set "PYW=%~dp0runtime\python\pythonw.exe"
  set "PY_BUNDLED=1"
  goto :done
)
for /f "delims=" %%i in ('where python.exe 2^>nul') do if not defined PY set "PY=%%i"
for /f "delims=" %%i in ('where pythonw.exe 2^>nul') do if not defined PYW set "PYW=%%i"
if not defined PY if defined PYW set "PY=!PYW:pythonw.exe=python.exe!"
if not defined PY (
  for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if not defined PY if exist "%%~D\python.exe" set "PY=%%~D\python.exe"
)
if not defined PY (
  for /d %%D in ("%ProgramFiles%\Python3*") do if not defined PY if exist "%%~D\python.exe" set "PY=%%~D\python.exe"
)
if not defined PY (
  for /d %%D in ("C:\Python3*") do if not defined PY if exist "%%~D\python.exe" set "PY=%%~D\python.exe"
)
if not defined PY (
  for /f "delims=" %%i in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do if not defined PY set "PY=%%i"
)
if not defined PYW if defined PY (
  for %%D in ("!PY!") do set "PYD=%%~dpD"
  if exist "!PYD!pythonw.exe" set "PYW=!PYD!pythonw.exe"
)
if not defined PYW if defined PY set "PYW=!PY!"
:done
endlocal & set "PY=%PY%" & set "PYW=%PYW%" & set "PY_BUNDLED=%PY_BUNDLED%"
if not defined PY (
  echo [错误] 没有找到 Python 3，也没有找到内置运行库 runtime\python。
  echo 请重新解压完整的压缩包，或安装 Python 3.10 以上版本：
  echo https://www.python.org/downloads/
  start "" "https://www.python.org/downloads/"
  exit /b 1
)
exit /b 0
