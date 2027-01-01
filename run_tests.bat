@echo off
setlocal
cd /d "%~dp0"
call setup.bat || exit /b 1
set QT_QPA_PLATFORM=offscreen
.venv\Scripts\python.exe -m unittest discover -v
exit /b %errorlevel%
