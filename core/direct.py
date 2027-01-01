"""Single-press remapping for the three confirmed non-extended keypad scans."""

from .model import SIDE_KEYS, CLICKS, PRESETS, check, chord

SCANS = {0x4F: (35, 97), 0x50: (40, 98), 0x51: (34, 99)}


def direct_plan(config, allow_empty=False):
    profile = config["profiles"][config["active"]]
    plan = {}
    for scan, button in zip(SCANS, SIDE_KEYS):
        bindings = profile.get(button)
        if not bindings:
            continue
        check(
            set(bindings) == {"Single"}
            and not any("Combo " + button in rules for rules in profile.values()),
            f"{button} needs only a Single action. Use regular remapping for other triggers.",
        )
        kind, value = bindings["Single"]
        check(
            kind in PRESETS or kind in CLICKS or kind in ("Double click", "Disable", "Shortcut"),
            f"{button} needs a shortcut, preset, mouse action or Disable. Use regular remapping for other actions.",
        )
        if kind in PRESETS or kind == "Shortcut":
            keys = chord(PRESETS.get(kind, value))
            check(
                all(set(keys) != set(chord(h)) for h in config["hotkeys"]),
                f"Choose a different shortcut for {button}.",
            )
        plan[scan] = (button, kind, value)
    check(plan or allow_empty, "Choose a Single action for G2, G3 or G4 first.")
    return plan


class ScanFilter:
    def __init__(self, plan):
        self.plan = plan
        self.held = set()

    def handle(self, scan, vk, flags, foreground, post):
        if flags & 0x11:
            return False
        if flags & 128:
            if scan not in self.held:
                return False
            self.held.remove(scan)
            return True
        if scan in self.held:
            return True
        if scan not in self.plan or vk not in SCANS[scan] or foreground() or not post(scan):
            return False
        self.held.add(scan)
        return True
