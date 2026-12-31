@echo off
title Sammaynay Pharma Server
cd /d "%~dp0"
echo ========================================================
echo   Starting Sammaynay Pharma - Bpair Cotton Server...
echo ========================================================
echo.
echo Opening website at: http://127.0.0.1:8000
echo Opening admin dashboard at: http://127.0.0.1:8000/admin
echo.
start "" "http://127.0.0.1:8000"
python run.py
pause
