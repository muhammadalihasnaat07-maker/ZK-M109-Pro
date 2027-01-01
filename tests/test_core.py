import unittest, tempfile
from core.engine import *


class Configuration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.s = Store(self.root)

    def test_persist_and_history(self):
        c = defaults()
        self.s.commit(c)
        p = deepcopy(c)
        p["active"] = "Gaming"
        self.s.commit(p)
        self.assertEqual(Store(self.root).c, p)
        self.assertEqual(read(self.s.back), c)
        self.s.travel()
        self.assertEqual(self.s.c, c)
        self.s.travel(True)
        self.assertEqual(self.s.c, p)
        write(self.s.good, c)
        self.s.commit(read(self.s.good))
        self.assertEqual(self.s.c, c)

    def test_profile_roundtrip(self):
        c = defaults()
        c["profiles"]["Desk"] = deepcopy(c["profiles"]["Gaming"])
        c["active"] = "Desk"
        rename(c, "profiles", "Desk", "Office")
        f = self.root / "profile.json"
        write(f, c["profiles"]["Office"])
        profile(read(f))
        self.s.commit(c)
        self.assertEqual(c["active"], "Office")

    def test_bad(self):
        self.s.path.write_text("{")
        self.assertTrue(Store(self.root).error)
        for change in [
            dict(active=3),
            dict(signals={"Left": "Left"}),
            dict(light=1),
            dict(hotkeys=["Ctrl+A"] * 4),
            dict(geometry="zz"),
            dict(macros={"x": {}}),
        ]:
            with self.assertRaises(ValueError):
                validate(defaults() | change)

    def test_actions(self):
        for k, v in PRESETS.items():
            chord(v)
            action([k, ""])
        for a in [
            ["Shell", "calc"],
            ["Website", "javascript:1"],
            ["Shortcut", "Ctrl+No"],
            ["Toggle button", "Left"],
        ]:
            with self.assertRaises(ValueError):
                action(a)

    def test_protect_original(self):
        c = defaults()
        c["profiles"]["Original"]["Left"] = {"Single": ["Disable", ""]}
        with self.assertRaises(ValueError):
            validate(c)

    def test_injection_release(self):
        calls = []

        def out(k, v):
            if v == "VK65":
                raise RuntimeError
            calls.append((k, v))

        with self.assertRaises(RuntimeError):
            perform("Shortcut", "Ctrl+A", out)
        self.assertEqual(calls, [("Key down", "VK17"), ("Key up", "VK17")])


class Timing(unittest.TestCase):
    def setup_engine(self, *triggers):
        self.calls = []
        self.g = Gestures(
            {"G1": {k: k for k in triggers}},
            TIMES,
            lambda b, a: self.calls.append(a),
            lambda b: None,
        )
        self.event = self.g.event

    def test_simple(self):
        self.setup_engine("Single")
        self.assertFalse(self.event("Left", True, 0))
        self.assertTrue(self.event("G1", True, 1))
        self.event("G1", True, 2)
        self.assertEqual(self.calls, ["Single"])

    def test_double(self):
        self.setup_engine("Single", "Double")
        for t in (0, 170):
            self.event("G1", True, t)
            self.event("G1", False, t + 10)
        self.g.tick(1000)
        self.assertEqual(self.calls, ["Double"])

    def test_timeout(self):
        self.setup_engine("Single", "Double")
        self.event("G1", True, 0)
        self.event("G1", False, 10)
        self.g.tick(289)
        self.assertFalse(self.calls)
        self.g.tick(290)
        self.assertEqual(self.calls, ["Single"])

    def test_hold(self):
        self.setup_engine("Single", "Long", "Hold", "Release")
        self.event("G1", True, 0)
        self.g.tick(499)
        self.assertFalse(self.calls)
        self.event("G1", False, 500)
        self.assertEqual(self.calls, ["Long", "Hold", "Release"])

    def test_repeat(self):
        self.setup_engine("Single", "Repeat")
        self.event("G1", True, 0)
        for t in (399, 400, 450, 490):
            self.g.tick(t)
        self.event("G1", False, 501)
        self.g.tick(700)
        self.assertEqual(self.calls, ["Repeat"] * 2)

    def test_pair(self):
        for first, last in [("G1", "G2"), ("G2", "G1")]:
            self.setup_engine("Single", "Combo G2")
            self.event(first, True, 1)
            self.event(last, True, 31)
            self.event(first, False, 100)
            self.event(last, False, 110)
            self.assertEqual(self.calls, ["Combo G2"])


class Playback(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.player = Player(lambda *args: self.calls.append(args))
        r = Recorder()
        r.add(5, "Key down", "Q")
        r.add(35, "Key up", "Q")
        self.m = dict(mode="Once", category="", speed=100, count=1, rows=r.rows)

    def test_timing(self):
        self.player.start("G1", self.m, 0)
        self.player.tick(29)
        self.assertEqual(len(self.calls), 1)
        self.player.tick(30)
        self.assertEqual(self.calls[-1], ("Key up", "Q"))

    def test_stop(self):
        self.player.start("G1", self.m, 0)
        self.player.tick(0)
        self.player.stop()
        self.player.tick(90)
        self.assertEqual(self.calls, [("Key down", "Q"), ("Key up", "Q")])

    def test_count(self):
        self.player.start("G1", self.m | dict(mode="Count", count=2), 0)
        for t in [0, 30, 40, 70]:
            self.player.tick(t)
        self.assertEqual(len(self.calls), 4)

    def test_repeat_block(self):
        self.assertEqual(
            len(expand([[0, "Repeat", "3"], *self.m["rows"], [0, "End repeat", ""]])), 12
        )

    def test_invalid(self):
        for row in [
            [0, "Python", "eval"],
            [1, "Move", "2"],
            [-1, "Wait", ""],
            [0, "Repeat", "500"],
            [0, "Key up", "Ctrl+C"],
        ]:
            with self.assertRaises(ValueError):
                expand([row])


class Reports(unittest.TestCase):
    def test_keyboard_candidates(self):
        self.assertEqual([pad(i, False) for i in range(79, 82)], SIGNALS[7:10])
        self.assertIsNone(pad(79, True))
        raw = bytes.fromhex("01 00 5B 00 00 00 00 00 01 00 00 00 00 00 00 00")
        self.assertEqual([r[2] for r in reports(raw * 3, 8, 6)], [91, 0] * 3)

    def test_unknown(self):
        data = bytes.fromhex("07 01 B4 17 00 07 01 B5 1F 00 07 01 B6 31 00")
        self.assertEqual([r[0] for r in reports(data, 5, 3)], [7] * 3)
        with self.assertRaises(ValueError):
            reports(data, 5, 4)
        for b in ["G1", *BUTTONS[11:]]:
            self.assertNotIn(b, defaults()["signals"])


class SideLayout(unittest.TestCase):
    def test_migration(self):
        old = defaults()
        old["version"] = 1
        old["signals"] = dict(zip(BUTTONS[:10], SIGNALS))
        old["profiles"]["Gaming"] = {
            "G1": {"Single": ["Shortcut", "Q"], "Combo G2": ["Toggle button", "G3"]},
            "G2": {"Single": ["Shortcut", "E"]},
            "G3": {"Single": ["Shortcut", "R"]},
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            write(root / "config.json", old)
            c = Store(root).c
            self.assertEqual(read(root / "before-side-key-update.json"), old)
            self.assertEqual(c, Store(root).c)
            self.assertEqual(c["profiles"]["Gaming"]["G2"]["Combo G3"], ["Toggle button", "G4"])
            self.assertEqual(c["profiles"]["Gaming"]["G4"]["Single"], ["Shortcut", "R"])
            self.assertNotIn("G1", c["signals"])
            self.assertEqual(c["signals"]["G2"], "Pad1")

    def test_custom_calibration_preserved(self):
        old = defaults()
        old["version"] = 1
        old["signals"]["G4"] = "Pad4"
        self.assertEqual(validate(old)["signals"], old["signals"])

    def test_layout_rejects_duplicates_and_left(self):
        for seq in [["Pad1", "Pad1", "Pad2"], ["Left", "Pad2", "Pad3"], ["Pad3"]]:
            with self.assertRaises(ValueError):
                side_layout(defaults(), seq)

    def test_new_signal_order(self):
        c = side_layout(defaults(), ["Pad2", "Pad1", "Pad4"])
        self.assertEqual([c["signals"][b] for b in SIDE_KEYS], ["Pad2", "Pad1", "Pad4"])
        self.assertEqual(c["signals"]["Left"], "Left")
        self.assertNotIn("Red trigger", c["signals"])
