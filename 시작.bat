@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
 echo Python 3.11+ is required. Install from python.org.
 pause
 exit /b 1
)
start "" http://127.0.0.1:8765
py -3 app.py
pause
