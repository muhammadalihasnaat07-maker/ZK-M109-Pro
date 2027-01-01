@echo off
cd /d "%~dp0"
call setup.bat || exit /b 1
.venv\Scripts\python.exe main.py
if errorlevel 1 (
 echo Startup failed. See TROUBLESHOOTING.md and the error above.
 pause
 exit /b 1
)
