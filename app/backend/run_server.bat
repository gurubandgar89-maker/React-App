@echo off
REM Navigate to the project folder
cd /d "C:\Guru\Study\python\app\backend"

REM Start FastAPI server
python -m uvicorn app:app --reload --port 8000

pause