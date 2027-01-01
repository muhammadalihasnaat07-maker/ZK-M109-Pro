# ZK-M109 Pro · 0.9.7

A local desktop configuration utility for the wired ZK-M109, targeting **Windows 10 and 11 x64**. This source preview includes the application, automated tests, Windows build workflow and installer definition. Native operation and the actual mouse still need verification.

The photographed mouse entry shows VID 258A, PID 0028, revision 0100 and MI_00. Device selection uses Raw Input and available PnP container metadata. The controller family is unconfirmed. See [hardware evidence](HARDWARE_ANALYSIS.md).

**G2–G4 moving through folders?** Use **Button Assignment → Save and start G2–G4** for the [confirmed keypad layout](USER_GUIDE.md).

## Start here

1. Extract the entire source ZIP to a writable local folder. Use standard 64-bit CPython 3.11–3.14 with pip. Python 3.12 is recommended.
2. Double-click **run.bat**. It calls **setup.bat** automatically to create a private environment and install Qt on first use. Initial downloads need internet. The application runs offline.
3. Choose Original. In Diagnostics, select your mouse, test the buttons and calibrate uncertain signals. Save work before testing remaps.
4. Select Productivity or Gaming. Click a control on the mouse, select a trigger and action, then choose **Apply assignment**. Apply assignment saves immediately and keeps an enabled mapping session on when active bindings remain.
5. Mouse Only starts in monitoring mode. For global remaps, explicitly choose Shared Input in Settings, accept its warning, then click Enable remapping. Test outside this window in a blank document. **Other mice and physical keypad keys can also be affected.**

## Quick side-button check

In Diagnostics choose **Set up G2–G4**, then press and release each side key as prompted. Save the layout. Select Gaming and click Enable remapping. Confirm Shared Input only if you accept that keyboard keypad keys and other mice can be remapped too. With the sidebar showing ON, focus a blank Notepad document and press G2, G3 and G4. The unedited Gaming profile sends Q, E and R. Press the emergency shortcut when done.

If a key produces no distinct keypad signal, cancel calibration and export the Diagnostics button events for those three keys. G1 appears to slow movement internally. Red sends left clicks. Neither has a confirmed independent signal.

## Recovery

**Ctrl+Alt+K** is the default emergency stop. It cancels playback and recording, releases tracked inputs and disarms remapping. Stop all and the tray offer the same recovery. Choose Original to retain normal input. If Windows reserves the shortcut, change it in Settings before enabling. Exit via the tray. Restarting always begins disarmed.

## Daily use

- Profiles lets you create, activate, search, duplicate, reset or exchange profiles. Original is locked. Settings stores full backups and a manually marked working snapshot.
- Macro Studio lets you record, edit, reorder and replay local input sequences. Name the macro, press Record, confirm, perform the steps, finish and review before saving. Never enter secrets while recording. Use only trusted macros and backups.
- Performance reads and applies global Windows settings. Diagnostics shows button transitions, accessible vendor input, click tests and observed event frequency. Hardware DPI, lighting, onboard profiles and rate programming remain unverified and disabled.
- No kernel driver, AutoHotkey, packet capture software, online account or administrator session is required for normal use. Windows may block input to elevated or protected apps.

## Build and run

From Command Prompt in the extracted folder, use the following commands individually. In PowerShell prefix each with .\ .

    setup.bat
    run.bat
    run_tests.bat
    build_portable.bat
    build_installer.bat

Portable builds contain the bundled runtime. Extract the entire generated ZIP and run ZK-M109-Pro.exe beside portable.flag. Keep the _internal directory. The installer build additionally needs Inno Setup 6. No Windows binary is included in this source distribution.

[Installation](INSTALLATION.md) · [User guide](USER_GUIDE.md) · [Build guide](BUILD_GUIDE.md) · [Troubleshooting](TROUBLESHOOTING.md) · [Test report](TEST_REPORT.md) · [Feature matrix](FEATURE_MATRIX.md) · [Limitations](KNOWN_LIMITATIONS.md) · [Device checklist](HARDWARE_CHECKLIST.md)
