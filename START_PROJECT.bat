@echo off
setlocal EnableExtensions
title Hospital Data Analytics Dashboard - Server
cd /d "%~dp0"

echo ============================================================
echo   HOSPITAL DATA ANALYTICS DASHBOARD - LAUNCHER
echo ============================================================
echo [INFO] Working Directory: "%CD%"
echo.

REM ------------------------------------------------------------
REM 1. Check virtual environment or global Python
REM ------------------------------------------------------------
set "VENV_PY=%~dp0venv\Scripts\python.exe"

if exist "%VENV_PY%" goto :have_venv

echo [INFO] Virtual environment not found. Checking global Python...
python --version >nul 2>&1
if errorlevel 1 goto :no_python

echo [INFO] Creating virtual environment in venv...
python -m venv "%~dp0venv"
if errorlevel 1 goto :venv_fail

:have_venv
echo [OK] Using virtual environment Python: "%VENV_PY%"
if exist "%~dp0venv\Scripts\activate.bat" call "%~dp0venv\Scripts\activate.bat"

"%VENV_PY%" --version >nul 2>&1
if errorlevel 1 goto :venv_broken

REM ------------------------------------------------------------
REM 2. Verify dependencies and install missing ones if needed
REM ------------------------------------------------------------
"%VENV_PY%" -c "import flask, pandas, numpy, matplotlib, seaborn, sqlalchemy, openpyxl, reportlab, werkzeug" >nul 2>&1
if not errorlevel 1 goto :deps_ok

echo [INFO] Installing missing dependencies from requirements.txt...
"%VENV_PY%" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 goto :pip_fail

:deps_ok
echo [OK] All Python dependencies verified.

REM ------------------------------------------------------------
REM 3. Ensure sample dataset exists
REM ------------------------------------------------------------
if exist "%~dp0hospital_dataset.csv" goto :dataset_ok
echo [INFO] Sample dataset missing. Generating hospital_dataset.csv...
"%VENV_PY%" "%~dp0generate_dataset.py"
if errorlevel 1 goto :dataset_fail

:dataset_ok
echo [OK] Sample dataset ready.

REM ------------------------------------------------------------
REM 4. Check port 5000 & avoid launching duplicate instances
REM ------------------------------------------------------------
set "APP_PORT=5000"

"%VENV_PY%" -c "import urllib.request, json, sys; r=urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=1.5); d=json.loads(r.read().decode()); sys.exit(0 if d.get('app')=='hospital-data-analytics' else 1)" >nul 2>&1
if not errorlevel 1 goto :already_running_5000

netstat -ano | findstr "LISTENING" | findstr ":5000 " >nul 2>&1
if errorlevel 1 goto :start_server

echo [WARN] Port 5000 is currently occupied by another application.
set "APP_PORT=5050"

"%VENV_PY%" -c "import urllib.request, json, sys; r=urllib.request.urlopen('http://127.0.0.1:5050/health', timeout=1.5); d=json.loads(r.read().decode()); sys.exit(0 if d.get('app')=='hospital-data-analytics' else 1)" >nul 2>&1
if not errorlevel 1 goto :already_running_5050

:start_server
set "PORT=%APP_PORT%"
set "TARGET_URL=http://127.0.0.1:%APP_PORT%"

echo.
echo [INFO] Starting Flask server on %TARGET_URL% ...
echo [INFO] Demo Login: Username = admin  ^|  Password = admin123
echo [INFO] Waiting for server to become ready before opening browser...
echo.

REM Launch a lightweight readiness waiter that opens Chrome or default browser once /health returns 200
start "" /min "%VENV_PY%" "%~dp0open_browser.py" "%TARGET_URL%"

echo ============================================================
echo   SERVER LOGS (Keep this window open while using dashboard)
echo ============================================================
"%VENV_PY%" "%~dp0app.py"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
    echo [ERROR] Flask server exited unexpectedly with code %EXIT_CODE%.
    echo Review the error traceback printed above.
) else (
    echo [INFO] Flask server stopped cleanly.
)
pause
exit /b %EXIT_CODE%

:already_running_5000
set "TARGET_URL=http://127.0.0.1:5000"
goto :already_running_msg

:already_running_5050
set "TARGET_URL=http://127.0.0.1:5050"

:already_running_msg
echo.
echo [SUCCESS] Hospital Data Analytics Dashboard is ALREADY running at %TARGET_URL%
echo [INFO] Opening existing dashboard in your browser without starting a duplicate server...
"%VENV_PY%" "%~dp0open_browser.py" "%TARGET_URL%"
echo.
pause
exit /b 0

:no_python
echo [ERROR] Python is not installed or not added to Windows PATH.
echo Please install Python 3.10+ from https://www.python.org/downloads/
echo Make sure "Add Python to PATH" is checked during installation.
pause
exit /b 1

:venv_fail
echo [ERROR] Failed to create virtual environment in "%~dp0venv".
pause
exit /b 1

:venv_broken
echo [ERROR] The virtual environment Python interpreter failed to execute:
echo "%VENV_PY%"
echo Try deleting the venv folder and running INSTALL.bat.
pause
exit /b 1

:pip_fail
echo [ERROR] Failed to install required Python packages from requirements.txt.
echo Please verify your internet connection and run INSTALL.bat.
pause
exit /b 1

:dataset_fail
echo [ERROR] Failed to generate hospital_dataset.csv.
pause
exit /b 1
