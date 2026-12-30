@echo off
title Codex API Proxy

echo ============================================================
echo   Codex API Proxy
echo   Author: Yang Keming (Jiaxing Nanhu University)
echo ============================================================
echo.

where python 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python not found
    echo Download: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/3] Checking Python...
python --version
echo.

echo [2/3] Installing dependencies...
cd /d "%~dp0"
pip install -r requirements.txt -q
echo Done
echo.

echo [3/3] Starting proxy...
echo.
python main.py
pause
