@echo off
setlocal EnableExtensions

set "ROOT=%~dp0"
cd /d "%ROOT%"

echo ============================================
echo Blaze Image System - One Click Launcher
echo ============================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo Python was not found in PATH.
    echo Install Python from: https://www.python.org/downloads/windows/
    echo Then rerun this file.
    pause
    exit /b 1
)

echo [1/5] Updating pip...
python -m pip install --upgrade pip
if errorlevel 1 goto :pip_error

echo [2/5] Installing dependencies from requirements.txt...
python -m pip install -r requirements.txt
if errorlevel 1 goto :deps_error

echo [3/5] Initializing Blaze AppData folders and config...
if exist "%ROOT%install_blaze.bat" (
    cmd /c ""%ROOT%install_blaze.bat" < nul"
) else (
    set "BLAZE=%APPDATA%\BlazeImageSystem"
    mkdir "%BLAZE%\jobs" "%BLAZE%\logs" "%BLAZE%\config" "%BLAZE%\previews" 2>nul
)

for /f "delims=" %%I in ('python -c "from blaze_config import load_config; print(load_config().get('comfyui_path','').strip())"') do set "COMFY_PATH=%%I"

if not defined COMFY_PATH set "COMFY_PATH=C:\BlazeImageSystem\ComfyUI"

call :resolve_comfy_path

echo [4/5] Starting ComfyUI if available...
if exist "%COMFY_PATH%\ComfyUI.exe" (
    start "ComfyUI" "%COMFY_PATH%\ComfyUI.exe"
) else (
    if exist "%COMFY_PATH%\main.py" (
        start "ComfyUI" cmd /k "cd /d ""%COMFY_PATH%"" && python main.py"
    ) else (
        echo ComfyUI not found at: %COMFY_PATH%
        echo Blaze will still launch. Start ComfyUI manually if needed.
    )
)

echo [5/5] Launching Blaze app...
start "Blaze Image System" python "%ROOT%blaze_app.py"

echo.
echo Done. If ComfyUI needs extra startup time, use the "Check ComfyUI connection" button in Blaze.
exit /b 0

:pip_error
echo Failed to update pip.
pause
exit /b 1

:deps_error
echo Failed to install required Python packages.
pause
exit /b 1

:resolve_comfy_path
if exist "%COMFY_PATH%\ComfyUI.exe" exit /b 0
if exist "%COMFY_PATH%\main.py" exit /b 0

echo ComfyUI not found at saved path: %COMFY_PATH%
echo.
echo Enter your ComfyUI folder path to save it for next launch.
echo Example: C:\BlazeImageSystem\ComfyUI
echo Press Enter with no value to skip.

:comfy_prompt
set "USER_PATH="
set /p USER_PATH=ComfyUI folder: 

if "%USER_PATH%"=="" (
    echo Skipping ComfyUI auto-start for this run.
    exit /b 0
)

if not exist "%USER_PATH%" (
    echo Path does not exist.
    goto :comfy_prompt
)

if not exist "%USER_PATH%\ComfyUI.exe" if not exist "%USER_PATH%\main.py" (
    echo This folder does not look like ComfyUI.
    echo Expected ComfyUI.exe or main.py inside the folder.
    goto :comfy_prompt
)

set "COMFY_PATH=%USER_PATH%"

python -c "import json, os; from pathlib import Path; p=Path(os.environ['APPDATA'])/'BlazeImageSystem'/'config'/'blaze_config.json'; d=json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}; d['comfyui_path']=os.environ.get('COMFY_PATH',''); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=2), encoding='utf-8')"

if errorlevel 1 (
    echo Warning: Could not save comfyui_path to config.
) else (
    echo Saved comfyui_path: %COMFY_PATH%
)

exit /b 0
