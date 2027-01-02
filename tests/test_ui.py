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
        self.assertIn("G2", w.mouse.live)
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
        w.pick("G1")
        self.assertFalse(w.applybtn.isEnabled())
        w.pick("G2")
        w.act.setCurrentText("Shortcut")
        w.arg.setCurrentText("Ctrl+X")
        w.assign()
        self.assertEqual(w.c["profiles"]["Productivity"]["G2"]["Single"], ["Shortcut", "Ctrl+X"])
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
            w.hold_output("G2", "Shortcut", "Ctrl+A")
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
            w.gesture.event("G2", True, now())
            w.gesture.event("G2", False, now())
            w.tick()
            self.assertEqual(
                [c.args for c in native.output.call_args_list],
                [("Key down", "VK81"), ("Key up", "VK81")],
            )

    def test_guided_three_presses(self):
        w = self.w
        w.connected({1: ("MI_00", "a", 1, 2, None)})

        def simulate():
            dialog = QApplication.activeModalWidget()
            for s in ["Left", "Pad2", "Pad2", "Pad1", "Pad4"]:
                w.observe(s, True, "keyboard")
                w.observe(s, False, "keyboard")
            dialog.accept()

        QTimer.singleShot(50, simulate)
        w.diag.side_wizard()
        self.assertEqual([w.physical(x) for x in ["Pad2", "Pad1", "Pad4"]], SIDE_KEYS)
        self.assertFalse(w.enabled)

    def test_shared_remapping_and_edit(self):
        from unittest.mock import MagicMock

        w = self.w
        w.connected({1: ("MI_00", "a", 1, 2, None)})
        w.activate("Gaming")
        w.native = MagicMock(ids=[101, 102, 103, 104])
        with patch("ui.window.ask", return_value=False):
            w.enable_from_ui()
            self.assertFalse(w.enabled)
        with patch("ui.window.ask", return_value=True), patch("ui.runtime.win", create=True) as api:
            w.enable_from_ui()
            self.assertTrue(w.enabled)
            api.app_foreground.return_value = True
            self.assertFalse(w.input_event("Pad1", True, "VK97"))
            api.app_foreground.return_value = False
            for i, v in enumerate([81, 69, 82], 1):
                self.assertTrue(w.input_event("Pad" + str(i), True, "VK" + str(96 + i)))
                self.assertTrue(w.input_event("Pad" + str(i), False, "VK" + str(96 + i)))
                w.tick()
                self.assertEqual(
                    [c.args for c in api.output.call_args_list],
                    [("Key down", "VK" + str(v)), ("Key up", "VK" + str(v))],
                )
                api.output.reset_mock()
            w.pick("G4")
            w.act.setCurrentText("Shortcut")
            w.arg.setCurrentText("F5")
            w.assign()
            self.assertTrue(w.enabled)
            w.input_event("Pad3", True, "VK99")
            w.input_event("Pad3", False, "VK99")
            w.tick()
            api.output.assert_any_call("Key down", "VK116")
            self.assertIn("G4", w.diag.last_action.text())
            w.hot(3)
            self.assertFalse(w.input_event("Pad1", True, "VK97"))

    def test_arrow_calibration_both_orders(self):
        w = self.w
        w.connected({1: ("MI_00", "a", 1, 2, None)})
        w.activate("Productivity")
        old = deepcopy(w.c)
        for order in [ARROWS[::-1], ARROWS]:

            def simulate():
                dialog = QApplication.activeModalWidget()
                for signal in ["Left", "Pad1", order[0], order[0], order[1]]:
                    w.observe(signal, True, "mouse")
                    w.observe(signal, False, "mouse")
                dialog.accept()

            QTimer.singleShot(30, simulate)
            w.diag.side_wizard(arrows=True)
            self.assertEqual([w.physical(s) for s in order], ARROWS)
            self.assertEqual(w.c["profiles"], old["profiles"])
            self.assertEqual(w.c["signals"]["G2"], old["signals"]["G2"])
            self.assertFalse(w.enabled)
            self.assertEqual(Store(w.store.path.parent).c, w.c)
            for signal, action in zip(order, ["Forward", "Back"]):
                self.assertEqual(
                    w.c["profiles"]["Productivity"][w.physical(signal)]["Single"][0], action
                )

    def test_arrow_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            arrow_layout(defaults(), ["Upper arrow"] * 2)

    def test_keypad_navigation_cannot_change_editor(self):
        w = self.w
        w.activate("Gaming")
        w.pick("G2")
        for selector in (w.act, w.trigger, w.buttons, w.active):
            selector.setFocus()
            before = selector.currentText()
            for key in [Qt.Key_End, Qt.Key_Down, Qt.Key_PageDown, Qt.Key_1, Qt.Key_2, Qt.Key_3]:
                QTest.keyClick(selector, key, Qt.KeypadModifier)
                self.assertEqual(before, selector.currentText())
        self.assertEqual(w.target(), ("G2", "Single"))
        self.assertEqual(w.arg.currentText(), "Q")

    def test_remove_other_triggers(self):
        w = self.w
        c = deepcopy(w.c)
        c["active"] = "Gaming"
        p = c["profiles"]["Gaming"]
        p["G2"]["Release"] = ["Paste", ""]
        p["G3"]["Combo G2"] = ["Copy", ""]
        w.commit(c)
        w.pick("G2")
        self.assertFalse(w.only.isHidden())
        w.only.setChecked(True)
        w.act.setCurrentText("Mute")
        with patch("ui.window.ask", return_value=False):
            w.assign()
            self.assertIn("Release", w.c["profiles"]["Gaming"]["G2"])
        with patch("ui.window.ask", return_value=True):
            w.assign()
        result = w.c["profiles"]["Gaming"]
        self.assertEqual(result["G2"], {"Single": ["Mute", ""]})
        self.assertNotIn("Combo G2", result["G3"])
        self.assertIn("Single", result["G3"])

    def test_interception_check_and_resume(self):
        from unittest.mock import MagicMock

        w = self.w
        w.connected({1: ("MI_00", "a", 1, 2, None)})
        w.activate("Gaming")
        w.pick("G2")
        w.act.setCurrentText("Copy")
        w.native = MagicMock(ids=[104])
        seen = []
        with patch("ui.window.ask", return_value=True), patch("ui.runtime.win", create=True) as api:
            w.apply_on.click()
            self.assertTrue(w.enabled)
            api.app_foreground.return_value = True

            def simulate():
                d = w.key_test
                try:
                    for i, b in enumerate(SIDE_KEYS, 1):
                        s = f"Pad{i}"
                        for down in (True, False):
                            seen.append(w.input_event(s, down, f"VK{96+i}"))
                            w.observe(s, down, "test")
                    d.update_rows()
                    seen.extend([d.rows[b][1].text() for b in SIDE_KEYS])
                    w.tick()
                finally:
                    d.accept()

            QTimer.singleShot(30, simulate)
            w.diag.check_keys()
            self.assertEqual(seen, [True] * 6 + ["Mouse   •   Intercepted"] * 3)
            api.output.assert_not_called()
            self.assertTrue(w.enabled)
            self.assertIsNone(w.key_test)
            api.app_foreground.return_value = False
            for down in (True, False):
                self.assertTrue(w.input_event("Pad1", down, "VK35"))
            w.tick()
            self.assertEqual(
                [c.args for c in api.output.call_args_list],
                [
                    ("Key down", "VK17"),
                    ("Key down", "VK67"),
                    ("Key up", "VK67"),
                    ("Key up", "VK17"),
                ],
            )
            self.assertIn("G2", w.diag.last_action.text())
            self.assertIn("Copy", w.diag.last_action.text())

    def test_apply_enable_declined(self):
        w = self.w
        w.activate("Gaming")
        w.pick("G3")
        w.act.setCurrentText("Scroll down")
        with patch("ui.window.ask", return_value=False):
            w.apply_on.click()
        self.assertFalse(w.enabled)
        self.assertEqual(w.c["profiles"]["Gaming"]["G3"]["Single"], ["Scroll down", ""])

    def test_identify_g3_twice(self):
        w = self.w
        w.connected({1: ("MI_00", "a", 1, 2, None)})
        w.activate("Gaming")
        seen = []

        def simulate():
            d = QApplication.activeModalWidget()
            save = next(b for b in d.findChildren(QPushButton) if b.text() == "Save G3 signal")
            for down in [True, True, False, True, False]:
                w.observe("Tab", down, "SC 00F VK 09")
                seen.append(save.isEnabled())
            if save.isEnabled():
                save.click()
            else:
                d.reject()

        QTimer.singleShot(30, simulate)
        w.diag.identify_g3()
        self.assertEqual(seen, [False, False, False, False, True])
        self.assertEqual(w.physical("Tab"), "G3")
        self.assertIsNone(w.physical("Pad2"))
        self.assertEqual(w.target(), ("G3", "Single"))
        self.assertFalse(w.tab_consent)
        self.assertFalse(w.enabled)
        self.assertEqual(w.arg.currentText(), "E")

    def test_mixed_g3_rejected(self):
        w = self.w
        w.connected({1: ("MI_00", "a", 1, 2, None)})
        seen = []

        def simulate():
            d = QApplication.activeModalWidget()
            for signal in ["Tab", "Pad2", "Tab"]:
                for down in (True, False):
                    w.observe(signal, down, "test")
            seen.append(
                next(
                    b for b in d.findChildren(QPushButton) if b.text() == "Save G3 signal"
                ).isEnabled()
            )
            d.reject()

        QTimer.singleShot(20, simulate)
        w.diag.identify_g3()
        self.assertEqual(seen, [False])
        self.assertEqual(w.physical("Pad2"), "G3")

    def test_tab_consent_and_modifiers(self):
        from unittest.mock import MagicMock

        w = self.w
        w.connected({1: ("MI_00", "a", 1, 2, None)})
        w.activate("Gaming")
        w.native = MagicMock(ids=[104])
        w.shared = True
        w.toggle()
        self.assertFalse(w.input_event("Tab", True, "VK9"))
        w.commit(g3_layout(w.c, "Tab"))
        with patch("ui.runtime.ask", return_value=False):
            w.toggle()
        self.assertFalse(w.enabled)
        with (
            patch("ui.runtime.ask", return_value=True),
            patch("ui.runtime.win", create=True) as api,
        ):
            api.app_foreground.return_value = False
            api.modifier_down.return_value = True
            w.toggle()
            self.assertFalse(w.input_event("Tab", True, "VK9"))
            self.assertFalse(w.input_event("Tab", False, "VK9"))
            api.modifier_down.return_value = False
            self.assertTrue(w.input_event("Tab", True, "VK9"))
            self.assertTrue(w.input_event("Tab", False, "VK9"))
            w.tick()
            self.assertEqual(
                [c.args for c in api.output.call_args_list],
                [("Key down", "VK69"), ("Key up", "VK69")],
            )
            w.stop()
            self.assertFalse(w.tab_consent)
            self.assertFalse(w.input_event("Tab", True, "VK9"))

    def test_repair_emergency_with_unrelated_conflict(self):
        from unittest.mock import MagicMock

        w = self.w
        w.connected({1: ("MI_00", "a", 1, 2, None)})
        w.activate("Gaming")
        c = deepcopy(w.c)
        c["hotkeys"][3] = "Ctrl+Alt+F12"
        w.commit(c)
        native = w.native = MagicMock(ids=[101, 103])

        def register(keys):
            native.ids = [101, 103]
            if keys[3] == "Ctrl+Alt+K":
                native.ids.append(104)
            return 104 in native.ids

        native.hotkeys.side_effect = register
        native.emergency_candidate.return_value = "Ctrl+Alt+K"
        with patch("ui.window.ask", return_value=False):
            w.enable_from_ui()
        self.assertFalse(w.enabled)
        self.assertEqual(w.c["hotkeys"][3], "Ctrl+Alt+F12")
        with patch("ui.window.ask", return_value=True):
            w.enable_from_ui()
        self.assertTrue(w.enabled)
        self.assertIn("Ctrl+Alt+K", w.stopkey.text())
        self.assertEqual(Store(w.store.path.parent).c["hotkeys"][3], "Ctrl+Alt+K")
        w.hot(3)
        self.assertFalse(w.enabled)

    def test_emergency_candidate_lost_before_save(self):
        from unittest.mock import MagicMock

        w = self.w
        w.activate("Gaming")
        w.native = MagicMock(ids=[101, 102, 103])
        w.native.hotkeys.return_value = False
        w.native.emergency_candidate.return_value = "Ctrl+Shift+F9"
        with (
            patch("ui.window.ask", return_value=True),
            self.assertRaisesRegex(ValueError, "Windows could not register"),
        ):
            w.enable_from_ui()
        self.assertFalse(w.enabled)
        self.assertNotIn(104, w.native.ids)
        self.assertEqual(w.c["hotkeys"][3], "Ctrl+Alt+K")

    def gkey_setup(self):
        from unittest.mock import MagicMock

        w = self.w
        w.connected({1: ("MI_00", "chosen", 1, 2, None)})
        w.native = MagicMock(ids=[104])
        return w

    def test_gkey_test_no_profile_change(self):
        w = self.gkey_setup()
        saved = deepcopy(w.c)
        with (
            patch("ui.runtime.ask", return_value=True),
            patch("ui.runtime.win", create=True) as api,
        ):
            w.start_gkeys(True)
            api.app_foreground.return_value = False
            routes = w.native.register_gkeys.call_args.args[0]
            self.assertEqual(set(routes), {97, 98, 99})
            for vk in routes:
                w.gkey_pressed(*routes[vk])
            self.assertEqual(
                [c.args[1] for c in api.output.call_args_list],
                ["VK81", "VK81", "VK69", "VK69", "VK82", "VK82"],
            )
            self.assertIn("sent R", w.diag.last_action.text())
            w.hot(3)
            w.native.clear_gkeys.assert_called_once()
            w.gkey_pressed(*routes[97])
            self.assertEqual(api.output.call_count, 6)
            self.assertFalse(w.enabled)
            self.assertEqual(w.c, saved)

    def test_gkey_decline_and_send_error(self):
        w = self.gkey_setup()
        w.activate("Productivity")
        w.diag.navigation.setChecked(True)
        with patch("ui.runtime.ask", return_value=False):
            w.start_gkeys()
        w.native.register_gkeys.assert_not_called()
        with (
            patch("ui.runtime.ask", return_value=True),
            patch("ui.runtime.win", create=True) as api,
        ):
            w.start_gkeys()
            route = w.native.register_gkeys.call_args.args[0][40]
            self.assertEqual(route, ("Down", "G3", "Paste", ""))
            api.app_foreground.return_value = True
            w.gkey_pressed(*route)
            api.output.assert_not_called()
            api.app_foreground.return_value = False
            api.output.side_effect = OSError()
            w.gkey_pressed(*route)
            self.assertIn("failed", w.diag.last_action.text())
            self.assertFalse(w.enabled)
            w.native.clear_gkeys.assert_called_once()

    def test_unconfirmed_raw_signal(self):
        w = self.gkey_setup()
        with patch("ui.runtime.ask", return_value=True):
            w.start_gkeys(True)
        w.observe("Pad2", True, "SC 050 VK 28")
        QTest.qWait(260)
        self.assertIn("No matching interception", w.diag.last_action.text())
        w.observe("Pad3", True, "SC 051 VK 22")
        w.stop()
        QTest.qWait(260)
        self.assertIn("stopped", w.diag.last_action.text())

    def test_direct_button_saves_starts_and_stops(self):
        from queue import SimpleQueue

        w = self.gkey_setup()
        w.activate("Gaming")
        w.pick("G3")
        w.act.setCurrentText("Scroll down")
        with (
            patch("ui.runtime.ask", return_value=True),
            patch("ui.runtime.win", create=True) as api,
        ):
            worker = api.DirectKeys.return_value
            worker.events = SimpleQueue()
            w.direct_btn.click()
            plan = api.DirectKeys.call_args.args[0]
            self.assertEqual(plan[80], ("G3", "Scroll down", ""))
            self.assertEqual(w.c["profiles"]["Gaming"]["G3"]["Single"], ["Scroll down", ""])
            self.assertTrue(w.enabled)
            worker.events.put((80, "G3 sent Scroll down"))
            w.poll_direct()
            self.assertIn("Scroll down", w.diag.last_action.text())
            w.connected({})
            worker.close.assert_called_once()
            self.assertFalse(w.enabled)
            self.assertFalse(w.direct_timer.isActive())

    def test_auto_profiles_and_fallback(self):
        from queue import SimpleQueue

        w = self.gkey_setup()
        w.activate("Gaming")
        saved = deepcopy(w.c)
        w.background_media.setChecked(True)
        with (
            patch("ui.runtime.ask", return_value=True),
            patch("ui.runtime.win", create=True) as api,
            patch("core.automatic.Playback") as monitor,
        ):
            driver = api.DirectKeys.return_value
            driver.events = SimpleQueue()
            api.active_category.return_value = "Media"
            w.auto_start.click()
            self.assertTrue(w.enabled)
            for name, expected in [
                ("Media", ["Play/pause", "Volume up", "Volume down"]),
                ("Documents", ["Copy", "Redo", "Undo"]),
                ("Base", ["Shortcut"] * 3),
            ]:
                api.active_category.return_value = name
                w.refresh_auto()
                self.assertEqual([v[1] for v in driver.filter.plan.values()], expected)
                self.assertIn(name if name != "Base" else "Gaming", w.modeinfo.text())
            self.assertEqual(w.c, saved)
            w.hot(3)
            monitor.return_value.stop.set.assert_called_once()
            self.assertFalse(w.auto_timer.isActive())
            self.assertFalse(w.enabled)

    def test_auto_original_and_no_playback(self):
        w = self.gkey_setup()
        w.background_media.setChecked(False)
        with (
            patch("ui.runtime.ask", return_value=True),
            patch("ui.runtime.win", create=True) as api,
            patch("core.automatic.Playback") as monitor,
        ):
            api.active_category.return_value = "Base"
            w.auto_start.click()
            monitor.assert_not_called()
            self.assertEqual(w.direct.filter.plan, {})
            api.active_category.return_value = "Documents"
            w.refresh_auto()
            self.assertEqual(w.direct.filter.plan[81], ("G4", "Undo", ""))
            w.connected({})
            self.assertIsNone(w.auto_routes)

    def test_auto_boot_persistence_and_stop(self):
        from unittest.mock import MagicMock
        from queue import SimpleQueue

        w = self.gkey_setup()
        w.background_media.setChecked(False)
        with (
            patch("ui.runtime.ask", return_value=True) as consent,
            patch("ui.runtime.win", create=True) as api,
        ):
            api.active_category.return_value = "Base"
            api.DirectKeys.return_value.events = SimpleQueue()
            w.auto_boot.click()
            self.assertTrue(w.auto_routes)
            self.assertEqual(consent.call_count, 1)
            w.stop()
            self.assertFalse(w.boot_pending)
            second = Window(Store(w.store.path.parent))
            try:
                self.assertTrue(second.auto_boot.isChecked())
                self.assertFalse(second.background_media.isChecked())
                second.native = MagicMock(ids=[104])
                second.boot_pending = True
                second.resume_auto()
                self.assertFalse(second.enabled)
                second.connected({1: ("MI_00", "chosen", 1, 2, None)})
                self.app.processEvents()
                self.assertTrue(second.auto_routes)
                self.assertEqual(consent.call_count, 1)
                second.stop()
                second.connected({})
                second.connected({1: ("MI_00", "chosen", 1, 2, None)})
                self.app.processEvents()
                self.assertFalse(second.enabled)
                second.auto_boot.click()
                self.assertFalse(read(second.auto_file)["enabled"])
            finally:
                second.shutdown()
                second.deleteLater()

    def test_auto_boot_requires_emergency(self):
        w = self.gkey_setup()
        w.native.ids = []
        w.auto_boot.setChecked(True)
        w.boot_pending = True
        w.resume_auto()
        self.assertFalse(w.enabled)
        self.assertIn("Emergency", w.auto_label.text())

    def test_game_editor(self):
        w = self.w
        old = w.c["active"]

        def edit():
            d = QApplication.activeModalWidget()
            QTimer.singleShot(500, d, d.reject)
            d.findChildren(QComboBox)[0].setCurrentText("Ctrl+R")
            d.findChild(QListWidget).addItem("examplegame.exe")
            next(b for b in d.findChildren(QPushButton) if b.text() == "Save Gaming").click()

        QTimer.singleShot(30, edit)
        w.edit_games()
        self.assertEqual(w.c["active"], old)
        self.assertEqual(w.c["profiles"]["Gaming"]["G2"]["Single"], ["Shortcut", "Ctrl+R"])
        self.assertIn("examplegame.exe", read(w.auto_file)["games"])
        self.assertIn("Ctrl+R", w.game_summary.text())

    def test_close_preserves_auto_session(self):
        from queue import SimpleQueue

        w = self.gkey_setup()
        w.background_media.setChecked(False)
        w.c["tray"] = False
        with (
            patch("ui.runtime.ask", return_value=True),
            patch("ui.runtime.win", create=True) as api,
        ):
            api.active_category.return_value = "Media"
            api.DirectKeys.return_value.events = SimpleQueue()
            w.auto_start.click()
            w.tray.show()
            w.close()
            self.app.processEvents()
            self.assertFalse(w.isVisible())
            self.assertTrue(w.tray.isVisible())
            self.assertTrue(w.enabled and w.auto_timer.isActive())
            api.active_category.return_value = "Documents"
            w.refresh_auto()
            self.assertEqual(w.auto_group, "Documents")
            w.reveal()
            self.assertTrue(w.isVisible())
            api.DirectKeys.return_value.close.assert_not_called()

    def test_wheel_overlay(self):
        from queue import SimpleQueue

        w = self.gkey_setup()
        with (
            patch("ui.runtime.ask", return_value=True),
            patch("ui.runtime.win", create=True) as api,
            patch("ui.runtime.now", return_value=600),
        ):
            api.active_category.return_value = "Base"
            api.U.GetForegroundWindow.return_value = 15
            q = SimpleQueue()
            api.DirectKeys.return_value.events = q
            w.auto_start.click()
            q.put(("wheel", (100, 15)))
            w.poll_direct()
            self.assertIn("Productivity", w.profile_popup.text())
            q.put(("wheel", (410, 15)))
            q.put(("wheel", (570, 15)))
            w.poll_direct()
            self.assertIn("Original", w.profile_popup.text())
            api.active_category.return_value = "Documents"
            w.refresh_auto()
            self.assertIn("Documents", w.profile_popup.text())
            self.assertTrue(w.profile_popup.isVisible())
            w.stop()
            self.assertFalse(w.profile_popup.isVisible())

    def test_live_new_profile(self):
        w = self.gkey_setup()
        with (
            patch("ui.runtime.ask", return_value=True) as ask,
            patch("ui.runtime.win", create=True) as api,
            patch("ui.window.QInputDialog.getText", return_value=("Studio", True)),
        ):
            api.active_category.return_value = "Base"
            api.U.GetForegroundWindow.return_value = 15
            w.auto_start.click()
            w.manage("profiles", "New")
            self.assertTrue(w.enabled)
            self.assertEqual(w.cycle.names[w.cycle.base], "Studio")
            self.assertEqual(w.cycle.update("Base", 15, 1), "Media")
            self.assertEqual(w.cycle.update("Base", 15, -1), "Base")
            self.assertEqual(ask.call_count, 1)
            w.stop()

    def test_press_grid_roundtrip(self):
        w = self.w
        for name in list(w.c["profiles"]):

            def save():
                d = QApplication.activeModalWidget()
                QTimer.singleShot(500, d, d.reject)
                for b in SIDE_KEYS:
                    for t, a in zip(
                        ("Single", "Double", "Triple", "Long"), ("Cut", "Copy", "Ctrl+F", "Mute")
                    ):
                        d.findChild(QComboBox, b + t).setCurrentText(a)
                next(
                    btn for btn in d.findChildren(QPushButton) if btn.text() == "Save " + name
                ).click()

            QTimer.singleShot(20, save)
            w.edit_presses(name)
            saved = Store(w.store.path.parent).c["profiles"][name]
            for b in SIDE_KEYS:
                self.assertEqual(
                    saved[b],
                    {
                        "Single": ["Cut", ""],
                        "Double": ["Copy", ""],
                        "Triple": ["Shortcut", "Ctrl+F"],
                        "Long": ["Mute", ""],
                    },
                )
