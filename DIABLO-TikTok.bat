@echo off
title DIABLO - TikTok Analiz
cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
    echo Python bulunamadi. Python'u yukleyip tekrar deneyin.
    pause
    exit /b 1
)

start "" /b python "%~dp0tiktok_analyzer.py" --serve --port 8080
timeout /t 2 /nobreak >nul
start "" "http://127.0.0.1:8080"
