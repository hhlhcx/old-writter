@echo off
chcp 65001 >nul
title Writter

echo ============================================
echo   Writter - AI Novel Writing Tool
echo ============================================
echo.

set "ROOT=%~dp0"
set "EXE=%ROOT%frontend\src-tauri\target\release\writter.exe"

:: Pick the right Python (Anaconda has all deps installed)
set "PYTHON=%USERPROFILE%\Desktop\resource\anaconda\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"

:: Check if backend is already running
curl -s http://localhost:18237/health >nul 2>&1
if %errorlevel%==0 (
    echo [OK] Backend already running at http://localhost:18237
    goto :OPEN
)

echo [..] Starting backend...
start "Writter Backend" cmd /k "cd /d %ROOT% && "%PYTHON%" -m backend.server"
echo [..] Waiting for backend...

:WAIT_BACKEND
timeout /t 1 >nul
curl -s http://localhost:18237/health >nul 2>&1
if %errorlevel% neq 0 goto :WAIT_BACKEND
echo [OK] Backend started

:OPEN
echo.
if exist "%EXE%" (
    echo [OK] Launching Writter desktop app...
    start "" "%EXE%"
) else (
    echo [OK] Compiled exe not found, opening in browser...
    echo      http://localhost:18237
    start http://localhost:18237
)
echo.
echo Close this window to keep running in background.
echo Close the "Writter Backend" console window separately to stop the server.
