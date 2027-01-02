![ZK-M109 Pro for Windows — top and thumb-side views of the wired mouse with G2, G3 and G4 marked](docs/media/cover.png)

<p align="center">
  <a href="https://raw.githubusercontent.com/muhammadalihasnaat07-maker/ZK-M109-Pro/0e6346bd54c5ab694226e1adb35d2022640f157b/ZK-M109%20Pro.exe"><strong>↓ Download for Windows x64</strong></a> &nbsp; · &nbsp;
  <a href="https://github.com/muhammadalihasnaat07-maker/ZK-M109-Pro/releases/tag/v0.9.19">v0.9.19 release notes</a> &nbsp; · &nbsp;
  <a href="USER_GUIDE.md">User guide</a>
</p>

**ZK-M109 Pro** lets you control music, edit documents and play games with the same three thumb buttons. Switch profiles automatically when you change apps, or click the wheel to choose one yourself.

Runs locally on **Windows 10 and 11 x64**. The installer includes Python and Qt. No account or extra driver is required.

## See the controls in action

[![Animated guide showing G2, G3 and G4 in Media, Documents and Gaming, then single and double wheel clicks](docs/media/preview.gif)](https://raw.githubusercontent.com/muhammadalihasnaat07-maker/ZK-M109-Pro/main/docs/media/controls.mp4)

[**▶ Open the 20-second video**](https://raw.githubusercontent.com/muhammadalihasnaat07-maker/ZK-M109-Pro/main/docs/media/controls.mp4) · Illustrated walkthrough · Silent MP4

| Profile | G2 | G3 | G4 |
| :--- | :--- | :--- | :--- |
| **Media** | Play or pause | Volume up | Volume down |
| **Documents** | Copy, double-tap to paste | Redo | Undo |
| **Gaming** | Q | E | R |

In **Media**, hold G3 or G4 to keep adjusting volume. Double-tap G3 for the next track or G4 for the previous one. In **Gaming**, choose **Edit Gaming** to customize the three keys and add games.

## Get started

1. Exit any previous version from the system tray. Run **ZK-M109 Pro.exe**. The installer is unsigned. You can verify its SHA-256 checksum on the [release page](https://github.com/muhammadalihasnaat07-maker/ZK-M109-Pro/releases/tag/v0.9.19).
2. Connect your mouse and check **Diagnostics → Set up G2–G4**. Select an empty **Original** as your fallback to keep normal input in unrecognized apps.
3. Open **Profiles**, check **Wheel click switches profiles** and select **Start auto switch**. Test in another window.
4. **Click the wheel once** for the next profile or **twice within 320 ms** for the previous one. A banner shows your selection. New profiles join the cycle when you save them.

> [!IMPORTANT]
> Wheel switching replaces middle-click on all mice while active. Scrolling still works. G2–G4 share signals with physical number pad keys 1–3, so those keys can also be remapped. Press **Ctrl+Alt+K** by default or choose **Stop all** to stop remapping.

## Edit press actions

Open **Profiles → Edit Media**, **Edit Documents** or **Edit Gaming**. For any other profile, select it in the list and click **Edit selected**. Assign single, double, triple and long presses independently for G2, G3 and G4. Select a preset or type a shortcut such as Ctrl+Shift+S. Save the profile. Start auto switch if it is off, then test outside the app.

In Auto switch, hold for 400 ms. Volume up and down repeat every 120 ms until release. Other long actions fire once. Tap again within 450 ms in Media or 300 ms in other profiles. Assigning a triple press delays a double press while the app waits for the third tap. Choose Disable to consume a gesture without sending an action. Clear all four fields to pass through the button in Auto switch.

Original starts empty. Reset it in Profiles to clear changes. To stop all output, use Stop all or the emergency shortcut. Existing custom profiles named Media or Documents are preserved with a numbered suffix during upgrade.

![Media press editor](docs/media/presses.png)

## Customize your mouse

![Button Assignment screen with Gaming selected and G2 assigned to Q](docs/media/assignment.png)

*The app’s Button Assignment screen with a simulated device connection. Physical mouse testing on Windows is still pending.*

Choose a button on the diagram, select a trigger and action, then click **Apply assignment**. Automatic switching uses all four supported G2–G4 press types. Use regular remapping for macros and advanced triggers.

<details>
<summary><strong>Automatic switching, tray startup and player shortcuts</strong></summary>

### Wheel profile switch

Under Profiles, enable Wheel click switches profiles and start auto switch. Click the wheel once to advance, twice within 320 ms to go back. A short banner shows the profile on the monitor under the pointer. This replaces middle click on all mice outside this app. Normal scrolling is unchanged. Stop all before changing the checkbox.

Recognized windows use Media, Documents or Gaming. Standard text fields and visible Windows carets select Documents where supported. Some custom editors do not expose them. A wheel selection in a recognized window lasts until focus or category changes. In other apps the selected profile becomes the fallback for this session. The cycle includes Media, Documents, Gaming, Original, Productivity and every saved profile. Saving a profile refreshes the cycle while wheel switching is active. Saved profiles support all four press actions. Advanced triggers and macros require regular remapping. Unsupported buttons retain their native behavior. Background media selection defaults to off on upgrade. Enable it again in Profiles if desired.

### Close to tray

Click X or use Close window on the taskbar to hide the main window. Remapping and automatic switching keep running. Click the tray icon to restore the window. Right-click it and choose Exit to quit. If the tray is unavailable, closing exits the app.

### Gaming and tray startup

In Profiles, choose Edit Gaming. Pick actions for G2, G3 and G4 or type shortcuts. Choose Add game and select the actual game executable, then Save Gaming. The list matches executable names regardless of folder. Remove entries if desired. Gaming takes priority over background music. The selected fallback profile remains active outside recognized applications. Use Original as the fallback to leave other apps unchanged. Auto switch supports single, double, triple and long presses.

Choose Start with Windows in Settings and save. Signing in launches the app in the notification area. Click the Z icon to open the window, or right-click for Show, Emergency stop and Exit. Windows controls whether the icon appears inside the overflow menu. Manual launches open the window. Enable the separate profile switching option below to apply mappings at sign-in.

### Remember automatic switching

Check **Profiles → Enable profile switching at startup** and confirm once. This starts auto switching now and each time the app launches with a selected mouse and available emergency stop. If the mouse is missing, the app waits for it. Stop all cancels the current session, including a pending start. Uncheck the box to prevent future automatic starts. Windows sign-in startup is a separate setting. The startup and background playback preferences live in auto-switch.json next to config.json.

### Track navigation

Keep the player focused outside search or comment fields. Double-tap G3 or G4. The app uses Shift+N/P for recognized YouTube tabs, Ctrl+Right/Left for Spotify desktop, N/P for VLC and Ctrl+F/B for classic Windows Media Player. For other players and background playback, it requests a skip from the Windows media session when available, with the standard media key as fallback. Diagnostics shows the command sent. A player can ignore a shortcut or have no previous or next item.

**Documents** — Press G2 once and wait about 0.3 seconds for Copy before changing selection or window. Press G2 twice within 0.3 seconds for Paste only. Switching windows cancels a pending copy.

**Media only** — Tap G3 to raise the volume once or G4 to lower it once. Hold G3 to raise the volume continuously or G4 to lower it. Repeating starts after 0.4 seconds and continues every 0.12 seconds until release. Double-tap G3 for Next track or G4 for Previous track. Leave less than 0.45 seconds between release and the next press. Single taps take effect about 0.45 seconds after the last release. Double taps skip without changing volume. A playlist or queue with another item is needed. YouTube Previous usually needs a playlist. Some players restart the current song on Previous. This also affects the matching keypad keys.

Documents take priority over background playback. Uncheck **Use Media during background playback** before starting to use only foreground detection. Windows media sessions are checked locally. Players must publish playback status for background detection. After a pause you have about six seconds to resume before fallback, unless the media window remains active. Playback controls target Windows' media session. Browser matching uses common title strings including YouTube and Google Docs, so custom or localized titles may be missed or misclassified. Window titles are never saved. The app checks focus about every 200 ms.

</details>

<details>
<summary><strong>Hardware compatibility and recovery</strong></summary>

The photographed mouse entry shows VID 258A, PID 0028, revision 0100 and MI_00. Device selection uses Raw Input and available PnP container metadata. The controller family is unconfirmed. See [hardware evidence](HARDWARE_ANALYSIS.md).

**G2–G4 moving through folders?** Use **Button Assignment → Save and start G2–G4** for the [confirmed keypad layout](USER_GUIDE.md).

### Quick side-button check

In Diagnostics choose **Set up G2–G4**, then press and release each side key as prompted. Save the layout. Select Gaming and click Enable remapping. Confirm Shared Input only if you accept that keyboard keypad keys and other mice can be remapped too. With the sidebar showing ON, focus a blank Notepad document and press G2, G3 and G4. The unedited Gaming profile sends Q, E and R. Press the emergency shortcut when done.

If a key produces no distinct keypad signal, cancel calibration and export the Diagnostics button events for those three keys. G1 appears to slow movement internally. Red sends left clicks. Neither has a confirmed independent signal.

### Recovery

**Ctrl+Alt+K** is the default emergency stop. It cancels playback and recording, releases tracked inputs and disarms remapping. Stop all and the tray offer the same recovery. Use Stop all to restore normal input. If Windows reserves the shortcut, change it in Settings before enabling. Exit via the tray. Restarting begins disarmed unless you enabled automatic profile switching at startup.

### Daily use

- Profiles lets you create, activate, search, duplicate, reset or exchange profiles. Original allows G2–G4 edits. Settings stores full backups and a manually marked working snapshot.
- Macro Studio lets you record, edit, reorder and replay local input sequences. Name the macro, press Record, confirm, perform the steps, finish and review before saving. Never enter secrets while recording. Use only trusted macros and backups.
- Performance reads and applies global Windows settings. Diagnostics shows button transitions, accessible vendor input, click tests and observed event frequency. Hardware DPI, lighting, onboard profiles and rate programming remain unverified and disabled.
- No kernel driver, AutoHotkey, packet capture software, online account or administrator session is required for normal use. Windows may block input to elevated or protected apps.

</details>

<details>
<summary><strong>Run from source or build an installer</strong></summary>

### Run from source

1. Extract the entire source ZIP to a writable local folder. Use standard 64-bit CPython 3.11–3.14 with pip. Python 3.12 is recommended.
2. Double-click **run.bat**. It calls **setup.bat** automatically to create a private environment and install Qt on first use. Initial downloads need internet. The application runs offline.
3. Choose Original. In Diagnostics, select your mouse, test the buttons and calibrate uncertain signals. Save work before testing remaps.
4. Select Productivity or Gaming. Click a control on the mouse, select a trigger and action, then choose **Apply assignment**. Apply assignment saves immediately and keeps an enabled mapping session on when active bindings remain.
5. Mouse Only starts in monitoring mode. For global remaps, explicitly choose Shared Input in Settings, accept its warning, then click Enable remapping. Test outside this window in a blank document. **Other mice and physical keypad keys can also be affected.**

### Build and test

From Command Prompt in the extracted folder, use the following commands individually. In PowerShell prefix each with .\ .

    setup.bat
    run.bat
    run_tests.bat
    build_portable.bat
    build_installer.bat

Portable builds contain the bundled runtime. Extract the entire generated ZIP and run ZK-M109-Pro.exe beside portable.flag. Keep the _internal directory. The installer build additionally needs Inno Setup 6. No Windows binary is included in this source distribution.

</details>

## Documentation

[Installation](INSTALLATION.md) · [User guide](USER_GUIDE.md) · [Build guide](BUILD_GUIDE.md) · [Troubleshooting](TROUBLESHOOTING.md) · [Test report](TEST_REPORT.md) · [Feature matrix](FEATURE_MATRIX.md) · [Limitations](KNOWN_LIMITATIONS.md) · [Device checklist](HARDWARE_CHECKLIST.md)
