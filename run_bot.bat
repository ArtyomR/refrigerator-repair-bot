@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"

echo ==========================================
echo   Holod Master Bot - Sofia (VK + OpenRouter)
echo ==========================================
echo.

if not exist ".env" (
    echo [ERROR] .env file not found.
    echo Copy .env.example to .env and fill VK_GROUP_TOKEN, VK_GROUP_ID, OPENROUTER_API_KEY.
    echo.
    pause
    exit /b 1
)

set "PY_cmd=python"
if exist ".venv\Scripts\python.exe" set "PY_cmd=.venv\Scripts\python.exe"

echo Using Python: %PY_cmd%
echo.

"%PY_cmd%" -c "import openpyxl, requests, dotenv" >nul 2>nul
if errorlevel 1 (
    echo [INFO] Dependencies are missing. Installing from requirements.txt...
    "%PY_cmd%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies.
        echo.
        pause
        exit /b 1
    )
)

echo Starting bot...
echo.

"%PY_cmd%" -X utf8 main.py

if errorlevel 1 (
    echo.
    echo [ERROR] Bot stopped with an error.
) else (
    echo.
    echo Bot stopped.
)

echo.
pause
endlocal
