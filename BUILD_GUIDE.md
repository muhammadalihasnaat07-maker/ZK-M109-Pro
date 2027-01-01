# Reproducible build procedure

Use a clean Windows x64 account, CPython 3.11–3.14 x64 with the launcher, and Inno Setup 6.3 or later in the 6.x series for the installer. Use a writable local checkout. Build scripts overwrite generated outputs. Move any personal data outside dist first.

| Purpose | Command Prompt | PowerShell |
|---|---|---|
| Bootstrap | setup.bat | .\setup.bat |
| Start | run.bat | .\run.bat |
| Run suite | run_tests.bat | .\run_tests.bat |
| Build application and ZIP | build_portable.bat | .\build_portable.bat |
| Rebuild and compile setup | build_installer.bat | .\build_installer.bat |
| Remove generated files after confirmation | clean_build.bat | .\clean_build.bat |

PyInstaller 6.18.0 packages a windowed onedir build. It includes Python, Qt Essentials 6.8.3 (6.10.2 on Python 3.14) and assets. The ZIP has portable.flag. Inno Setup excludes the flag and user data. Set ISCC.exe on PATH if installed outside the standard paths. Output is dist\ZK-M109-Pro-Portable.zip and dist\ZK-M109-Pro-Setup.exe. Check both in a clean VM without Python and perform the hardware checklist before release. Packages are unsigned.

The included .github/workflows/windows.yml uses a Windows runner to run the suite and build both files on push, pull request or workflow dispatch. Download Windows-x64 under the successful run's artifacts. No workflow has been submitted from this workspace.

## Design

main.py selects storage, obtains a per-user lock and runs the Qt event loop. ui contains the window, SVG view, macro editor, diagnostics and runtime coordinator. core/model.py validates the JSON schema, manages snapshots and performs same-directory file replacement. core/engine.py handles gesture arbitration and bounded macro expansion. core/windows.py contains the Win64 ABI calls. Run tests with python -m unittest discover -v after installing requirements and setting QT_QPA_PLATFORM=offscreen.

The native API gives access to device handles and standard translated keyboard and mouse packets. Additional HID input uses Raw Input too. Read-only product and preparsed capability queries avoid a second HID driver or separate AutoHotkey runtime. Low-level hooks cannot identify a physical device. They process global input only after explicit consent or recorder activation. The GUI thread queues actions outside the hook and runs a short timer only while playback or gesture work is pending. Avoid blocking that thread. Timing is best effort. The application has no firmware or HID output transport.
