@echo off
cd /d "C:\Guru\Study\python\app\backend"

REM Start FastAPI server in new window
start "" python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload

REM Wait 3 seconds to let server start
timeout /t 3

REM Open browser to React frontend
start "" "http://127.0.0.1:8000"

pause
