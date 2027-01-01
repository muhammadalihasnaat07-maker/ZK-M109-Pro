# Verification matrix

Tests below refer to deterministic logic or offscreen widgets unless explicitly described as native. Physical testing is pending across the entire device.

| Area | Status | Evidence or remaining check |
|---|---|---|
| JSON validation, backup, history and profile interchange | Implemented and tested | Temporary folders and offscreen import |
| Nine pages, theme and diagram | Implemented and tested | Offscreen render, selection and assignment checks |
| Trigger arbitration | Implemented and tested | Synthetic timing for single, double, long, repeat and combo |
| Macro editor data, replay timing, cancellation | Implemented and tested | Synthetic clock, rows, repeat expansion and release |
| Win64 structure handling | Implemented and tested | Mock API and synthetic input buffers only |
| USB selection, disconnect and grouping | Implemented, physical hardware testing required | Simulated UI transitions pass. Verify PnP container metadata |
| Raw button tester and calibration | Implemented, physical hardware testing required | Confirm scan codes, mapping and registration |
| Raw HID display | Partially supported | Accessible vendor input only. No descriptor-specific decoder |
| Mouse Only identification | Implemented, physical hardware testing required | Selected Raw Input handle filtering |
| Mouse Only global suppression | Blocked by operating system limitations | Raw Input has no per-device global cancellation |
| Shared remapping, recording and shortcuts | Implemented, physical hardware testing required | Global hooks, SendInput and hotkeys require Windows |
| Launch actions and multimedia | Implemented, physical hardware testing required | Installed handlers, keyboard layout and permissions vary |
| Macro movement, recording and playback | Partially supported | Sampled motion, one playback stream, native validation pending |
| Windows mouse controls, tray and startup | Implemented, physical hardware testing required | Readback, persistence and clean exit pending |
| Observed input graph and click metrics | Implemented, physical hardware testing required | Event timing only |
| G2–G4 keypad layout | Implemented, physical hardware testing required | Verify in guided calibration |
| G1, separate trigger, DPI signal and lighting signal | Unsupported by current hardware evidence | Require distinct confirmed inputs |
| Sensor DPI, configured polling rate, RGB, firmware profiles and onboard memory | Unsupported by current hardware evidence | No verified read or write protocol |
| Capture analysis | Partially supported | Text fixtures only. Capture absent |
| Portable and installer delivery | Partially supported | Build scripts and workflow included. Windows compilation pending |
