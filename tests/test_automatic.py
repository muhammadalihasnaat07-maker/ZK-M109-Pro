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
            ("Documents", [[17, 90], [17, 89], [17, 86]]),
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
    def test_taps_and_holds(self):
        from core.direct import MediaVolume

        v = MediaVolume()
        for scan, tap, hold in [(80, "Volume up", "Volume up"), (81, "Volume down", "Volume down")]:
            v.press(scan, 1, 0)
            self.assertIsNone(v.update(350, 1, True))
            self.assertEqual(v.update(399, 1, True, True), tap)
            v.press(scan, 1, 0)
            self.assertEqual(v.update(400, 1, True), hold)
            self.assertIsNone(v.update(519, 1, True))
            self.assertEqual(v.update(520, 1, True), hold)
            self.assertIsNone(v.update(540, 1, True, True))
            self.assertIsNone(v.update(900, 1, True))
            v.press(scan, 1, 0)
            self.assertEqual(v.update(401, 1, True, True), hold)

    def test_volume_cancel(self):
        from core.direct import MediaVolume

        v = MediaVolume()
        for hwnd, media in [(2, True), (1, False)]:
            v.press(80, 1, 0)
            self.assertIsNone(v.update(500, hwnd, media))
            self.assertIsNone(v.update(600, 1, True, True))
