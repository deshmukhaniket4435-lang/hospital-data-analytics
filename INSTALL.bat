@echo off
setlocal EnableExtensions
title Hospital Data Analytics Dashboard - Installer
cd /d "%~dp0"

echo ============================================================
echo   HOSPITAL DATA ANALYTICS DASHBOARD - INSTALLATION
echo ============================================================
echo.

python --version >nul 2>&1
if errorlevel 1 goto :no_python

set "VENV_PY=%~dp0venv\Scripts\python.exe"

if exist "%VENV_PY%" goto :venv_exists
echo [1/4] Creating Python virtual environment...
python -m venv "%~dp0venv"
if errorlevel 1 goto :venv_fail
goto :activate_venv

:venv_exists
echo [1/4] Virtual environment already exists.

:activate_venv
if exist "%~dp0venv\Scripts\activate.bat" call "%~dp0venv\Scripts\activate.bat"

echo [2/4] Upgrading pip...
"%VENV_PY%" -m pip install --upgrade pip

echo [3/4] Installing required packages from requirements.txt...
"%VENV_PY%" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 goto :pip_fail

"%VENV_PY%" -c "import flask, pandas, numpy, matplotlib, seaborn, sqlalchemy, openpyxl, reportlab, werkzeug" >nul 2>&1
if errorlevel 1 goto :pip_fail

if exist "%~dp0hospital_dataset.csv" goto :dataset_exists
echo [4/4] Generating initial 1200-record hospital dataset...
"%VENV_PY%" "%~dp0generate_dataset.py"
if errorlevel 1 goto :dataset_fail
goto :done

:dataset_exists
echo [4/4] Sample dataset hospital_dataset.csv already exists.

:done
echo.
echo ============================================================
echo   INSTALLATION COMPLETE!
echo   Double-click START_PROJECT.bat to launch the dashboard.
echo ============================================================
pause
exit /b 0

:no_python
echo [ERROR] Python is not installed or not added to PATH.
echo Download Python 3.10+ and check "Add Python to PATH" during setup.
pause
exit /b 1

:venv_fail
echo [ERROR] Failed to create virtual environment.
pause
exit /b 1

:pip_fail
echo [ERROR] Dependency installation failed.
pause
exit /b 1

:dataset_fail
echo [ERROR] Failed to generate hospital_dataset.csv.
pause
exit /b 1
