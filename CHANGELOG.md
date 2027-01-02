# 0.9.19 · Editable press actions

Set single, double, triple and long presses for G2–G4 in every profile. Media and Documents now appear in the saved profile list. Existing custom profiles with the same names are preserved under numbered names.

# 0.9.15 · Gaming and tray startup

Edit Gaming shortcuts and executable names in Profiles. Windows sign-in launches to the notification area. The installer, shortcuts and tray use the new icon.

# 0.9.14 · Double press for track navigation

Double-press G3 for Next and G4 for Previous. Single presses and holds still adjust volume.

# 0.9.13 · Player controls and saved startup

Added a startup checkbox, remembered background detection, player-specific shortcuts, Windows session skip requests and a 450 ms gap for media taps.

# 0.9.12 · Document shortcuts

G2 copies on one press and pastes on two. G3 redoes and G4 undoes.

# 0.9.11 · Media playlist controls

Triple-tap G3 for next or G4 for previous. Volume taps wait 300 ms for another press.

# 0.9.10 · Media volume direction

G3 raises volume and G4 lowers it for both taps and holds.

# 0.9.9 · Media volume holds

Hold G3 to raise volume or G4 to lower it. Short taps keep their existing directions.

# 0.9.8 · Auto switch

Added session-only Documents and Media layouts with optional Windows media session detection and restoration of the selected fallback.

# 0.9.7 · Direct G-keys

Save and start the confirmed G2–G4 single actions together. A dedicated Windows message thread handles non-extended keypad scans independently of the Qt interface.

# 0.9.6 · Windows G-keys

Added a separate opt-in Windows hotkey mode for keypad signals, a temporary Q/E/R test, received and sent status, and a warning for unmatched raw presses.

# 0.9.5 · Emergency shortcut recovery

New profiles created in a fresh installation default to Ctrl+Alt+K. Existing settings retain their saved shortcut. If Windows rejects it, Enable remapping offers an available alternative for confirmation. An existing unrelated shortcut conflict no longer blocks emergency shortcut repair. Remapping still requires a registered stop shortcut.

# 0.9.4 · G3 identification

Added a two-press check for G3 using the selected device. Plain Tab support requires calibration and separate permission. Keypad 2 remains the default until the signal is measured and saved.

# 0.9.3 · G-key assignment and testing

Protected dropdowns against keypad navigation and accidental wheel changes. Added Apply and enable, optional confirmed removal of competing triggers and a G-key check that pauses output. Diagnostics displays the intercepted keypad signal alongside the dispatched action.

# 0.9.2 · Back and Forward

Fixed swapped Raw Input arrow labels. Both input paths now use XButton1 for Back and XButton2 for Forward. Diagnostics includes a guided physical arrow check that preserves profiles and G-key settings.

# 0.9.1 · Side-button calibration

The proposed keypad layout now starts at G2. Diagnostics includes a guided setup and shows the last dispatched action. Enable remapping offers explicit Shared Input consent. Apply assignment retains an enabled session with remaining bindings. Legacy default labels move with their assignments and combination references. Manually calibrated layouts are preserved. A pre-update copy is saved as before-side-key-update.json. The startup lock timeout fix is included.

# 0.9.0 · Source preview

Initial local configuration, two-view mouse diagram, profiles, macro editor, Windows input adapters, diagnostic tools, recovery settings, tests and Windows packaging recipes. No confirmed proprietary device protocol.
