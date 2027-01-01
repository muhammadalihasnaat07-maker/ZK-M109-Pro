from ui.window import *
import tempfile, unittest
from unittest.mock import patch
from PySide6.QtTest import QTest


class Interface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.w = w = Window(Store(Path(tmp.name)))
        w.show()
        self.app.processEvents()

    def tearDown(self):
        self.w.shutdown()
        self.w.hide()
        self.w.deleteLater()
        self.app.processEvents()

    def test_views(self):
        w = self.w
        for i in range(9):
            w.go(i)
            self.app.processEvents()
            self.assertEqual(w.stack.currentIndex(), i)
        w.options[0].setChecked(True)
        w.saveprefs()
        self.assertTrue(w.c["light"])
        QTest.qWait(170)
        self.assertFalse(w.grab().isNull())
        self.assertTrue(w.mouse.svg.isValid())
        self.assertFalse(w.windowIcon().isNull())

    def test_connections(self):
        w = self.w
        d = {1: ("MI_00", "a", 1, 2, None), 2: ("MI_01", "a", 1, 6, None)}
        w.connected(d)
        self.assertEqual(w.device, "a")
        w.observe("Pad1", True, "SC 04F")
        self.assertIn("G1", w.mouse.live)
        w.enabled = True
        w.connected({})
        self.assertFalse(w.enabled)
        self.assertIsNone(w.device)
        w.connected(d)
        self.assertFalse(w.enabled)
        w.connected({})
        w.connected(d | {3: ("MI_00", "b", 1, 2, None)})
        self.assertIsNone(w.device)

    def test_edit(self):
        w = self.w
        w.activate("Productivity")
        w.pick("G4")
        self.assertFalse(w.applybtn.isEnabled())
        w.pick("G1")
        w.act.setCurrentText("Shortcut")
        w.arg.setCurrentText("Ctrl+X")
        w.assign()
        self.assertEqual(w.c["profiles"]["Productivity"]["G1"]["Single"], ["Shortcut", "Ctrl+X"])
        w.undo()
        self.assertEqual(w.act.currentText(), "Copy")

    def test_studio(self):
        s = self.w.studio
        s.name.setText("Example")
        s.val.setText("F2")
        s.edit("Add")
        s.edit("Duplicate")
        s.edit("Undo")
        s.save()
        self.assertEqual(self.w.c["macros"]["Example"]["rows"], [[50, "Shortcut", "F2"]])

    def test_import(self):
        w = self.w
        f = w.store.path.with_name("profile.json")
        with (
            patch("ui.window.choose", return_value=str(f)),
            patch("ui.window.ask", return_value=True),
        ):
            w.manage("profiles", "Export", "Gaming")
            o = read(f)
            o["name"] = "New"
            write(f, o)
            w.manage("profiles", "Import")
            self.assertEqual(w.c["profiles"]["New"], w.c["profiles"]["Gaming"])

    def test_fail_closed(self):
        w = self.w
        with self.assertRaises(ValueError):
            w.toggle()
        self.assertFalse(w.enabled)

    def test_held_shortcut_cleanup(self):
        w = self.w
        with patch("ui.runtime.win", create=True) as native:
            w.hold_output("G1", "Shortcut", "Ctrl+A")
            w.stop()
            self.assertEqual(
                [c.args for c in native.output.call_args_list],
                [
                    ("Key down", "VK17"),
                    ("Key down", "VK65"),
                    ("Key up", "VK65"),
                    ("Key up", "VK17"),
                ],
            )

    def test_full_queue(self):
        w = self.w
        w.activate("Gaming")
        w.newgesture("Gaming")
        w.enabled = True
        with patch("ui.runtime.win", create=True) as native:
            w.gesture.event("G1", True, now())
            w.gesture.event("G1", False, now())
            w.tick()
            self.assertEqual(
                [c.args for c in native.output.call_args_list],
                [("Key down", "VK81"), ("Key up", "VK81")],
            )
