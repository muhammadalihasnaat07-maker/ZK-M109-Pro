# Operating guide

## Edit press actions

Open **Profiles → Edit Media**, **Edit Documents** or **Edit Gaming**. For any other profile, select it in the list and click **Edit selected**. Assign single, double, triple and long presses independently for G2, G3 and G4. Select a preset or type a shortcut such as Ctrl+Shift+S. Save the profile. Start auto switch if it is off, then test outside the app.

In Auto switch, hold for 400 ms. Volume up and down repeat every 120 ms until release. Other long actions fire once. Tap again within 450 ms in Media or 300 ms in other profiles. Assigning a triple press delays a double press while the app waits for the third tap. Choose Disable to consume a gesture without sending an action. Clear all four fields to pass through the button in Auto switch.

Original starts empty. Reset it in Profiles to clear changes. To stop all output, use Stop all or the emergency shortcut. Existing custom profiles named Media or Documents are preserved with a numbered suffix during upgrade.

## Wheel profile switch

Under Profiles, enable Wheel click switches profiles and start auto switch. Click the wheel once to advance, twice within 320 ms to go back. A short banner shows the profile on the monitor under the pointer. This replaces middle click on all mice outside this app. Normal scrolling is unchanged. Stop all before changing the checkbox.

Recognized windows use Media, Documents or Gaming. Standard text fields and visible Windows carets select Documents where supported. Some custom editors do not expose them. A wheel selection in a recognized window lasts until focus or category changes. In other apps the selected profile becomes the fallback for this session. The cycle includes Media, Documents, Gaming, Original, Productivity and every saved profile. Saving a profile refreshes the cycle while wheel switching is active. Saved profiles support all four press actions. Advanced triggers and macros require regular remapping. Unsupported buttons retain their native behavior. Background media selection defaults to off on upgrade. Enable it again in Profiles if desired.

## Close to tray

Click X or use Close window on the taskbar to hide the main window. Remapping and automatic switching keep running. Click the tray icon to restore the window. Right-click it and choose Exit to quit. If the tray is unavailable, closing exits the app.

## Gaming and tray startup

In Profiles, choose Edit Gaming. Pick actions for G2, G3 and G4 or type shortcuts. Choose Add game and select the actual game executable, then Save Gaming. The list matches executable names regardless of folder. Remove entries if desired. Gaming takes priority over background music. The selected fallback profile remains active outside recognized applications. Use Original as the fallback to leave other apps unchanged. Auto switch supports single, double, triple and long presses.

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

Auto switch uses the Direct G-keys layout. Matching physical keypad keys on all keyboards also change. All four press actions on G2–G4 are available. Other buttons pass through. Use Stop all to exit. Saving a gesture refreshes automatic switching. Disconnecting or exiting stops it. Start it again in Profiles when needed.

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

## Verify your unit

Connect the mouse before enabling any actions. The dropdown numbers matching mouse collections in enumeration order. If there are several, move one mouse and compare the graph, then select the other. Matching interfaces are grouped only where a container ID is available. Run Capability test. Hook installation alone cannot confirm suppression.

Start in Mouse Only. Open Diagnostics and check the default signals in a quiet document. Press G1 through G4 individually with Num Lock off and on. Choose Set up G2–G4 and press each requested button once. Save layout only if all three distinct keypad signals appear. The suggested scans are 04F, 050 and 051. For individual corrections use the following procedure. Choose Calibrate, choose a physical label, click Listen, then press that control once. Confirm the signal or repeat. Known labels may be swapped. A new control needs a distinct recognized signal such as Pad4. Left stays reserved. If a control generates only repeated Left, leave it unassigned. Calibration is shared by profiles and matching units.

## Back and Forward

Choose Diagnostics → Set up arrows. Press and release the arrow nearest the cable first, then the one nearest your palm. Save layout. If you calibrated under 0.9.1, repeat this step to replace any reversed calibration. All profiles share calibration. Assigned actions stay attached to their physical labels.

Select Productivity. In Button Assignment check that Upper arrow uses Single → Forward and Lower arrow uses Single → Back. Apply any changes, then enable remapping. Shared Input affects other mice and matching keyboard keys. To test, visit three pages in the same browser tab and go back once using the browser toolbar. The upper arrow should take you forward and the lower arrow should return you. Original leaves Windows behavior unchanged.

## G3 produces Tab

Choose Diagnostics → Identify G3. The application stops remapping. Press G3 twice with full releases. The dialog shows the current signal, the saved actions and the input reported by the selected device. If two matching presses produce Tab (SC 00F, VK 09) or a recognized keypad signal, save it. If the readings differ, take a screenshot and leave the setting unchanged. Identify G3 separately after any full keypad calibration.

Select an editable profile, set G3 to Single and choose the desired action. Check for other triggers, particularly Release. Select Apply and enable. Test outside the utility. Shared Input can affect matching keyboard keys. When G3 is calibrated as Tab, an additional prompt asks before enabling global plain Tab replacement. Declining leaves remapping off. This cannot isolate the mouse from the physical keyboard. Modified Tab combinations are passed through when a modifier is held at the initial press. Stop all clears the Tab permission. The Check G2–G4 window pauses actions, so close it before testing in Notepad.

## Check the saved G-key actions

G2, G3 and G4 often send keypad 1, 2 and 3. With Num Lock off these normally act like End, Down and Page Down. The editor now ignores these navigation keys on closed selectors. For one action per press choose Single. If the editor lists additional triggers, select Remove other triggers for this button only if you want to discard those mappings. Confirm the change.

Select Apply and enable. Shared Input requires consent and also affects physical keypad keys and other mice. Open Check G2–G4. The dialog shows saved settings for the active profile. Press each mouse button separately while the dialog has focus. Mouse indicates receipt by Raw Input. Intercepted indicates that the global keyboard hook blocked the matching keypad signal in this test. The two indicators are independent and cannot prove the same device generated both. A suppressed signal may not appear in Raw Input. The check never executes the saved actions.

Close the check and focus a regular non-elevated app to try the actual mapping. Diagnostics shows the last dispatched action. If you see Mouse alone, check that the sidebar says Shared Input ON. If an action is incorrect, verify the saved profile and use Set up G2–G4 to correct the order.

## Assignments

Use the dashboard list or the labeled diagram. T marks the trigger, D the single DPI cycle, and the star the proposed lighting switch. Amber means no independent mapping. Blue indicates a recognized input path, subject to calibration. Green flashes indicate observed activity. Scroll arrows sit above and below the wheel.

Select a profile. Set the control, trigger and action. For Shortcut, type Ctrl+Shift+S, F8 or Pad2, or focus the recorder and press a chord. Press Apply assignment. Select Original for a trigger to clear it. Reset button also removes combinations referencing it. Use Open path for local files, folders and executable applications. Website accepts HTTP and HTTPS. Terminal requires Windows Terminal. Snippets are managed under Profiles. Toggle button temporarily mutes or restores a binding until the next engine restart. Toggle remapping can disarm mappings. Use a registered shortcut to re-enable them.

Single is immediate when no competing gesture exists. Double waits up to the selected interval after release before committing a single. Triple waits for a third tap. Long fires once except for repeating volume actions. Hold keeps a shortcut or mouse button down until release and can select a temporary profile. Repeat starts after its delay and then fires at the interval. Release is an independent action. Combo works in either order while both are down within the window. It captures both inputs. Give each a Single mapping if you need a fallback. A button with only a gesture consumes unmatched presses. Combo, long and repeat alternatives may defer Single until release. A long press cancels pending taps on the same button. Timing is in milliseconds and depends on Windows scheduling.

Remapping applies outside the application in Shared Input. Apply assignment preserves active remapping when bindings remain. Re-enable after calibration and settings changes. Profile activation during remapping keeps it on for another editable profile. Original disarms. The suggested Gaming actions on G2, G3 and G4 are Q, E and R. Productivity uses Copy, Paste and Screenshot. The red trigger can follow Left if it emits the same signal.

## Macros

In Macro Studio choose New, enter a name and optional category, then record or add steps. Recording is global after confirmation. A floating badge remains visible. Pause excludes activity until Resume. Finish appends to the editor. Cancel discards the session. Recording keystrokes can reveal text. Do not use it around passwords, and review the result before saving. Optional motion uses sampled absolute desktop pixels. Prefer the same monitor arrangement and scaling during replay.

Each row has delay before execution, operation and argument. Drag rows, update the selection or use Duplicate, Copy, Paste, Undo and Redo. Examples follow.

| Operation | Argument |
|---|---|
| Shortcut | Ctrl+C |
| Key down or Key up | A, F5, VK65 |
| Mouse down or Mouse up | Left, Right, Middle, Upper arrow, Lower arrow |
| Wheel | Scroll up or Scroll down |
| Move | 640,480 |
| Wait | Leave empty and enter the duration in delay |
| Repeat | Integer from 1 to 500 |
| End repeat | Leave empty |

Recordings show virtual key numbers. Pair down and up events. A repeat block encloses the steps to repeat. Save validates the sequence. Play starts after a two-second focus change window. Once runs once, Count uses the count field, Toggle runs until invoked again or stopped, and While held requires an immediate Single assignment on a non-wheel button. Set speed from 10% to 500%. One macro plays at a time. An editor draft is separate from the saved library. Load the desired item after renaming it.

## Profiles and backups

Productivity uses Copy, Paste, Screenshot, Forward and Back. Gaming uses Q, E, R, 1 and 2. Duplicate a built-in to rename or delete the copy. Shared references must exist before importing a profile. Export each needed macro separately or use Settings → Export backup for a complete set. Profile imports reject external launches. Recreate those locally. Never import untrusted automation. A macro can operate the foreground application even though the file format has no executable script field.

Previous save restores the automatic pre-change copy. Mark working creates a separate snapshot after you have tested the configuration. Restore working retrieves it. Factory reset replaces the library and app settings. It does not revert system-wide Windows mouse changes. Read and note those separately before changing them.

## Global keys

| Default | Function |
|---|---|
| Ctrl+Alt+M | Toggle remapping after consent |
| Ctrl+Alt+P | Open Profiles |
| Ctrl+Alt+Z | Show or hide with tray available |
| Ctrl+Alt+K | Emergency stop |

Change these in Settings using Ctrl, Alt, Shift or Win plus a letter, digit or function key. Save settings and check the error log. Startup and tray options are off by default. A tray exit fully closes the application.
