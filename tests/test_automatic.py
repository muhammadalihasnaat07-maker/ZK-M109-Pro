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


class VolumeTests(unittest.TestCase):
    def setUp(self):
        from core.direct import MediaVolume

        self.v = MediaVolume()

    def tap(self, scan, t):
        return self.v.press(scan, 1, t) + self.v.update(t + 60, 1, True, True)

    def test_taps_and_holds(self):
        v = self.v
        for scan, action in [(80, "Volume up"), (81, "Volume down")]:
            out = [(scan, action)]
            self.assertEqual(self.tap(scan, 0), [])
            self.assertEqual(v.update(509, 1, True), [])
            self.assertEqual(v.update(510, 1, True), out)
            v.press(scan, 1, 500)
            self.assertEqual(v.update(900, 1, True), out)
            self.assertEqual(v.update(1019, 1, True), [])
            self.assertEqual(v.update(1020, 1, True), out)
            self.assertEqual(v.update(1050, 1, True, True), [])
            self.assertEqual(v.update(1400, 1, True), [])

    def test_volume_cancel(self):
        for hwnd, media in [(2, True), (1, False)]:
            self.tap(80, 0)
            self.assertEqual(self.v.update(400, hwnd, media), [])
            self.assertIsNone(self.v.scan)

    def test_doubles(self):
        for scan, action in [(80, "Next track"), (81, "Previous track")]:
            self.assertEqual(self.tap(scan, 0) + self.tap(scan, 200), [(scan, action)])
            self.assertEqual(self.v.update(1000, 1, True), [])

    def test_mixed_and_slow(self):
        self.assertEqual(self.tap(80, 0), [])
        self.assertEqual(self.tap(81, 300), [(80, "Volume up")])
        self.assertEqual(self.v.update(810, 1, True), [(81, "Volume down")])
        self.assertEqual(self.tap(80, 700) + self.tap(80, 1250), [(80, "Volume up")])


class DocumentTests(unittest.TestCase):
    def test_single_double_and_cancel(self):
        from core.direct import DocumentG2

        d = DocumentG2()
        self.assertIsNone(d.step(1, True, 0, 79))
        self.assertIsNone(d.step(1, True, 299))
        self.assertEqual(d.step(1, True, 300), "Copy")
        self.assertIsNone(d.step(1, True, 500, 79))
        self.assertEqual(d.step(1, True, 700, 79), "Paste")
        self.assertIsNone(d.step(1, True, 1000))
        d.step(1, True, 1200, 79)
        self.assertIsNone(d.step(2, True, 1600))
        d.step(2, True, 1800, 79)
        self.assertIsNone(d.step(2, False, 2200))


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
        self.assertEqual(len(cycle.names), len(c["profiles"]) + 2)
        self.assertEqual(routes["Base"], {79: ("G2", "Shortcut", "F7")})
        self.assertIn("Base", cycle.limited)
        for step in (1, -1):
            visited = [cycle.update("Base", 1, step) for _ in cycle.names]
            self.assertEqual(set(visited), set(cycle.names))
            self.assertEqual(visited[-1], "Base")
