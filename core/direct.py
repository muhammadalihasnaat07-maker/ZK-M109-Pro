"""Gesture remapping for the three confirmed non-extended keypad scans."""

from .model import SIDE_KEYS, CLICKS, PRESETS, check, chord

SCANS = {0x4F: (35, 97), 0x50: (40, 98), 0x51: (34, 99)}


PRESS_TYPES = ("Single", "Double", "Triple", "Long")


class PressPlan(dict):
    """Keep scan lookup for interception and the complete gesture table for dispatch."""

    def __init__(self):
        super().__init__()
        self.bindings = {}
        self.limited = False


def check_press(config, button, kind, value):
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


def direct_plan(config, allow_empty=False, *, partial=False):
    profile = config["profiles"][config["active"]]
    plan = PressPlan()
    for scan, button in zip(SCANS, SIDE_KEYS):
        actions = {}
        for trigger, action in profile.get(button, {}).items():
            try:
                check(
                    trigger in PRESS_TYPES,
                    f"{button} uses an advanced trigger. Use regular remapping.",
                )
                check_press(config, button, *action)
            except ValueError:
                if not partial:
                    raise
                plan.limited = True
                continue
            actions[trigger] = action
        if actions:
            plan.bindings[button] = actions
            plan[scan] = (button, *actions.get("Single", ["Disable", ""]))
    check(plan or allow_empty, "Choose a press action for G2, G3 or G4 first.")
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
