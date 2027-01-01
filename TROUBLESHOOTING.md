# Troubleshooting

## Direct G-keys for the confirmed ZK-M109 layout

Exit the old app from its tray icon. Extract to a new folder and open run.bat. Select Gaming or an editable profile. In Button Assignment, choose G2, G3 or G4 and Single. Use **Apply assignment** for the first edits, then **Save and start G2–G4** on the final edit. Review the list of saved actions before confirming. Any unassigned buttons pass through. Keep the utility running and focus another app. Direct G-keys ON appears in the sidebar.

This mode uses G2 (04F, End), G3 (050, Down) and G4 (051, Page Down) with either Num Lock setting. It ignores prior calibration and also affects matching keypad keys on all keyboards. Dedicated extended navigation keys pass through. Only single shortcuts, presets, mouse actions and Disable are supported. Other mouse assignments are suspended. Use **Stop all** or the emergency shortcut shown in the sidebar to stop.

For a clear test choose Shortcut with F5 on G3 and press G3 in an empty Windows Notepad document. Look for the date and time. Check the status bar and Diagnostics for the intercepted scan and submitted action. Windows accepting simulated input does not guarantee that the target app uses it. To test Scroll down, point inside a long page with room to scroll.

## If G2–G4 still move the selection

Exit the previous version from the system tray. Extract to a new folder and open run.bat. Open a blank document in normal Windows Notepad. Explorer can move the selection even when a letter is sent.

1. In Diagnostics, keep Num Lock on for keypad-only testing. With Num Lock off, select **Include navigation keys**. This also reserves the listed dedicated keyboard keys, typically End, Down and Page Down. Every connected keyboard is affected, including inside this utility. Only proceed if you accept this.
2. Click **Test Q/E/R**. Review the keys and emergency shortcut, then confirm. Click in Notepad. Press G2, G3 and G4 once each without modifiers. Expect qer on an English layout with Caps Lock off. This test assumes Pad1, Pad2 and Pad3 and leaves saved settings unchanged.
3. Inspect Diagnostics before pressing **Stop all**. A received event and sent action mean Windows accepted the simulated input. Check the document to confirm the result. If the order differs, stop and run **Set up G2–G4**. If a key fails, record its SC and VK, the last action message and what appeared in Notepad.
4. Stop the test. Select the desired profile, save Single actions with **Apply assignment**, then choose **Diagnostics → Start Windows G-keys**. Review the mapping. The regular Enable remapping button uses the original hook mode.

Windows G-keys uses RegisterHotKey for unmodified presses. Only G2–G4 Single shortcuts, presets, mouse actions and Disable run here. Other buttons retain their normal behavior. Use regular Shared Input for macros and advanced triggers. Changing profile or saving settings ends the Windows G-keys session. Stop all or the displayed emergency shortcut releases the keys. If unregistering fails, exit from the tray.

**Emergency stop unavailable** — click Enable remapping to retry the current shortcut. If Windows still rejects it, review the offered alternative and confirm to save it. The sidebar displays the registered shortcut. Settings → Find emergency shortcut also offers this repair. If all suggestions conflict, enter a unique combination in Emergency and save. Existing working shortcuts are retained.

**Input behaves unexpectedly** — press Ctrl+Alt+K or your configured emergency chord. Use Stop all, select Original and exit through the tray. Release and tap any stuck modifier. Disable automatic switching at startup in Profiles before restarting. If the window is unreachable, use Windows Task Manager to end ZK-M109-Pro.exe or the specific source process. Forced termination skips cleanup.

**No matching device** — use a direct USB port. Check Device Manager → Details → Hardware Ids for VID_258A&PID_0028. Ignore the Dell entry. Choose Scan again. Use one unit at a time if interfaces cannot be associated. Test in Diagnostics before enabling anything.

**No G keys or lighting bytes** — compare both Num Lock states. Check for a matching keyboard or vendor usage collection. System-reserved interfaces can be translated or hidden. Do not install filter drivers or send captured packets. Export only the needed lines from Diagnostics after reviewing their contents.

**No remap** — confirm a non-Original profile, Shared Input consent, a connected device, no shortcut error, and the ON status. Focus an ordinary, non-elevated editor. The application leaves its own controls usable. Check Help and About for errors. Try a different global shortcut if another program owns the combination.

**Python compatibility error** — use the updated run.bat from a new extraction. Setup displays the version, bitness and location of interpreters it probes. It accepts regular x64 CPython 3.11–3.14. If no compatible runtime is found, install Python 3.12 alongside the existing version, then reopen run.bat.

    winget install -e --id Python.Python.3.12 --architecture x64

**No launch** — check the tray first. Run run.bat from Command Prompt. Verify py -3.12 --version and a writable folder. If a copied virtual environment is invalid, rename .venv and run setup.bat again. Re-extract all files for a portable build. Use clean_build.bat only after securing your data.

**Settings damaged** — exit before copying files. Installed and source mode normally use %LOCALAPPDATA%\ZK-M109 Pro. Portable mode uses data next to the EXE. Save a copy of the entire folder, then use Settings → Restore working, Previous save or Restore file. Invalid configuration is isolated as invalid.json. For a clean restart, rename config.json with the app closed. Mark a known working configuration after testing.
