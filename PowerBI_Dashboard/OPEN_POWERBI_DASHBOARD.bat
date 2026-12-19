@echo off
setlocal EnableExtensions
title MedCare BI Enterprise - Power BI Launcher
cd /d "%~dp0"

set "PBI_EXE=C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe"
set "PBIX_FILE=%~dp0MedCare_BI_Enterprise.pbix"
set "PBIP_FILE=%~dp0MedCare_BI_Enterprise.pbip"

echo ============================================================
echo   MEDCARE BI ENTERPRISE - POWER BI DASHBOARD LAUNCHER
echo ============================================================
echo.

echo [CLEANUP] Closing any hung Power BI / Analysis Services / Mashup zombie processes...
taskkill /F /IM PBIDesktop.exe >nul 2>&1
taskkill /F /IM msmdsrv.exe >nul 2>&1
taskkill /F /IM Microsoft.Mashup.Container.NetFX45.exe >nul 2>&1
taskkill /F /IM Microsoft.Mashup.Container.Loader.exe >nul 2>&1
ping -n 3 127.0.0.1 >nul

if exist "%LOCALAPPDATA%\Microsoft\Power BI Desktop\AutoRecovery" (
    del /q /f "%LOCALAPPDATA%\Microsoft\Power BI Desktop\AutoRecovery\*" >nul 2>&1
    for /d %%D in ("%LOCALAPPDATA%\Microsoft\Power BI Desktop\AutoRecovery\*") do rmdir /s /q "%%D" >nul 2>&1
)
if exist "%LOCALAPPDATA%\Microsoft\Power BI Desktop\TempSaves" (
    del /q /f "%LOCALAPPDATA%\Microsoft\Power BI Desktop\TempSaves\*" >nul 2>&1
    for /d %%D in ("%LOCALAPPDATA%\Microsoft\Power BI Desktop\TempSaves\*") do rmdir /s /q "%%D" >nul 2>&1
)

for /f "tokens=1,2" %%A in ('powershell -NoProfile -Command "$o=Get-CimInstance Win32_OperatingSystem; Write-Output ([string][math]::Round($o.FreePhysicalMemory/1024) + ' ' + [string][math]::Round($o.FreeVirtualMemory/1024))" 2^>nul') do (
    set "FREE_MB=%%A"
    set "FREE_COMMIT_MB=%%B"
)
if defined FREE_MB (
    echo [MEM] Available Physical RAM : %FREE_MB% MB
    echo [MEM] Available Commit Memory: %FREE_COMMIT_MB% MB
    if %FREE_COMMIT_MB% LSS 2500 (
        echo [WARN] Low Windows Commit Memory ^(%FREE_COMMIT_MB% MB^). If Power BI hits OutOfMemory ^(0x8007000e^), restart OneDrive / close extra browser tabs.
        echo.
    )
)

REM Keep WebView2 lightweight on 8 GB systems
set "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--renderer-process-limit=2 --disable-gpu-sandbox"

if not exist "%PBI_EXE%" goto :no_pbi

if exist "%PBIX_FILE%" goto :open_pbix
if exist "%PBIP_FILE%" goto :open_pbip

echo [ERROR] Neither MedCare_BI_Enterprise.pbix nor MedCare_BI_Enterprise.pbip was found in:
echo "%~dp0"
pause
exit /b 1

:open_pbix
echo [OK] Opening Power BI Dashboard: "%PBIX_FILE%"
start "" "%PBI_EXE%" "%PBIX_FILE%"
exit /b 0

:open_pbip
echo [INFO] MedCare_BI_Enterprise.pbix is not saved yet.
echo [OK] Opening MedCare BI Enterprise Power BI Project: "%PBIP_FILE%"
echo [TIP] Once Power BI Desktop finishes loading, click File ^> Save As ^> MedCare_BI_Enterprise.pbix
start "" "%PBI_EXE%" "%PBIP_FILE%"
exit /b 0

:no_pbi
echo [ERROR] Microsoft Power BI Desktop was not found at:
echo "%PBI_EXE%"
echo Please install Microsoft Power BI Desktop or open MedCare_BI_Enterprise.pbip manually.
pause
exit /b 1
