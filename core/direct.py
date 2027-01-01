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


class MediaVolume:
    """Defer the tap until release so a hold never steps the wrong way."""

    delay = 400
    interval = 120

    def __init__(self):
        self.scan = None

    def press(self, scan, hwnd, timestamp):
        self.scan = scan
        self.hwnd = hwnd
        self.due = timestamp + self.delay
        self.repeated = False

    def update(self, timestamp, hwnd, media, release=False):
        scan = self.scan
        if scan is None or hwnd != self.hwnd or not media:
            self.scan = None
            return None
        if release:
            self.scan = None
            if self.repeated:
                return None
        elif timestamp < self.due:
            return None
        long_press = timestamp >= self.due or self.repeated
        self.repeated = True
        self.due = timestamp + self.interval
        return "Volume up" if (scan == 80) == long_press else "Volume down"
