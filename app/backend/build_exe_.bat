@echo off
:: ===========================
:: Build EXE for FastAPI + React
:: ===========================

cd /d "C:\Guru\Study\python\app\backend"

:: Upgrade pip and install dependencies
python -m pip install --upgrade pip setuptools wheel
python -m pip install fastapi uvicorn python-multipart pyinstaller whisper openai --upgrade

:: Clean old PyInstaller artifacts
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist app.spec del app.spec

:: Check frontend build folder exists
if not exist frontend_build (
    echo ❌ React frontend_build folder not found!
    pause
    exit /b
)

:: Build EXE (frontend_build copied as build inside EXE)
python -m PyInstaller --onefile --add-data "frontend_build;build" --add-data "uploads;uploads" app.py

if exist dist\app.exe (
    echo.
    echo ✅ EXE build complete: %cd%\dist\app.exe
) else (
    echo.
    echo ❌ Build FAILED! Check errors above
)

pause
