@echo off
setlocal EnableExtensions
title Hospital Data Analytics Dashboard - Stop Server
cd /d "%~dp0"

echo ============================================================
echo   HOSPITAL DATA ANALYTICS DASHBOARD - STOP SERVER
echo ============================================================
echo.

set "PID_FILE=%~dp0database\.server.pid"
set "STOPPED=0"

if not exist "%PID_FILE%" goto :check_ports

set "SERVER_PID="
set /p SERVER_PID=<"%PID_FILE%"
if not defined SERVER_PID goto :clean_pid

echo [INFO] Found recorded server PID: %SERVER_PID%
tasklist /FI "PID eq %SERVER_PID%" 2>nul | findstr /I "python" >nul 2>&1
if errorlevel 1 goto :clean_pid

taskkill /PID %SERVER_PID% /T /F >nul 2>&1
if not errorlevel 1 (
    echo [OK] Stopped Hospital Data Analytics server ^(PID %SERVER_PID%^).
    set "STOPPED=1"
)

:clean_pid
del /q "%PID_FILE%" >nul 2>&1

:check_ports
call :stop_port 5000
call :stop_port 5050
goto :summary

:stop_port
set "TARGET_PORT=%~1"
for /f "tokens=5" %%A in ('netstat -ano 2^>nul ^| findstr "LISTENING" ^| findstr ":%TARGET_PORT% "') do call :check_and_kill %%A %TARGET_PORT%
exit /b 0

:check_and_kill
set "CAND_PID=%~1"
set "CAND_PORT=%~2"
"%~dp0venv\Scripts\python.exe" -c "import urllib.request, json, sys; r=urllib.request.urlopen('http://127.0.0.1:%CAND_PORT%/health', timeout=1.5); d=json.loads(r.read().decode()); sys.exit(0 if d.get('app')=='hospital-data-analytics' else 1)" >nul 2>&1
if errorlevel 1 exit /b 0
taskkill /PID %CAND_PID% /T /F >nul 2>&1
if not errorlevel 1 (
    echo [OK] Stopped Hospital Data Analytics instance on port %CAND_PORT% ^(PID %CAND_PID%^).
    set "STOPPED=1"
)
exit /b 0

:summary
if "%STOPPED%"=="0" (
    echo [INFO] No running Hospital Data Analytics server was found on ports 5000 or 5050.
) else (
    echo.
    echo [SUCCESS] Server shutdown complete.
)
echo.
if /I not "%~1"=="--no-pause" pause
exit /b 0
