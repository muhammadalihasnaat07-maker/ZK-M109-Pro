import unittest
from core.automatic import category, plans
from core.direct import ScanFilter
from core.model import defaults
from core.engine import perform


class Automatic(unittest.TestCase):
    def test_focus_priority(self):
        for exe in ("WinWord.EXE", "excel.exe", "POWERPNT.exe", "soffice.bin"):
            self.assertEqual(category(exe, "", True), "Documents")
        for exe in ("vlc.exe", "Spotify.exe", "Microsoft.Media.Player.exe"):
            self.assertEqual(category(exe, "", False), "Media")
        self.assertEqual(category("msedge.exe", "Draft - Google Docs", True), "Documents")
        self.assertEqual(category("chrome.exe", "Video - YouTube - Google Chrome", False), "Media")
        self.assertEqual(category("explorer.exe", "", True), "Media")
        self.assertEqual(category("explorer.exe", "YouTube", False), "Base")

    def test_actions(self):
        mapping = plans(defaults(), {})
        for name, expected in [
            ("Media", [[179], [175], [174]]),
            ("Documents", [[17, 67], [17, 89], [17, 90]]),
        ]:
            for scan, keys in zip([79, 80, 81], expected):
                events = []
                perform(*mapping[name][scan][1:], lambda k, v: events.append((k, int(v[2:]))))
                self.assertEqual(
                    events,
                    [("Key down", k) for k in keys] + [("Key up", k) for k in reversed(keys)],
                )

    def test_switch_during_press(self):
        f = ScanFilter(plans(defaults(), {})["Media"])
        self.assertTrue(f.handle(80, 40, 0, lambda: False, lambda s: True))
        f.plan = {}
        self.assertTrue(f.handle(80, 40, 128, None, None))
        self.assertFalse(f.handle(80, 40, 0, None, None))


class PressTests(unittest.TestCase):
    def setup_profile(self, name="Media", cfg=None):
        from core.engine import Gestures
        from core.model import TIMES
        from core.direct import direct_plan

        c = cfg or defaults()
        plan = direct_plan(dict(c, active=name))
        self.calls = []
        times = dict(TIMES)
        times["Double interval"] = 450 if name == "Media" else 300
        times["Long threshold"] = 400
        self.g = Gestures(
            plan.bindings, times, lambda b, a: self.calls.append((b, a[0])), lambda b: None
        )

    def tap(self, b, t):
        self.g.event(b, True, t)
        self.g.event(b, False, t + 60)

    def test_volume_until_release(self):
        for b, action in [("G3", "Volume up"), ("G4", "Volume down")]:
            self.setup_profile()
            self.tap(b, 0)
            self.g.tick(509)
            self.assertEqual(self.calls, [])
            self.g.tick(510)
            self.g.event(b, True, 600)
            for t in [1000, 1119, 1120]:
                self.g.tick(t)
            self.g.event(b, False, 1150)
            self.g.tick(1500)
            self.assertEqual(self.calls, [(b, action)] * 3)

    def test_double_defaults(self):
        for name, b, action in [
            ("Media", "G3", "Next track"),
            ("Media", "G4", "Previous track"),
            ("Documents", "G2", "Paste"),
        ]:
            self.setup_profile(name)
            self.tap(b, 0)
            self.tap(b, 200)
            self.g.tick(1200)
            self.assertEqual(self.calls, [(b, action)])

    def test_mixed_and_slow(self):
        self.setup_profile()
        self.tap("G3", 0)
        self.tap("G4", 300)
        self.tap("G3", 1000)
        self.g.tick(1600)
        self.assertEqual(
            self.calls, [("G3", "Volume up"), ("G4", "Volume down"), ("G3", "Volume up")]
        )

    def test_four_distinct_gestures_every_profile(self):
        c = defaults()
        c["profiles"]["New"] = {}
        for name, p in c["profiles"].items():
            for b in ("G2", "G3", "G4"):
                p[b] = {
                    "Single": ["Cut", ""],
                    "Double": ["Undo", ""],
                    "Triple": ["Copy", ""],
                    "Long": ["Save", ""],
                }
                for n, action in enumerate(["Cut", "Undo", "Copy", "Save"], 1):
                    self.setup_profile(name, c)
                    if n < 4:
                        for i in range(n):
                            self.tap(b, i * 175)
                    else:
                        self.g.event(b, True, 0)
                        self.g.tick(500)
                        self.g.event(b, False, 1200)
                    self.g.tick(2000)
                    self.assertEqual(self.calls, [(b, action)], (name, b, n))

    def test_triple_only(self):
        c = defaults()
        c["profiles"]["Original"]["G2"] = {"Triple": ["Mute", ""]}
        self.setup_profile("Original", c)
        self.tap("G2", 0)
        self.g.tick(500)
        self.assertFalse(self.calls)
        for t in (600, 800, 1000):
            self.tap("G2", t)
        self.assertEqual(self.calls, [("G2", "Mute")])

    def test_migrate_saved_names(self):
        from core.model import validate

        c = defaults()
        c["version"] = 2
        c["profiles"].pop("Documents")
        c["profiles"]["Media"] = {"G3": {"Single": ["Mute", ""]}}
        c["active"] = "Media"
        upgraded = validate(c)
        self.assertEqual(upgraded["active"], "Media (saved 1)")
        self.assertEqual(upgraded["profiles"]["Media (saved 1)"], c["profiles"]["Media"])
        self.assertEqual(upgraded["profiles"]["Documents"], defaults()["profiles"]["Documents"])
        self.assertEqual(validate(upgraded), upgraded)


class PlayerRoutes(unittest.IsolatedAsyncioTestCase):
    def test_shortcuts(self):
        from core.automatic import track_shortcut

        for exe, title, pair in [
            ("chrome.exe", "Clip - YouTube - Google Chrome", ["Shift+N", "Shift+P"]),
            ("Spotify.exe", "", ["Ctrl+Right", "Ctrl+Left"]),
            ("vlc.exe", "", ["N", "P"]),
            ("wmplayer.exe", "", ["Ctrl+F", "Ctrl+B"]),
            ("msedge.exe", "Other tab", [None, None]),
        ]:
            self.assertEqual([track_shortcut(exe, title, f) for f in [True, False]], pair)

    async def test_session_skip(self):
        from core.automatic import skip_session
        from unittest.mock import MagicMock, AsyncMock

        manager = MagicMock()
        session = manager.get_current_session.return_value
        session.try_skip_next_async = AsyncMock(return_value=True)
        session.try_skip_previous_async = AsyncMock(return_value=True)
        self.assertTrue(await skip_session(manager, True))
        self.assertTrue(await skip_session(manager, False))
        session.get_playback_info.return_value.controls.is_previous_enabled = False
        self.assertFalse(await skip_session(manager, False))
        session.try_skip_previous_async.assert_awaited_once()
        session.try_skip_next_async.assert_awaited_once()


class GamingTests(unittest.TestCase):
    def test_game_priority_and_edits(self):
        self.assertEqual(category("CS2.EXE", "", True), "Gaming")
        self.assertEqual(category("foo.exe", "", True, {"foo.exe"}), "Gaming")
        self.assertEqual(category("CS2.EXE", "", True, set()), "Media")
        c = defaults()
        c["profiles"]["Gaming"]["G4"]["Single"] = ["Shortcut", "Ctrl+R"]
        self.assertEqual(plans(c, {})["Gaming"][81], ("G4", "Shortcut", "Ctrl+R"))
        self.assertEqual(c["active"], "Original")


class WheelTests(unittest.TestCase):
    def test_wheel_wrap_focus_override_and_fallback(self):
        from core.automatic import ProfileCycle

        c = defaults()
        c["profiles"]["Editing"] = {"G2": {"Single": ["Shortcut", "F7"]}}
        routes = plans(c, {})
        cycle = ProfileCycle(c, routes)
        self.assertEqual(cycle.update("Base", 1), "Base")
        self.assertEqual(cycle.update("Base", 1, 1), "profile/Productivity")
        self.assertEqual(cycle.update("Base", 1, 1), "profile/Editing")
        self.assertEqual(cycle.update("Base", 1, 1), "Media")
        self.assertEqual(cycle.update("Base", 1, -1), "profile/Editing")
        self.assertEqual(cycle.update("Documents", 2), "Documents")
        self.assertEqual(cycle.update("Documents", 2, -1), "Media")
        self.assertEqual(cycle.resolve("Documents", 2), "Media")
        self.assertEqual(cycle.update("Documents", 3), "Documents")
        self.assertEqual(cycle.update("Base", 4), "profile/Editing")
        self.assertEqual(routes["profile/Editing"][79], ("G2", "Shortcut", "F7"))

    def test_every_profile_both_directions(self):
        from core.automatic import ProfileCycle, wheel_plan

        c = defaults()
        c["profiles"]["Media"] = {}
        c["profiles"]["Studio"] = {
            "G2": {"Single": ["Shortcut", "F7"], "Double": ["Copy", ""]},
            "G3": {"Single": ["Macro", "Example"]},
        }
        c["active"] = "Studio"
        routes = plans(c, wheel_plan(c, "Studio")[0], wheel=True)
        cycle = ProfileCycle(c, routes)
        self.assertEqual(len(cycle.names), len(c["profiles"]))
        self.assertEqual(routes["Base"], {79: ("G2", "Shortcut", "F7")})
        self.assertIn("Base", cycle.limited)
        for step in (1, -1):
            visited = [cycle.update("Base", 1, step) for _ in cycle.names]
            self.assertEqual(set(visited), set(cycle.names))
            self.assertEqual(visited[-1], "Base")
