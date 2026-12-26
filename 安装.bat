@echo off
chcp 65001 >nul
cd /d "%~dp0"
call "%~dp0_find_python.bat"
if errorlevel 1 (
  if "%~1"=="" pause
  exit /b 1
)
echo [BF1 聊天覆盖层 · 安装]
echo 使用 Python: "%PY%"
"%PY%" -c "import pypinyin, PIL, winsdk, numpy" >nul 2>nul
if errorlevel 1 (
  if "%PY_BUNDLED%"=="1" (
    echo [错误] 内置运行库缺少依赖，请重新解压完整的压缩包。
    pause
    exit /b 1
  ) else (
    echo 正在安装依赖 pypinyin / pillow / winsdk / numpy ...
    "%PY%" -m pip install --quiet pypinyin pillow winsdk numpy
  )
)
"%PY%" "%~dp0setup_reg.py"
start "" "%PYW%" "%~dp0watcher.py"
echo 完成：已设置开机自启，并启动后台监听（游戏启动时会自动带出覆盖层）。
if "%~1"=="" pause
exit /b 0
