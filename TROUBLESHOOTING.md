# Troubleshooting

**Emergency stop unavailable** — click Enable remapping to retry the current shortcut. If Windows still rejects it, review the offered alternative and confirm to save it. The sidebar displays the registered shortcut. Settings → Find emergency shortcut also offers this repair. If all suggestions conflict, enter a unique combination in Emergency and save. Existing working shortcuts are retained.

**Input behaves unexpectedly** — press Ctrl+Alt+K or your configured emergency chord. Use Stop all, select Original and exit through the tray. Release and tap any stuck modifier. Restart disarmed. If the window is unreachable, use Windows Task Manager to end ZK-M109-Pro.exe or the specific source process. Forced termination skips cleanup.

**No matching device** — use a direct USB port. Check Device Manager → Details → Hardware Ids for VID_258A&PID_0028. Ignore the Dell entry. Choose Scan again. Use one unit at a time if interfaces cannot be associated. Test in Diagnostics before enabling anything.

**No G keys or lighting bytes** — compare both Num Lock states. Check for a matching keyboard or vendor usage collection. System-reserved interfaces can be translated or hidden. Do not install filter drivers or send captured packets. Export only the needed lines from Diagnostics after reviewing their contents.

**No remap** — confirm a non-Original profile, Shared Input consent, a connected device, no shortcut error, and the ON status. Focus an ordinary, non-elevated editor. The application leaves its own controls usable. Check Help and About for errors. Try a different global shortcut if another program owns the combination.

**Python compatibility error** — use the updated run.bat from a new extraction. Setup displays the version, bitness and location of interpreters it probes. It accepts regular x64 CPython 3.11–3.14. If no compatible runtime is found, install Python 3.12 alongside the existing version, then reopen run.bat.

    winget install -e --id Python.Python.3.12 --architecture x64

**No launch** — check the tray first. Run run.bat from Command Prompt. Verify py -3.12 --version and a writable folder. If a copied virtual environment is invalid, rename .venv and run setup.bat again. Re-extract all files for a portable build. Use clean_build.bat only after securing your data.

**Settings damaged** — exit before copying files. Installed and source mode normally use %LOCALAPPDATA%\ZK-M109 Pro. Portable mode uses data next to the EXE. Save a copy of the entire folder, then use Settings → Restore working, Previous save or Restore file. Invalid configuration is isolated as invalid.json. For a clean restart, rename config.json with the app closed. Mark a known working configuration after testing.
