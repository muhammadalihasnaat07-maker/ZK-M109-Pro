import json, os, re
from pathlib import Path
from copy import deepcopy
from urllib.parse import urlsplit

MOUSE = ["Left", "Right", "Middle", "Upper arrow", "Lower arrow", "Scroll up", "Scroll down"]
BUTTONS = MOUSE + ["G1", "G2", "G3", "G4", "Red trigger", "DPI cycle", "Lighting"]
# Keep the persisted signal names, independent of the calibrated physical labels.
XBUTTONS = {1: "Lower arrow", 2: "Upper arrow"}
ARROWS = ["Upper arrow", "Lower arrow"]
SIGNAL_NAMES = {"Lower arrow": "XButton1 (Back)", "Upper arrow": "XButton2 (Forward)"}
SIGNALS = MOUSE + ["Pad1", "Pad2", "Pad3", "Pad4"]
SIGNAL_NAMES["Tab"] = "Tab (SC 00F)"
G3_INPUTS = (*SIGNALS[7:], "Tab")
SIDE_KEYS = ["G2", "G3", "G4"]
TRIGGERS = ["Single", "Double", "Triple", "Long", "Hold", "Repeat", "Release", "Combo"]
KEYS = {chr(i): i for i in [*range(65, 91), *range(48, 58)]}
KEYS.update({f"F{i}": 111 + i for i in range(1, 25)})
KEYS.update({f"Pad{i}": 96 + i for i in range(10)})
KEYS.update(
    Ctrl=17,
    Alt=18,
    Shift=16,
    Win=91,
    Tab=9,
    Enter=13,
    Space=32,
    Esc=27,
    Backspace=8,
    Delete=46,
    Insert=45,
    Home=36,
    End=35,
    Left=37,
    Right=39,
    Up=38,
    Down=40,
    PgUp=33,
    PgDown=34,
    Print=44,
    VolumeUp=175,
    VolumeDown=174,
    Mute=173,
    Play=179,
    Next=176,
    Previous=177,
    Stop=178,
)
MOD = {"Ctrl": 2, "Shift": 4, "Win": 8, "Alt": 1}
PRESETS = dict(
    zip(
        [
            "Copy",
            "Paste",
            "Cut",
            "Undo",
            "Redo",
            "Select all",
            "Save",
            "Find",
            "Screenshot",
            "Snipping Tool",
            "Task Manager",
            "File Explorer",
            "Show desktop",
            "Switch application",
            "Desktop left",
            "Desktop right",
            "Volume up",
            "Volume down",
            "Mute",
            "Play/pause",
            "Next track",
            "Previous track",
            "Stop playback",
        ],
        "Ctrl+C Ctrl+V Ctrl+X Ctrl+Z Ctrl+Y Ctrl+A Ctrl+S Ctrl+F Win+Print Win+Shift+S Ctrl+Shift+Esc Win+E Win+D Alt+Tab Win+Ctrl+Left Win+Ctrl+Right VolumeUp VolumeDown Mute Play Next Previous Stop".split(),
    )
)
CLICKS = {
    "Left click": "Left",
    "Right click": "Right",
    "Middle click": "Middle",
    "Forward": XBUTTONS[2],
    "Back": XBUTTONS[1],
    "Scroll up": "Scroll up",
    "Scroll down": "Scroll down",
}
ACTIONS = [
    "Original",
    "Disable",
    *CLICKS,
    "Double click",
    "Shortcut",
    *PRESETS,
    "Open path",
    "Website",
    "Terminal",
    "Browser",
    "Macro",
    "Text",
    "Snippet",
    "Profile",
    "Temporary profile",
    "Toggle remapping",
    "Toggle button",
]
OPS = [
    "Shortcut",
    "Key down",
    "Key up",
    "Mouse down",
    "Mouse up",
    "Wheel",
    "Move",
    "Wait",
    "Repeat",
    "End repeat",
]
BUILTINS = ["Original", "Productivity", "Gaming", "Media", "Documents"]
TIMES = {
    "Double interval": 280,
    "Long threshold": 500,
    "Repeat interval": 90,
    "Repeat delay": 400,
    "Combo window": 140,
}


def defaults():
    profiles = {"Original": {}}
    for name, actions in zip(
        BUILTINS[1:],
        [["Copy", "Paste", "Screenshot", "Forward", "Back"], ["Q", "E", "R", "1", "2"]],
    ):
        profiles[name] = {
            b: {"Single": [a, ""] if a in ACTIONS else ["Shortcut", a]}
            for b, a in zip([*SIDE_KEYS, *MOUSE[3:5]], actions)
        }
    profiles["Media"] = {
        "G2": {"Single": ["Play/pause", ""]},
        "G3": {
            "Single": ["Volume up", ""],
            "Double": ["Next track", ""],
            "Long": ["Volume up", ""],
        },
        "G4": {
            "Single": ["Volume down", ""],
            "Double": ["Previous track", ""],
            "Long": ["Volume down", ""],
        },
    }
    profiles["Documents"] = {
        "G2": {"Single": ["Copy", ""], "Double": ["Paste", ""]},
        "G3": {"Single": ["Redo", ""]},
        "G4": {"Single": ["Undo", ""]},
    }
    return dict(
        version=3,
        profiles=profiles,
        active="Original",
        macros={},
        snippets={},
        signals=dict(zip(MOUSE + SIDE_KEYS, SIGNALS)),
        times=TIMES.copy(),
        light=False,
        tray=False,
        notify=False,
        geometry="",
        hotkeys=["Ctrl+Alt+" + k for k in ["M", "P", "Z", "K"]],
    )


def check(ok, message="Invalid or incompatible data"):
    if not ok:
        raise ValueError(message)


def nameok(s):
    check(
        type(s) == str and s.strip() and len(s) <= 100 and s.isprintable(),
        "Choose a short printable name",
    )


def number(n, lo, hi):
    check(type(n) == int and lo <= n <= hi, f"Expected integer {lo} to {hi}")


def chord(s, hot=False):
    parts = s.split("+")
    check(
        0 < len(parts) <= 5 and all(k in MOD for k in parts[:-1]) and len(set(parts)) == len(parts),
        "Use Ctrl+Shift+A or a single key",
    )
    if hot:
        check(len(parts) > 1 and parts[-1] not in MOD, "Include a modifier and a key")
    vals = []
    for k in parts:
        if re.fullmatch(r"VK[0-9]{1,3}", k):
            v = int(k[2:])
        else:
            v = KEYS.get(k, 0)
        number(v, 1, 254)
        vals.append(v)
    return vals


def hotkey(s):
    key = chord(s, True)[-1]
    check(
        48 <= key <= 57 or 65 <= key <= 90 or 112 <= key <= 135,
        "Choose a letter, digit or function key",
    )
    return sum(MOD[k] for k in s.split("+")[:-1]), key


def action(a):
    check(type(a) == list and len(a) == 2)
    k, v = a
    check(k in ACTIONS and type(v) == str and len(v) <= 8192)
    if k == "Shortcut":
        chord(v)
    elif k == "Website":
        check(
            urlsplit(v).scheme in ("https", "http") and urlsplit(v).hostname,
            "Enter a full HTTP(S) URL",
        )
    elif k == "Toggle button":
        check(v in BUTTONS and v != "Left")
    elif k in ("Macro", "Snippet", "Profile", "Temporary profile"):
        nameok(v)
    elif k in ("Text", "Open path"):
        check(v.strip() and "\0" not in v, "Enter a value")
    else:
        check(v == "")


def profile(p):
    check(type(p) == dict and set(p) <= set(BUTTONS))
    for b, bindings in p.items():
        check(type(bindings) == dict)
        for t, a in bindings.items():
            check(t in TRIGGERS[:-1] or t in ["Combo " + x for x in BUTTONS if x != b])
            if b.startswith("Scroll"):
                check(
                    t in ("Single", "Double", "Release"), "Wheel supports Single, Double or Release"
                )
            action(a)
            check(
                a[0] != "Temporary profile" or (t == "Hold" and not b.startswith("Scroll")),
                "Use Hold for temporary profiles",
            )
            if a[0] == "Original":
                raise ValueError("Remove the binding for Original")
            if t.startswith("Combo "):
                check(
                    not t[6:].startswith("Scroll"), "A wheel direction cannot be held as a partner"
                )
            if t.startswith("Combo "):
                check(
                    "Combo " + b not in p.get(t[6:], {}), "Combination already defined in reverse"
                )


def expand(rows):
    stack = []
    out = []
    check(type(rows) == list and len(rows) <= 20000)
    for row in rows:
        check(type(row) == list and len(row) == 3)
        d, k, v = row
        number(d, 0, 3600000)
        check(k in OPS and type(v) == str and len(v) < 80)
        if k == "Repeat":
            check(v.isdigit() and len(stack) < 8)
            number(int(v), 1, 500)
            stack.append((len(out), int(v)))
            out.append([d, "Wait", ""])
            continue
        if k == "End repeat":
            check(stack and not v, "Unmatched End repeat")
            start, n = stack.pop()
            out.append([d, "Wait", ""])
            check(len(out) + (len(out) - start) * (n - 1) <= 50000, "Repeat too large")
            out += out[start:] * (n - 1)
            continue
        if k == "Shortcut":
            chord(v)
        elif k.startswith("Key"):
            check(len(chord(v)) == 1)
        elif k.startswith("Mouse"):
            check(v in MOUSE[:5])
        elif k == "Wheel":
            check(v in MOUSE[5:])
        elif k == "Move":
            xy = v.split(",")
            check(len(xy) == 2, "Use x,y")
            for x in xy:
                number(int(x), -100000, 100000)
        else:
            check(not v)
        out.append(row)
    check(not stack and len(out) <= 50000, "Close each Repeat with End repeat")
    return out


def macro(m):
    check(type(m) == dict and set(m) == {"rows", "mode", "count", "speed", "category"})
    check(m["mode"] in ["Once", "Count", "While held", "Toggle"])
    number(m["count"], 1, 999)
    number(m["speed"], 10, 500)
    check(type(m["category"]) == str and len(m["category"]) <= 100)
    expand(m["rows"])


def upgrade(c):
    """Rename legacy keypad positions while preserving actions by signal."""
    out = deepcopy(c)
    out["version"] = 2
    s = out["signals"]
    if [s.get(b) for b in BUTTONS[7:11]] != ["Pad1", "Pad2", "Pad3", None]:
        return out  # Preserve manual calibration.
    names = {"G1": "G2", "G2": "G3", "G3": "G4", "G4": "G1"}
    out["signals"] = {names.get(b, b): v for b, v in s.items()}
    for n, p in out["profiles"].items():
        mapped = {}
        for b, bindings in p.items():
            dest = mapped[names.get(b, b)] = {}
            for t, (kind, value) in bindings.items():
                if t.startswith("Combo "):
                    t = "Combo " + names.get(t[6:], t[6:])
                if kind == "Toggle button":
                    value = names.get(value, value)
                dest[t] = [kind, value]
        out["profiles"][n] = mapped
    return out


def g3_layout(c, signal):
    check(signal in G3_INPUTS, "Use a confirmed keypad or Tab signal.")
    new = deepcopy(c)
    mapping = new["signals"]
    other = next((b for b, v in mapping.items() if b != "G3" and v == signal), None)
    check(not other, f"Already assigned to {other}. Use Set up G2–G4 to confirm the order.")
    mapping["G3"] = signal
    return validate(new)


def arrow_layout(c, signals):
    check(len(signals) == 2 and set(signals) == set(ARROWS), "Press each arrow once.")
    new = deepcopy(c)
    m = new["signals"]
    check(
        {m[b] for b in ARROWS} == set(ARROWS),
        "Use Calibrate to restore the arrow signals from other controls first.",
    )
    m.update(zip(ARROWS, signals))
    return validate(new)


def side_layout(c, signals):
    check(
        len(signals) == 3 and len(set(signals)) == 3 and set(signals) <= set(SIGNALS[7:]),
        "Press three distinct keypad buttons.",
    )
    new = deepcopy(c)
    m = new["signals"]
    for b in list(m):
        if b in SIDE_KEYS or (b == "G1" and m[b] in signals):
            del m[b]
    check(
        not set(signals).intersection(m.values()),
        "Another control uses a measured signal. Review calibration.",
    )
    m.update(zip(SIDE_KEYS, signals))
    return validate(new)


def validate(c):
    check(type(c) == dict and c.keys() == defaults().keys() and c["version"] in (1, 2, 3))
    if c["version"] == 1:
        c = upgrade(c)
    if c["version"] == 2:
        c = deepcopy(c)
        for name in ("Media", "Documents"):
            if name in c["profiles"]:
                suffix = 1
                while f"{name} (saved {suffix})" in c["profiles"]:
                    suffix += 1
                rename(c, "profiles", name, f"{name} (saved {suffix})")
            c["profiles"][name] = defaults()["profiles"][name]
        c["version"] = 3
    for key, fn in [
        ("profiles", profile),
        ("macros", macro),
        ("snippets", lambda s: check(type(s) == str and 0 < len(s) <= 8192)),
    ]:
        check(type(c[key]) == dict)
        for n, value in c[key].items():
            nameok(n)
            fn(value)
    check(
        set(BUILTINS) <= set(c["profiles"])
        and set(c["profiles"]["Original"]) <= set(SIDE_KEYS)
        and c["active"] in c["profiles"]
    )
    for p in c["profiles"].values():
        for b, bindings in p.items():
            for trigger, (k, v) in bindings.items():
                group = {
                    "Macro": "macros",
                    "Profile": "profiles",
                    "Temporary profile": "profiles",
                    "Snippet": "snippets",
                }.get(k)
                if group:
                    check(v in c[group], "Missing or still referenced item: " + v)
                    if k == "Macro" and c[group][v]["mode"] == "While held":
                        check(
                            trigger == "Single"
                            and not b.startswith("Scroll")
                            and not set(bindings) & {"Double", "Triple", "Long", "Hold", "Repeat"}
                            and not any("Combo " + b in m for m in p.values())
                            and not any(t.startswith("Combo ") for t in bindings),
                            "While held needs an immediate Single trigger",
                        )
            check(
                not ("Repeat" in bindings and ("Long" in bindings or "Hold" in bindings)),
                "Choose Repeat or Long / Hold",
            )
    s = c["signals"]
    check(
        type(s) == dict
        and set(s) <= set(BUTTONS)
        and set(s.values()) <= set(SIGNALS) | {"Tab"}
        and ("Tab" not in s.values() or s.get("G3") == "Tab")
        and len(s) == len(set(s.values()))
        and s.get("Left") == "Left"
        and set(MOUSE) <= set(s)
        and len(set(BUTTONS[7:11]) & set(s)) >= 3
    )
    for b, v in s.items():
        check(b.startswith("Scroll") == v.startswith("Scroll"))
    check(c["times"].keys() == TIMES.keys())
    for v in c["times"].values():
        number(v, 20, 5000)
    check(all(type(c[k]) == bool for k in ["light", "tray", "notify"]))
    check(type(c["geometry"]) == str and re.fullmatch("[0-9a-f]{0,1024}", c["geometry"]))
    check(
        type(c["hotkeys"]) == list
        and len(c["hotkeys"]) == 4
        and len(set(map(hotkey, c["hotkeys"]))) == 4,
        "Duplicate shortcut",
    )
    return c


def read(path):
    path = Path(path)
    check(path.stat().st_size <= 32000000, "File too large")
    return json.loads(path.read_text(encoding="utf8"))


def write(path, data):
    path = Path(path)
    tmp = path.with_suffix(".tmp")
    raw = json.dumps(data, ensure_ascii=False, indent=2).encode()
    check(len(raw) <= 32000000, "File too large")
    tmp.write_bytes(raw)
    os.replace(tmp, path)


class Store:
    def __init__(self, root):
        root.mkdir(exist_ok=True, parents=True)
        self.path = root / "config.json"
        self.back = root / "previous.json"
        self.good = root / "working.json"
        self.undo = []
        self.redo = []
        self.error = ""
        self.c = defaults()
        if self.path.exists():
            try:
                saved = read(self.path)
                self.c = validate(saved)
            except Exception:
                self.error = "Invalid settings isolated. Review backups in Settings."
                self.path.replace(root / "invalid.json")

            else:
                if saved["version"] in (1, 2):
                    backup = root / (
                        "before-side-key-update.json"
                        if saved["version"] == 1
                        else "before-gesture-update.json"
                    )
                    if not backup.exists():
                        write(backup, saved)
                    write(self.path, self.c)

    def commit(self, new, history=True):
        new = validate(new)
        if self.path.exists():
            write(self.back, self.c)
        write(self.path, new)
        if history:
            self.undo = (self.undo + [self.c])[-30:]
            self.redo.clear()
        self.c = new

    def travel(self, reverse=False):
        a, b = (self.redo, self.undo) if reverse else (self.undo, self.redo)
        if a:
            old = self.c
            self.commit(a[-1], False)
            a.pop()
            b.append(old)


def rename(c, group, old, new):
    nameok(new)
    check(new not in c[group], "Name in use")
    c[group][new] = c[group].pop(old)
    if group == "profiles" and c["active"] == old:
        c["active"] = new
    for p in c["profiles"].values():
        for bindings in p.values():
            for a in bindings.values():
                if (
                    a[0]
                    in {
                        "profiles": ["Profile", "Temporary profile"],
                        "macros": ["Macro"],
                        "snippets": ["Snippet"],
                    }[group]
                    and a[1] == old
                ):
                    a[1] = new
