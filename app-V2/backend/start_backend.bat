@echo off
echo ===========================================
echo 🚀 Starting Python Backend Server
echo ===========================================

REM Step 1: Activate virtual environment
echo Activating virtual environment...
call .venv\Scripts\activate

REM Step 2: Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Step 3: Install dependencies
echo Installing required packages...
python -m pip install -r requirements.txt

REM Step 4: Run the app
echo Starting backend server...
python app.py

echo ===========================================
echo ✅ Backend is running on http://localhost:5000
echo Press CTRL+C to stop the server
echo ===========================================

pause
