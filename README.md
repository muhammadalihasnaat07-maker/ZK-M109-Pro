# ZK-M109 Pro · 0.9.18

## Wheel profile switch

Under Profiles, enable Wheel click switches profiles and start auto switch. Click the wheel once to advance, twice within 320 ms to go back. A short banner shows the profile on the monitor under the pointer. This replaces middle click on all mice outside this app. Normal scrolling is unchanged. Stop all before changing the checkbox.

Recognized windows use Media, Documents or Gaming. Standard text fields and visible Windows carets select Documents where supported. Some custom editors do not expose them. A wheel selection in a recognized window lasts until focus or category changes. In other apps the selected profile becomes the fallback for this session. The cycle includes Media, Documents, Gaming, Original, Productivity and every saved profile. Saving a profile refreshes the cycle while wheel switching is active. Custom profiles use supported G2–G4 Single actions. Advanced triggers and macros require regular remapping. Unsupported buttons retain their native behavior. Background media selection defaults to off on upgrade. Enable it again in Profiles if desired.

## Close to tray

Click X or use Close window on the taskbar to hide the main window. Remapping and automatic switching keep running. Click the tray icon to restore the window. Right-click it and choose Exit to quit. If the tray is unavailable, closing exits the app.

## Gaming and tray startup

In Profiles, choose Edit Gaming. Pick actions for G2, G3 and G4 or type shortcuts. Choose Add game and select the actual game executable, then Save Gaming. The list matches executable names regardless of folder. Remove entries if desired. Gaming takes priority over background music. The selected fallback profile remains active outside recognized applications. Use Original as the fallback to leave other apps unchanged. Auto switch uses Single bindings only.

Choose Start with Windows in Settings and save. Signing in launches the app in the notification area. Click the Z icon to open the window, or right-click for Show, Emergency stop and Exit. Windows controls whether the icon appears inside the overflow menu. Manual launches open the window. Enable the separate profile switching option below to apply mappings at sign-in.

## Remember automatic switching

Check **Profiles → Enable profile switching at startup** and confirm once. This starts auto switching now and each time the app launches with a selected mouse and available emergency stop. If the mouse is missing, the app waits for it. Stop all cancels the current session, including a pending start. Uncheck the box to prevent future automatic starts. Windows sign-in startup is a separate setting. The startup and background playback preferences live in auto-switch.json next to config.json.

## Track navigation

Keep the player focused outside search or comment fields. Double-tap G3 or G4. The app uses Shift+N/P for recognized YouTube tabs, Ctrl+Right/Left for Spotify desktop, N/P for VLC and Ctrl+F/B for classic Windows Media Player. For other players and background playback, it requests a skip from the Windows media session when available, with the standard media key as fallback. Diagnostics shows the command sent. A player can ignore a shortcut or have no previous or next item.

## Auto switch for G2, G3 and G4

Exit the previous version from its tray icon. Extract into a fresh folder and open run.bat. Internet is needed for initial setup. Select a fallback profile in the top bar. Original leaves the buttons unchanged outside recognized contexts. Choose **Profiles → Start auto switch** and confirm. Leave the app running. The sidebar shows the last effective layout. The top selector remains the fallback.

| Context | G2 | G3 | G4 |
|---|---|---|---|
| Word, Excel, PowerPoint, OneNote, LibreOffice and recognized document tabs | Copy once, Paste on double press | Redo | Undo |
| VLC, Spotify, Windows Media Player, recognized media tabs and optional background playback | Play/pause | System volume up | System volume down |
| Other apps | Selected profile | Selected profile | Selected profile |

**Documents** — Press G2 once and wait about 0.3 seconds for Copy before changing selection or window. Press G2 twice within 0.3 seconds for Paste only. Switching windows cancels a pending copy.

**Media only** — Tap G3 to raise the volume once or G4 to lower it once. Hold G3 to raise the volume continuously or G4 to lower it. Repeating starts after 0.4 seconds and continues every 0.12 seconds until release. Double-tap G3 for Next track or G4 for Previous track. Leave less than 0.45 seconds between release and the next press. Single taps take effect about 0.45 seconds after the last release. Double taps skip without changing volume. A playlist or queue with another item is needed. YouTube Previous usually needs a playlist. Some players restart the current song on Previous. This also affects the matching keypad keys.

Documents take priority over background playback. Uncheck **Use Media during background playback** before starting to use only foreground detection. Windows media sessions are checked locally. Players must publish playback status for background detection. After a pause you have about six seconds to resume before fallback, unless the media window remains active. Playback controls target Windows' media session. Browser matching uses common title strings including YouTube and Google Docs, so custom or localized titles may be missed or misclassified. Window titles are never saved. The app checks focus about every 200 ms.

Auto switch uses the Direct G-keys layout. Matching physical keypad keys on all keyboards also change. Only Single assignments on G2–G4 run. Other buttons pass through. Use Stop all to exit. Saving changes, changing profiles, disconnecting or exiting stops automatic switching. Start it again in Profiles when needed.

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

**Ctrl+Alt+K** is the default emergency stop. It cancels playback and recording, releases tracked inputs and disarms remapping. Stop all and the tray offer the same recovery. Choose Original to retain normal input. If Windows reserves the shortcut, change it in Settings before enabling. Exit via the tray. Restarting begins disarmed unless you enabled automatic profile switching at startup.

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
