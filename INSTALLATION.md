# Windows installation

Use Windows 10 or 11 x64. Download 64-bit Python 3.12 from python.org for the source package. Enable the launcher and pip in setup. Extract the full project outside Program Files, such as in Documents. Avoid running scripts inside the compressed ZIP viewer.

**Command Prompt** in the project directory

    setup.bat
    run.bat

**PowerShell** in the same directory

    .\setup.bat
    .\run.bat

You can also double-click run.bat for both steps. The setup script checks for 64-bit CPython 3.11 through 3.14 and reuses a compatible .venv. Incompatible environments are preserved as .venv.previous-N when a compatible replacement is available. Install dependencies once online. Later launches check imports locally. A console stays open when running from source. Exit the app normally before closing it.

**Portable distribution, after a Windows build** — extract dist\ZK-M109-Pro-Portable.zip to a writable location. Open ZK-M109-Pro.exe from its folder. No separate Python is needed. To move it, close the app and copy the entire directory including data.

**Installer, after a Windows build** — run dist\ZK-M109-Pro-Setup.exe as the current user. Pick optional shortcuts and startup. Launch from Start. The installed copy uses per-user local app data. Uninstall via Settings → Apps. Existing settings are retained. Turn off sign-in startup before deleting a portable or source copy. Do not run different editions simultaneously.

No signing key is included. Inspect the source and build locally when provenance is uncertain. Do not bypass Windows or organizational security controls.
