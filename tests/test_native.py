"""Exercise Win64 packet and hook logic without installing a real hook."""

import ctypes as C, sys, struct, importlib, unittest
from unittest.mock import patch, MagicMock
from types import SimpleNamespace


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sys.platform != "win32":
            with (
                patch.object(C, "windll", MagicMock(), create=True),
                patch.object(C, "WINFUNCTYPE", C.CFUNCTYPE, create=True),
                patch.dict(sys.modules, winreg=MagicMock()),
            ):
                cls.win = importlib.import_module("core.windows")
        else:
            cls.win = importlib.import_module("core.windows")

    def setUp(self):
        self.u = MagicMock()
        self.u.CallNextHookEx.return_value = 0
        self.u.SetWindowsHookExW.return_value = 1
        self.p = patch.object(self.win, "U", self.u)
        self.p.start()
        self.addCleanup(self.p.stop)
        self.app = MagicMock()
        self.app.device = "chosen"
        self.native = SimpleNamespace(
            hooks=[], callbacks=[], app=self.app, handles={1: ("", "chosen"), 2: ("", "unrelated")}
        )

    def test_injection_bypass(self):
        with patch.object(C, "windll", MagicMock(), create=True) as dll:
            dll.kernel32.GetModuleHandleW.return_value = 123
            self.win.Native.listen(self.native, True)
            for cb, msg, data in zip(
                self.native.callbacks, [256, 513], [(97, 79, 16, 0), (50, 50, 0, 1)]
            ):
                packet = C.create_string_buffer(struct.pack("<4I", *data))
                self.assertEqual(cb(0, msg, C.addressof(packet)), 0)
            self.app.input_event.assert_not_called()
            packet = C.create_string_buffer(struct.pack("<4I", 35, 79, 0, 0))
            self.assertEqual(self.native.callbacks[0](0, 256, C.addressof(packet)), 1)
            self.app.input_event.assert_called_once_with("Pad1", True, "VK35")

    def test_sendinput_layout(self):
        sent = []

        def send(count, buf, size):
            self.assertEqual((count, size), (1, 40))
            sent.append(buf.raw)
            return 1

        self.u.SendInput.side_effect = send
        self.u.MapVirtualKeyW.return_value = 30
        self.win.output("Key up", "A")
        self.win.output("Mouse down", "Upper arrow")
        self.win.output("Wheel", "Scroll down")
        self.assertEqual(struct.unpack_from("<HHI", sent[0], 8), (65, 30, 2))
        self.assertEqual(struct.unpack_from("<ii", sent[1], 16), (2, 128))
        self.assertEqual(struct.unpack_from("<ii", sent[2], 16), (-120, 2048))

    def feed(self, kind, device, data):
        packet = struct.pack("<IIQQ", kind, 24 + len(data), device, 0) + data

        def read(h, cmd, buf, n, header):
            n._obj.value = len(packet)
            if buf is not None:
                C.memmove(buf, packet, len(packet))
            return len(packet)

        self.u.GetRawInputData.side_effect = read
        self.win.Native.raw(self.native, 1)

    def test_raw_filter(self):
        key = struct.pack("<4H", 80, 0, 0, 98)
        self.feed(1, 2, key)
        self.app.observe.assert_not_called()
        self.feed(1, 1, key)
        self.app.observe.assert_called_once_with("Pad2", True, "SC 050  VK 62")

    def test_buttons_and_vendor(self):
        self.feed(0, 1, struct.pack("<IHH", 0, 0x40, 0))
        self.app.observe.assert_called_once_with("Lower arrow", True, "mouse")
        data = bytes.fromhex("07 01 B6 31 00")
        self.feed(2, 1, struct.pack("<II", 5, 1) + data)
        self.app.hexreport.assert_called_once_with(1, data)

    def test_dispatch(self):
        m = self.win.W.MSG()
        m.hWnd = 0x100000002
        self.native.hwnd = C.c_void_p(m.hWnd)
        self.native.ids = [104]
        self.native.raw = MagicMock()
        m.message = 255
        m.lParam = 200
        self.win.Native.nativeEventFilter(self.native, None, C.addressof(m))
        self.native.raw.assert_called_once()
        m.message = 0x312
        m.wParam = 104
        self.win.Native.nativeEventFilter(self.native, None, C.addressof(m))
        self.app.hot.assert_called_once_with(3)

    def test_arrow_raw_and_hook_agree(self):
        with patch.object(C, "windll", MagicMock(), create=True) as dll:
            dll.kernel32.GetModuleHandleW.return_value = 123
            self.win.Native.listen(self.native, True)
        cb = self.native.callbacks[1]
        for xbutton, signal, flag in [(1, "Lower arrow", 0x40), (2, "Upper arrow", 0x100)]:
            packet = C.create_string_buffer(struct.pack("<4I", 10, 20, xbutton << 16, 0))
            for release in (0, 1):
                self.feed(0, 1, struct.pack("<IHH", 0, flag << release, 0))
                self.app.observe.assert_called_with(signal, not release, "mouse")
                cb(0, 523 + release, C.addressof(packet))
                self.app.input_event.assert_called_with(signal, not release, None, (10, 20))

    def test_navigation_click_output(self):
        sent = []

        def send(count, buf, size):
            sent.append(struct.unpack_from("<II", buf.raw, 16))
            return 1

        self.u.SendInput.side_effect = send
        for action, number in [("Back", 1), ("Forward", 2)]:
            sent.clear()
            self.win.perform(action, "", self.win.output)
            self.assertEqual(sent, [(number, 128), (number, 256)])

    def test_both_numlock_states_and_dedicated_keys(self):
        with patch.object(C, "windll", MagicMock(), create=True) as dll:
            dll.kernel32.GetModuleHandleW.return_value = 123
            self.win.Native.listen(self.native, True)
        cb = self.native.callbacks[0]
        for i, nav in enumerate([35, 40, 34]):
            for vk, extended in [(nav, 0), (97 + i, 0), (nav, 1)]:
                for release in [0, 128]:
                    packet = C.create_string_buffer(
                        struct.pack("<4I", vk, 79 + i, extended | release, 0)
                    )
                    cb(0, 257 if release else 256, C.addressof(packet))
                    self.app.input_event.assert_called_with(
                        None if extended else f"Pad{i+1}", not release, "VK" + str(vk)
                    )

    def test_real_tab_and_pad2_are_distinct(self):
        for scan, vk, name in [
            (15, 9, "Tab"),
            (80, 40, "Pad2"),
            (80, 98, "Pad2"),
            (15, 65, "Other"),
        ]:
            self.feed(1, 1, struct.pack("<4H", scan, 0, 0, vk))
            self.app.observe.assert_called_with(name, True, f"SC {scan:03X}  VK {vk:02X}")
        self.app.observe.reset_mock()
        self.feed(1, 2, struct.pack("<4H", 15, 0, 0, 9))
        self.app.observe.assert_not_called()

    def test_find_emergency_skips_existing_and_busy_keys(self):
        self.native.hwnd = C.c_void_p(123)
        self.u.RegisterHotKey.side_effect = [0, 1]
        self.u.UnregisterHotKey.return_value = 1
        key = self.win.Native.emergency_candidate(
            self.native, ["Ctrl+Alt+K", "Ctrl+Alt+P", "Ctrl+Alt+Z", "Ctrl+Alt+F12"]
        )
        self.assertEqual(key, "Ctrl+Alt+F9")
        self.u.UnregisterHotKey.assert_called_once_with(self.native.hwnd, 105)

    def test_no_free_candidate(self):
        self.native.hwnd = C.c_void_p(123)
        self.u.RegisterHotKey.return_value = 0
        self.assertIsNone(
            self.win.Native.emergency_candidate(self.native, self.win.defaults()["hotkeys"])
        )
        self.u.UnregisterHotKey.assert_not_called()

    def gkey_fixture(self):
        n = self.native
        n.hwnd = C.c_void_p(456)
        n.ids = [104]
        n.gkeys = {}
        n.clear_gkeys = lambda: self.win.Native.clear_gkeys(n)
        c = self.win.defaults()
        c["active"] = "Gaming"
        return n, self.win.gkey_plan(c, True)

    def test_windows_gkeys_both_numlock_states(self):
        n, routes = self.gkey_fixture()
        self.assertEqual(set(routes), {97, 98, 99, 35, 40, 34})
        self.win.Native.register_gkeys(n, routes)
        for vk, letter in zip((35, 40, 34, 97, 98, 99), "QERQER"):
            self.u.RegisterHotKey.assert_any_call(n.hwnd, 200 + vk, 0x4000, vk)
            m = self.win.W.MSG()
            m.hWnd = n.hwnd.value
            m.message = 0x312
            m.wParam = 200 + vk
            m.lParam = vk << 16
            self.assertTrue(self.win.Native.nativeEventFilter(n, None, C.addressof(m))[0])
            self.assertEqual(self.app.gkey_pressed.call_args.args[-1], letter)
        n.clear_gkeys()
        self.assertFalse(self.win.Native.nativeEventFilter(n, None, C.addressof(m))[0])
        self.assertEqual(self.app.gkey_pressed.call_count, 6)
        self.assertEqual(n.ids, [104])

    def test_gkey_partial_reservation_rollback(self):
        n, routes = self.gkey_fixture()
        self.u.RegisterHotKey.side_effect = [1, 1, 1, 0]
        with self.assertRaisesRegex(ValueError, "Down"):
            self.win.Native.register_gkeys(n, routes)
        self.assertFalse(n.gkeys)
        self.assertEqual(self.u.UnregisterHotKey.call_count, 3)

    def test_gkey_calibration_and_loop_guard(self):
        c = self.win.defaults()
        c["active"] = "Gaming"
        c["signals"].update(G2="Pad3", G4="Pad1")
        self.assertEqual(self.win.gkey_plan(c, False)[97][-1], "R")
        for value in ("Pad3", "Down", "Ctrl+Alt+K"):
            c["profiles"]["Gaming"]["G2"]["Single"] = ["Shortcut", value]
            with self.assertRaises(ValueError):
                self.win.gkey_plan(c, True)

    def test_direct_filter(self):
        from core.direct import ScanFilter, direct_plan

        cfg = self.win.defaults()
        cfg["active"] = "Gaming"
        f = ScanFilter(direct_plan(cfg))
        post = MagicMock(return_value=True)
        outside = lambda: False
        for scan, vk in [(79, 35), (80, 40), (81, 34), (79, 97), (80, 98), (81, 99)]:
            for flag in (1, 16, 17, 128):
                self.assertFalse(f.handle(scan, vk, flag, outside, post))
            self.assertFalse(f.handle(scan, vk, 0, lambda: True, post))
            self.assertTrue(f.handle(scan, vk, 0, outside, post))
            self.assertTrue(f.handle(scan, vk, 0, outside, post))
            self.assertTrue(f.handle(scan, vk, 128, lambda: True, post))
        self.assertEqual(post.call_count, 6)
        self.assertFalse(f.handle(80, 9, 0, outside, post))
        self.assertFalse(f.handle(80, 40, 0, outside, lambda s: False))

    def test_direct_windows_pump(self):
        from core.direct import direct_plan
        from queue import Queue

        cfg = self.win.defaults()
        cfg["active"] = "Gaming"
        cfg["profiles"]["Gaming"]["G3"]["Single"] = ["Scroll down", ""]
        events = Queue()
        result = []

        def post(tid, msg, scan, param):
            events.put((msg, scan, getattr(param, "value", 0)))
            return 1

        def get(ptr, *args):
            message, scan, ptr._obj.lParam = events.get(timeout=3)
            ptr._obj.message = message
            ptr._obj.wParam = scan
            return int(message != 18)

        self.u.SetTimer.return_value = 123
        self.u.GetMessageW.side_effect = get
        self.u.PostThreadMessageW.side_effect = post
        self.u.GetForegroundWindow.return_value = 1
        self.u.MapVirtualKeyW.return_value = 1
        self.u.GetWindowThreadProcessId.return_value = 1
        self.u.SendInput.side_effect = lambda n, buf, size: result.append(buf.raw) or 1
        with patch.object(C, "windll", MagicMock(), create=True) as dll:
            dll.kernel32.GetModuleHandleW.return_value = 12
            dll.kernel32.GetCurrentThreadId.return_value = 22
            worker = self.win.DirectKeys(direct_plan(cfg), wheel=True)
            try:
                cb = self.u.SetWindowsHookExW.call_args_list[0].args[1]
                for scan, vk in [(79, 35), (80, 40), (81, 34)]:
                    for flag in (0, 128):
                        packet = C.create_string_buffer(struct.pack("<4I", vk, scan, flag, 0))
                        self.assertEqual(cb(0, 256, C.addressof(packet)), 1)
                    self.assertEqual(worker.events.get(timeout=2)[0], scan)
                self.assertEqual(len(result), 5)
                self.assertEqual(struct.unpack_from("<H", result[0], 8)[0], 81)
                self.assertEqual(struct.unpack_from("<iI", result[2], 16), (-120, 2048))
                self.assertEqual(struct.unpack_from("<H", result[3], 8)[0], 82)
                from core.automatic import plans

                worker.auto = (plans(cfg, direct_plan(cfg)), None)
                mouse = self.u.SetWindowsHookExW.call_args_list[1].args[1]
                event = C.create_string_buffer(32)
                for message in (519, 520):
                    self.assertEqual(mouse(0, message, C.addressof(event)), 1)
                self.assertEqual(worker.events.get(timeout=1)[0], "wheel")
                self.assertEqual(mouse(0, 522, C.addressof(event)), 0)
                event[12] = 1
                self.assertEqual(mouse(0, 519, C.addressof(event)), 0)
                self.assertTrue(worker.events.empty())
                with (
                    patch.object(self.win, "foreground_info", return_value=("unknown.exe", "")),
                    patch.object(self.win, "active_category", return_value="Media"),
                ):
                    from threading import Event

                    def tap(scan, vk):
                        for flag in (0, 128):
                            packet = C.create_string_buffer(struct.pack("<4I", vk, scan, flag, 0))
                            self.assertEqual(cb(0, 256, C.addressof(packet)), 1)

                    for scan, vk, value, action in [
                        (80, 40, 176, "Next track"),
                        (81, 34, 177, "Previous track"),
                    ]:
                        start = len(result)
                        for _ in range(2):
                            tap(scan, vk)
                        self.assertIn(action, worker.events.get(timeout=2)[1])
                        self.assertEqual(
                            [struct.unpack_from("<H", buf, 8)[0] for buf in result[start:]],
                            [value, value],
                        )
                    start = len(result)
                    armed = Event()
                    stopped = Event()
                    self.u.SetTimer.side_effect = lambda *args: armed.set() or 123
                    self.u.KillTimer.side_effect = lambda *args: stopped.set() or 1
                    with patch.object(self.win, "now", return_value=0) as clock:
                        packet = C.create_string_buffer(struct.pack("<4I", 40, 80, 0, 0))
                        self.assertEqual(cb(0, 256, C.addressof(packet)), 1)
                        self.assertTrue(armed.wait(1))
                        for t in (410, 540):
                            clock.return_value = t
                            events.put((0x113, 123, 0))
                            self.assertIn("Volume up", worker.events.get(timeout=2)[1])
                        packet = C.create_string_buffer(struct.pack("<4I", 40, 80, 128, 0))
                        self.assertEqual(cb(0, 257, C.addressof(packet)), 1)
                        self.assertTrue(stopped.wait(1))
                        self.assertEqual(
                            [struct.unpack_from("<H", buf, 8)[0] for buf in result[start:]],
                            [175] * 4,
                        )
                with (
                    patch.object(self.win, "active_category", return_value="Documents"),
                    patch.object(self.win, "now", return_value=0) as clock,
                ):
                    start = len(result)
                    tap(79, 35)
                    tap(79, 35)
                    self.assertIn("Paste", worker.events.get(timeout=2)[1])
                    self.assertEqual(
                        [struct.unpack_from("<H", x, 8)[0] for x in result[start:]],
                        [17, 86, 86, 17],
                    )
                    armed.clear()
                    tap(79, 35)
                    self.assertTrue(armed.wait(1))
                    clock.return_value = 310
                    events.put((0x113, 123, 0))
                    self.assertIn("Copy", worker.events.get(timeout=2)[1])
                    for scan, vk, name in [(80, 40, "Redo"), (81, 34, "Undo")]:
                        tap(scan, vk)
                        self.assertIn(name, worker.events.get(timeout=2)[1])
                with (
                    patch.object(self.win, "active_category", return_value="Documents"),
                    patch.object(self.win, "now", return_value=10) as clock,
                ):
                    cfg["profiles"]["Documents"]["G2"]["Triple"] = ["Mute", ""]
                    worker.auto = (plans(cfg, direct_plan(cfg)), None)
                    # Change context before starting the replacement plan.
                    self.u.GetForegroundWindow.return_value = 2
                    start = len(result)
                    for t in (10, 120, 240):
                        clock.return_value = t
                        tap(79, 35)
                    self.assertIn("Mute", worker.events.get(timeout=2)[1])
                    self.assertEqual(
                        [struct.unpack_from("<H", x, 8)[0] for x in result[start:]], [173, 173]
                    )
                    armed.clear()
                    tap(79, 35)
                    self.assertTrue(armed.wait(1))
                    self.u.GetForegroundWindow.return_value = 3
                    clock.return_value = 800
                    events.put((0x113, 123, 0))
                    tap(80, 40)
                    self.assertIn("Redo", worker.events.get(timeout=2)[1])
            finally:
                worker.close()
            self.assertFalse(worker.thread.is_alive())
            self.assertEqual(self.u.UnhookWindowsHookEx.call_count, 2)
