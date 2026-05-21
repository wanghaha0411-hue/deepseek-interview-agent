@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"
echo DeepSeek Interview Agent launcher
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_agent.ps1"

echo.
echo Server exited. Press any key to close this window.
pause >nul
