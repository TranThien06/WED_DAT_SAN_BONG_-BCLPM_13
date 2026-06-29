@echo off
title SportField Backend Server
echo ==============================================
echo   STARTING SPORTFIELD FASTAPI BACKEND SERVER  
echo ==============================================
echo.
cd /d "%~dp0"
python server.py
if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Failed to start the server. Make sure Python is installed and in PATH.
)
pause
