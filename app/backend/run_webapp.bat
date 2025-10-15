@echo off
:: ===========================
:: FastAPI + React EXE Build
:: ===========================

cd /d "C:\Guru\Study\python\app\backend"

echo 🔧 Upgrading pip, setuptools, and wheel...
python -m pip install --upgrade pip setuptools wheel

echo 🔧 Installing required packages...
python -m pip install fastapi uvicorn python-multipart pyinstaller whisper openai --upgrade

echo 🔧 Cleaning old builds...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist app.spec del app.spec

echo 🔧 Verifying React build folder...
if not exist frontend_build (
    echo ❌ React build folder "frontend_build" not found!
    pause
    exit /b
)

echo 🔧 Building EXE with PyInstaller...
python -m PyInstaller --onefile ^
    --add-data "frontend_build;build" ^
    --add-data "uploads;uploads" ^
    app.py

if exist dist\app.exe (
    echo.
    echo ✅ EXE build complete: %cd%\dist\app.exe
) else (
    echo.
    echo ❌ Build failed! Check errors above.
)

pause
