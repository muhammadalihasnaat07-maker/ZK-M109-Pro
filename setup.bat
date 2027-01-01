@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONHOME="
set "PYTHONPATH="
set "candidate="
if exist ".venv\Scripts\python.exe" call :probe ".venv\Scripts\python.exe"
if defined candidate goto readyenv
for %%V in (3.12 3.13 3.14 3.11) do (
  if not defined candidate call :probe py -%%V
)
for %%V in (312 313 314 311) do (
  if not defined candidate if exist "%LocalAppData%\Programs\Python\Python%%V\python.exe" call :probe "%LocalAppData%\Programs\Python\Python%%V\python.exe"
  if not defined candidate if exist "%ProgramW6432%\Python%%V\python.exe" call :probe "%ProgramW6432%\Python%%V\python.exe"
)
if not defined candidate for /f "delims=" %%P in ('where python.exe 2^>nul') do (
  if not defined candidate call :probe "%%P"
)
if not defined candidate (
  echo No compatible Python found. Install standard CPython 3.12 x64 and rerun run.bat.
  echo Windows command: winget install -e --id Python.Python.3.12 --architecture x64
  goto fail
)
echo Preparing the project environment...
%candidate% -I bootstrap.py create
if errorlevel 1 goto fail
:readyenv
".venv\Scripts\python.exe" -I bootstrap.py dependencies
if errorlevel 1 goto fail
echo Ready. Launch with run.bat
exit /b 0

:probe
%* -I -c "import sys;sys.exit(0)" >nul 2>&1
if errorlevel 1 exit /b 0
%* -I bootstrap.py probe
if not errorlevel 1 set candidate=%*
exit /b 0

:fail
echo Setup stopped. See the message above.
if not defined CI pause
exit /b 1
