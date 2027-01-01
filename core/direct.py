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
    """Wait for a second tap before committing volume steps."""

    delay = 400
    interval = 120
    gap = 450

    def __init__(self):
        self.scan = None
        self.down = False
        self.count = 0

    def steps(self):
        result = [(self.scan, "Volume up" if self.scan == 80 else "Volume down")] * self.count
        self.count = 0
        return result

    def press(self, scan, hwnd, timestamp):
        result = []
        if self.scan is not None:
            if hwnd != self.hwnd:
                self.count = 0
            elif scan != self.scan or timestamp >= self.due:
                result = self.steps()
        self.scan = scan
        self.hwnd = hwnd
        self.down = True
        self.due = timestamp + self.delay
        self.repeated = False
        return result

    def update(self, timestamp, hwnd, media, release=False):
        scan = self.scan
        if scan is None or hwnd != self.hwnd or not media:
            self.scan = None
            self.down = False
            self.count = 0
            return []
        if not self.down:
            if release or timestamp < self.due:
                return []
            result = self.steps()
            self.scan = None
            return result
        if release:
            self.down = False
            if self.repeated:
                self.scan = None
                return []
            self.count += 1
            if timestamp < self.due:
                if self.count == 2:
                    self.count = 0
                    self.scan = None
                    return [(scan, "Next track" if scan == 80 else "Previous track")]
                self.due = timestamp + self.gap
                return []
            result = self.steps()
            self.scan = None
            return result
        if timestamp < self.due:
            return []
        self.repeated = True
        self.due = timestamp + self.interval
        self.count += 1
        return self.steps()


class DocumentG2:
    """Wait for a second press before sending Copy."""

    gap = 300

    def __init__(self):
        self.window = None
        self.due = 0

    def step(self, hwnd, documents, timestamp, scan=None):
        if not documents or self.window != hwnd:
            self.window = None
        if not documents or not hwnd:
            return None
        action = None
        if self.window:
            if scan == 79 and timestamp < self.due:
                self.window = None
                return "Paste"
            if scan is not None or timestamp >= self.due:
                self.window = None
                action = "Copy"
        if scan == 79:
            self.window = hwnd
            self.due = timestamp + self.gap
        return action
