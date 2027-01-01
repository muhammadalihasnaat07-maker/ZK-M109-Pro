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
            ("Media", [[179], [174], [175]]),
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
