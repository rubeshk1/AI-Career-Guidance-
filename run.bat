@echo off
title AI Career Guidance ^& Skill Gap Analyzer
cd /d "%~dp0"

echo ========================================================
echo   AI Career Guidance ^& Skill Gap Analyzer
echo ========================================================
echo.
echo Starting server at http://127.0.0.1:5000
echo Keep this window open while using the app.
echo Press Ctrl+C to stop the server.
echo.

REM Open the browser after 2 seconds
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:5000"

python app.py
if errorlevel 1 (
    echo.
    echo [ERROR] Could not start the app.
    echo Make sure Python is installed and run: pip install Flask Werkzeug requests
)
pause
