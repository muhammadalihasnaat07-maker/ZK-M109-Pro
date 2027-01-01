@echo off
setlocal
cd /d "%~dp0"
if exist "dist\ZK-M109-Pro\data" (
 echo Move portable data to safety before cleaning.
 exit /b 1
)
choice /M "Delete build, dist and the generated spec in this project"
if errorlevel 2 exit /b 1
if not errorlevel 1 exit /b 1
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist ZK-M109-Pro.spec del ZK-M109-Pro.spec
