@echo off
setlocal
cd /d "%~dp0"
call run_tests.bat || goto fail
if exist "dist\ZK-M109-Pro\data" (
 echo Move your portable data directory out of dist before rebuilding.
 goto fail
)
.venv\Scripts\python.exe -m pip install pyinstaller==6.18.0 || goto fail
.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm --onedir --windowed --name ZK-M109-Pro --icon assets\mark.ico --add-data "assets;assets" --collect-submodules ui --collect-submodules winrt main.py || goto fail
copy /y *.md dist\ZK-M109-Pro\ >nul || goto fail
copy /y LICENSE dist\ZK-M109-Pro\ >nul || goto fail
.venv\Scripts\python.exe -c "import pathlib,shutil; p=pathlib.Path('dist/ZK-M109-Pro'); (p/'portable.flag').touch(); shutil.make_archive('dist/ZK-M109-Pro-Portable','zip','dist',p.name)" || goto fail
echo Created dist\ZK-M109-Pro-Portable.zip
exit /b 0
:fail
echo Portable build failed. Review the error above.
if not defined CI pause
exit /b 1
