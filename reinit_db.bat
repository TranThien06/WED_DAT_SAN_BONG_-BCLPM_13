@echo off
title Reset SportField Database
echo ==============================================
echo        RESETTING DATABASE TO EMPTY STATE       
echo ==============================================
echo.
cd /d "%~dp0"
python init_db.py
if %ERRORLEVEL% eq 0 (
    echo.
    echo [SUCCESS] Database was reset and cleared successfully!
) else (
    echo.
    echo [ERROR] Failed to reset database.
)
pause
