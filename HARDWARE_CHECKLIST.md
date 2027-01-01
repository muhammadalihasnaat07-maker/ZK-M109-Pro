# Physical verification · pending

Use a standard user on Windows 10 x64 and repeat on Windows 11 x64. Record OS build, app version, USB port and observations separately. Keep a spare pointing device and test the emergency shortcut first. Leave unchecked items pending until observed.

- [ ] Run source tests. Start and close the app, check duplicate instance prevention and verify the default disarmed state.
- [ ] Confirm VID/PID, MI_00, reported revision, usage 01/02 and any secondary keyboard or vendor collections. Confirm the Dell touchpad is excluded. Verify selection with two matching devices if possible.
- [ ] Unplug and reinsert. Confirm removal stops a held action and playback, reconnection updates collections and remapping stays off.
- [ ] Check Left, Right, Middle, both wheel directions and arrows. Verify upper X2 and lower X1 or calibrate. Check detection on both views.
- [ ] Record each G key separately with Num Lock off and on. Compare G2–G4 scans 04F/050/051 with End/Down/Page Down and keypad 1/2/3. Check G1 for reduced pointer movement or a separate key. Do not label a duplicate signal independent.
- [ ] Compare red trigger with ordinary single and double clicks. Avoid mapping by timing. Separately test DPI cycle, lighting and idle baseline. Save only selected device lines.
- [ ] If an authorized capture becomes available, isolate the matching device by descriptors and enumeration on each session, inspect interrupt IN and the interface report descriptors, check report IDs, offsets and usage pages, correlate with annotated physical presses and add sanitized byte fixtures. Never replay traffic.
- [ ] Run the capability test and check global shortcut conflicts. In Mouse Only verify the physical keypad and other mouse remain unaffected. After consent test Shared Input in an empty editor. Compare Num Lock states, another keyboard, all trigger types and original event suppression.
- [ ] Test pause, resume, cancel, saved macro timing, coordinates, repeats, toggle, emergency stop and disconnect during a held modifier. Check no stuck keys. Review exported files for privacy.
- [ ] Record current Windows settings, change one at a time, read back and restore originals. Verify click tests and graph with movement and idle periods.
- [ ] Test startup, tray, exit, profile changes, backup recovery, display scaling, multi-monitor geometry, and normal restart. Test the portable ZIP and installer in a clean VM without Python. Verify shortcuts, uninstall and preserved settings.
