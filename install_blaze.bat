@echo off
setlocal

echo === Blaze Image System - Data Setup ===

python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Install it from https://www.python.org/downloads/windows/
    pause
    exit /b
)

set BLAZE=%APPDATA%\BlazeImageSystem

echo Creating directories...
mkdir "%BLAZE%\jobs" "%BLAZE%\logs" "%BLAZE%\config" "%BLAZE%\previews" 2>nul

echo Creating default config...
if not exist "%BLAZE%\config\blaze_config.json" (
    > "%BLAZE%\config\blaze_config.json" echo {
    >>"%BLAZE%\config\blaze_config.json" echo   "comfyui_path": "C:\\BlazeImageSystem\\ComfyUI",
    >>"%BLAZE%\config\blaze_config.json" echo   "default_sampler": "euler",
    >>"%BLAZE%\config\blaze_config.json" echo   "default_steps": 20
    >>"%BLAZE%\config\blaze_config.json" echo }
)

echo Done. Blaze data root is at: %BLAZE%
pause
