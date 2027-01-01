# Test report · source preview 0.9.6

**65 tests passed on Linux x86-64** using offscreen Qt, CPython 3.12.14 and PySide6 Essentials 6.8.3. New simulations cover both Num Lock mappings, registration rollback, Q/E/R dispatch, calibration, recursion prevention, consent, output failure and unmatched raw input. Mocked Windows tests cover reserved shortcuts, candidate selection, cancellation, unrelated conflicts and rollback when registration fails. G3 tests distinguish Tab from keypad 2, exercise two-press identification and reject mixed signals. Simulated hooks verify consent, modified Tab pass-through and cancellation. Other checks cover both Num Lock states, dedicated navigation keys, dropdown protection, consent, trigger cleanup, paused output during the G-key check and restored output afterwards. Tests include XButton1/2 press and release agreement across simulated Raw Input and hooks, Back and Forward output, both arrow calibration orders, legacy profile migration, calibration, duplicate rejection, explicit consent, injected output routing via mocks and editing while enabled. Run run_tests.bat on Windows to repeat the automated suite. The tests do not install hooks, write Windows settings or send real input.

| Test group | Coverage |
|---|---|
| tests/test_core.py | Local persistence, invalid JSON isolation, profile round trip, protected recovery, undo/redo, backup, shortcuts, trigger timing, synthetic playback, cancellation, untrusted operations and supplied byte samples |
| tests/test_native.py | Synthetic Win64 message routing, hook exclusion flags, simulated SendInput field offsets, device filtering and report extraction |
| tests/test_setup.py | Version and architecture selection, environment backup, failed creation rollback and dependency reuse |
| tests/test_ui.py | Offscreen navigation, theme, asset loading, simulated disconnect/reconnection and multiple matches, editing, import, queue processing and held shortcut cleanup |

All nine pages were rendered offscreen. The dashboard, assignment view and macro editor were visually inspected. A single-device selection bug was found and corrected. A pointer comparison in the Windows message filter was corrected and a dispatch regression test was added.

**Physical results** — none. No Windows host, ZK-M109, USB capture or report descriptor was accessible. The reports are manually supplied byte fixtures. The test suite does not certify hardware, driver interaction, global suppression, real-time performance, HID metadata access, remaining Windows integrations or package installation. The batch files, workflow and installer were reviewed as source only. Run HARDWARE_CHECKLIST.md before relying on mappings.
