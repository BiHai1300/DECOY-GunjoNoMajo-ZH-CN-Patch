@echo off
chcp 65001 >nul
title DECOY 群青の魔女 简体中文化补丁
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 没有找到 Python，请先安装 Python 3.10 或更高版本：
    echo        https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist "data\MiSans-Regular.ttf" (
    echo 首次使用，需要先获取 MiSans 字体...
    python tools\fetch_font.py
    if errorlevel 1 (
        echo [错误] 字体获取失败，请检查网络后重试。
        pause
        exit /b 1
    )
)

python patcher_gui.py
pause
