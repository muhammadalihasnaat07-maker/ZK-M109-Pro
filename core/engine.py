from .model import *
from time import monotonic


def now():
    return int(monotonic() * 1000)


def pad(scan, extended):
    return None if extended else {79: "Pad1", 80: "Pad2", 81: "Pad3", 75: "Pad4"}.get(scan)


def keyboard_signal(scan, extended, vk):
    # A real Tab is not the same as the keypad Down key.
    if vk == 9:
        return "Tab" if scan == 0x0F and not extended else None
    return pad(scan, extended)


def reports(data, size, count):
    check(size > 0 and size * count <= len(data))
    return [data[i * size : (i + 1) * size] for i in range(count)]


class Gestures:
    def __init__(self, p, times, fire, release):
        self.p = p
        self.t = times
        self.fire = fire
        self.release = release
        self.down = {}
        self.pending = {}
        self.muted = set()

    def pairs(self, b):
        for x, bindings in self.p.items():
            for k, a in bindings.items():
                if (
                    k.startswith("Combo ")
                    and b in (x, k[6:])
                    and x not in self.muted
                    and k[6:] not in self.muted
                ):
                    yield (x if x != b else k[6:]), a

    def event(self, b, pressed, t):
        self.tick(t)
        if not pressed:
            if b not in self.down:
                return False
            s = self.down.pop(b)
            m = s["m"]
            self.release(b)
            if not s["used"]:
                count = s.get("count", 0) + 1
                if count < 3 and ("Triple" in m or (count == 1 and "Double" in m)):
                    self.pending[b] = (t + self.t["Double interval"], m, count)
                else:
                    self.taps(b, m, count)
            if "Release" in m and not s["combo"]:
                self.fire(b, m["Release"])
            return True
        if b in self.down:
            return True
        if b in self.muted:
            return False
        m = self.p.get(b, {})
        pairs = list(self.pairs(b))
        if not m and not pairs:
            return False
        s = self.down[b] = dict(
            start=t,
            m=m,
            used=False,
            combo=False,
            repeat=t + self.t["Repeat delay"],
            pairs=bool(pairs),
        )
        for partner, a in pairs:
            q = self.down.get(partner)
            if q and not q["used"] and t - q["start"] < self.t["Combo window"]:
                for x in [q, s]:
                    x["used"] = x["combo"] = True
                self.pending.pop(b, None)
                self.fire(b, a)
                return True
        if b in self.pending:
            s["count"] = self.pending.pop(b)[2]
        elif not pairs and not set(m) & {"Double", "Triple", "Long", "Hold", "Repeat"}:
            s["used"] = True
            if "Single" in m:
                self.fire(b, m["Single"])
        self.tick(t)
        return True

    def taps(self, b, m, count):
        key = ("Single", "Double", "Triple")[count - 1]
        if key in m:
            self.fire(b, m[key])
        elif count == 2 and "Single" in m:
            self.fire(b, m["Single"])
            self.fire(b, m["Single"])

    def tick(self, t):
        for b, (deadline, m, count) in list(self.pending.items()):
            if t >= deadline:
                del self.pending[b]
                self.taps(b, m, count)
        for b, s in list(self.down.items()):
            m = s["m"]
            elapsed = t - s["start"]
            if s["combo"] or (s["pairs"] and elapsed < self.t["Combo window"]):
                continue
            if (
                not s["used"]
                and ("Hold" in m or "Long" in m)
                and elapsed >= self.t["Long threshold"]
            ):
                s["used"] = True
                for k in ["Long", "Hold"]:
                    if k in m:
                        self.fire(b, m[k])
                if "Long" in m and m["Long"][0] in ("Volume up", "Volume down"):
                    s["volume_due"] = t + 120
            if t >= s.get("volume_due", float("inf")):
                self.fire(b, m["Long"])
                s["volume_due"] = t + 120
            if "Repeat" in m and t >= s["repeat"] and (not s["used"] or s.get("repeating")):
                s["used"] = s["repeating"] = True
                s["repeat"] = t + self.t["Repeat interval"]
                self.fire(b, m["Repeat"])


class Recorder:
    def __init__(self):
        self.rows = []
        self.last = None

    def add(self, t, k, v):
        if len(self.rows) >= 20000:
            raise ValueError("Recording limit reached")
        self.rows.append([0 if self.last is None else min(3600000, t - self.last), k, v])
        self.last = t


class Player:
    def __init__(self, out):
        self.out = out
        self.held = set()
        self.rows = []
        self.owner = None
        self.mode = None

    def stop(self):
        self.rows = []
        self.owner = None
        for k, v in list(self.held):
            try:
                self.out(k + " up", v)
            except Exception:
                continue
            self.held.remove((k, v))

    def start(self, b, m, t):
        if self.rows and self.mode == "Toggle" and b == self.owner:
            self.stop()
            return
        self.stop()
        macro(m)
        self.rows = expand(m["rows"])
        self.owner = b
        self.mode = m["mode"]
        self.i = 0
        self.speed = m["speed"]
        self.left = m["count"] if self.mode == "Count" else 1
        if self.rows:
            self.due = t + self.delay()

    def delay(self):
        return round(self.rows[self.i][0] * 100 / self.speed)

    def tick(self, t):
        try:
            for _ in range(32):
                if not self.rows or t < self.due:
                    return
                _, k, v = self.rows[self.i]
                if k.endswith(" down"):
                    self.held.add((k.split()[0], v))
                if k != "Wait":
                    self.out(k, v)
                if k.endswith(" up"):
                    self.held.discard((k.split()[0], v))
                self.i += 1
                if self.i == len(self.rows):
                    self.left -= 1
                    if self.left <= 0 and self.mode not in ("Toggle", "While held"):
                        self.stop()
                        return
                    self.i = 0
                    self.due = max(t + 10, self.due)
                self.due += self.delay()
        except Exception:
            self.stop()
            raise


def perform(k, v, out):
    if k in PRESETS:
        k, v = "Shortcut", PRESETS[k]
    if k == "Shortcut":
        held = []
        try:
            for vk in chord(v):
                key = "VK" + str(vk)
                out("Key down", key)
                held.append(key)
        finally:
            for x in reversed(held):
                out("Key up", x)
    elif k in CLICKS or k == "Double click":
        b = CLICKS.get(k, "Left")
        if b.startswith("Scroll"):
            out("Wheel", b)
        else:
            for _ in range(2 if k == "Double click" else 1):
                out("Mouse down", b)
                out("Mouse up", b)
    else:
        out(k, v)


# RegisterHotKey matches a virtual key across keyboards, including E0 keys.
PAD_NAV = {
    "Pad1": (35, "End"),
    "Pad2": (40, "Down"),
    "Pad3": (34, "Page Down"),
    "Pad4": (37, "Left"),
}


def gkey_plan(config, navigation, test=False):
    profile = config["profiles"][config["active"]]
    routes = {}
    for b, letter in zip(SIDE_KEYS, "QER"):
        bindings = {"Single": ["Shortcut", letter]} if test else profile.get(b, {})
        if not bindings:
            continue
        check(
            set(bindings) == {"Single"},
            f"{b} needs only a Single assignment in Windows G-key mode.",
        )
        signal = "Pad" + str(SIDE_KEYS.index(b) + 1) if test else config["signals"].get(b)
        check(signal in PAD_NAV, f"Use Set up G2–G4 first. {b} needs a keypad signal.")
        kind, value = bindings["Single"]
        check(
            kind in PRESETS or kind in CLICKS or kind in ("Double click", "Disable", "Shortcut"),
            f"{b} needs a shortcut, preset, mouse action or Disable in Windows G-key mode.",
        )
        routes[KEYS[signal]] = (signal, b, kind, value)
        if navigation:
            vk, name = PAD_NAV[signal]
            routes[vk] = (name, b, kind, value)
    check(routes, "Assign a Single action to G2, G3 or G4 first.")
    for _, b, k, v in routes.values():
        if k in PRESETS or k == "Shortcut":
            keys = chord(PRESETS.get(k, v))
            check(
                not set(keys).intersection(routes)
                and all(keys != chord(h) for h in config["hotkeys"]),
                f"{b} would trigger another registered shortcut. Choose a different action.",
            )
    return routes
