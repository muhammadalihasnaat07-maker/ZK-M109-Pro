@echo off
setlocal
cd /d "%~dp0"
call build_portable.bat || exit /b 1
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=ISCC.exe"
"%ISCC%" installer\setup.iss
if errorlevel 1 (
 echo Check Inno Setup 6 installation and BUILD_GUIDE.md.
 if not defined CI pause
 exit /b 1
)
