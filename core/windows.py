"""Win64 only. Raw Input is observational. Hooks have no device handle."""

import ctypes as C, struct, winreg, uuid, re, sys, subprocess
from ctypes import wintypes as W
from PySide6.QtCore import QAbstractNativeEventFilter, QTimer
from .engine import *

# RAWMOUSE flag pairs are ordered left, right, middle, X1, X2.
RAW_BUTTONS = ("Left", "Right", "Middle", XBUTTONS[1], XBUTTONS[2])
U = C.windll.user32
P = C.c_void_p
I = C.c_uint
ref = C.byref
HOOK = C.WINFUNCTYPE(C.c_ssize_t, C.c_int, C.c_size_t, P)
U.SetWindowsHookExW.restype = P
U.CallNextHookEx.restype = C.c_ssize_t
C.windll.kernel32.GetModuleHandleW.restype = P


def app_foreground():
    U.GetForegroundWindow.restype = P
    handle = U.GetForegroundWindow()
    pid = I()
    if not handle or not U.GetWindowThreadProcessId(P(handle), ref(pid)):
        return True
    return pid.value == os.getpid()


def modifier_down():
    return any(U.GetAsyncKeyState(key) & 0x8000 for key in (16, 17, 18, 91, 92))


def over_app(x, y):
    U.WindowFromPoint.restype = P
    h = U.WindowFromPoint(W.POINT(x, y))
    pid = I()
    U.GetWindowThreadProcessId(P(h), ref(pid))
    return pid.value == os.getpid()


class Entry(C.Structure):
    _fields_ = [("handle", P), ("kind", I)]


class Reg(C.Structure):
    _fields_ = [("page", C.c_ushort), ("usage", C.c_ushort), ("flags", I), ("window", P)]


def group(path):
    # Resolve the PnP container, falling back to isolation if unavailable.
    try:
        key = "SYSTEM\\CurrentControlSet\\Enum\\" + "\\".join(path[4:].split("#")[:3])
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as h:
            value = winreg.QueryValueEx(h, "ContainerID")[0]
            if uuid.UUID(value).int not in (0, 2**128 - 1):
                return value
    except (OSError, ValueError):
        pass
    return path


def describe(handle, path):
    # Get preparsed data from Raw Input. No input/output report transfers.
    size = I()
    parts = []
    if (
        U.GetRawInputDeviceInfoW(P(handle), 0x20000005, None, ref(size)) >= 0
        and 0 < size.value < 1048576
    ):
        buf = C.create_string_buffer(size.value)
        caps = (C.c_ushort * 32)()
        if (
            U.GetRawInputDeviceInfoW(P(handle), 0x20000005, buf, ref(size)) >= 0
            and C.windll.hid.HidP_GetCaps(buf, ref(caps)) == 0x110000
        ):
            parts.append("I/O/Feature bytes " + "/".join(map(str, caps[2:5])))
    C.windll.hid.HidD_GetProductString.restype = C.c_ubyte
    C.windll.hid.HidD_GetAttributes.restype = C.c_ubyte
    kernel = C.windll.kernel32
    kernel.CreateFileW.restype = P
    h = kernel.CreateFileW(path, 0, 3, None, 3, 0, None)
    if h and h != P(-1).value:
        try:
            name = C.create_unicode_buffer(128)
            if C.windll.hid.HidD_GetProductString(P(h), name, C.sizeof(name)):
                parts.append(" ".join(name.value.split())[:80])
            attrs = (I * 3)(12)
            if C.windll.hid.HidD_GetAttributes(P(h), ref(attrs)):
                parts.append(f"Rev {attrs[2]&65535:04X}")
        finally:
            kernel.CloseHandle(P(h))
    return "   ".join(parts)


def devices():
    n = I()
    size = C.sizeof(Entry)
    if U.GetRawInputDeviceList(None, ref(n), size) < 0:
        raise C.WinError()
    entries = (Entry * n.value)()
    got = U.GetRawInputDeviceList(entries, ref(n), size)
    if got < 0:
        raise C.WinError()
    result = {}
    for e in entries[:got]:
        path = C.create_unicode_buffer(2048)
        length = I(2048)
        if U.GetRawInputDeviceInfoW(P(e.handle), 0x20000007, path, ref(length)) < 0:
            continue
        s = path.value.upper()
        if not re.search(r"VID_258A&PID_0028(?:[&#]|$)", s):
            continue
        info = (I * 8)(32)
        length = I(32)
        if U.GetRawInputDeviceInfoW(P(e.handle), 0x2000000B, ref(info), ref(length)) < 0:
            continue
        page, usage = [(1, 2), (1, 6), (info[5] & 65535, info[5] >> 16)][e.kind]
        result[e.handle] = (s, group(s), page, usage, describe(e.handle, path.value))
    return result


def output(k, v):
    if k == "Shortcut":
        perform(k, v, output)
        return
    if k == "Move":
        if not U.SetCursorPos(*map(int, v.split(","))):
            raise C.WinError()
        return

    def send(data):
        buf = C.create_string_buffer(data, 40)
        if U.SendInput(1, buf, 40) != 1:
            raise OSError("Windows blocked simulated input")

    if k == "Text":
        raw = v.encode("utf-16le")
        for (x,) in struct.iter_unpack("<H", raw):
            for flag in (4, 6):
                send(struct.pack("<I4xHHI", 1, 0, x, flag))
    elif k.startswith("Key"):
        x = chord(v)[0]
        extended = x in (91, 92, 111, 163, 165) or 33 <= x <= 46 or 166 <= x <= 183
        send(
            struct.pack(
                "<I4xHHI", 1, x, U.MapVirtualKeyW(x, 0) & 255, int(extended) + 2 * k.endswith("up")
            )
        )
    else:
        data, flag = {
            "Left": (0, 2),
            "Right": (0, 8),
            "Middle": (0, 32),
            XBUTTONS[2]: (2, 128),
            XBUTTONS[1]: (1, 128),
            "Scroll up": (120, 2048),
            "Scroll down": (-120, 2048),
        }[v]
        send(
            struct.pack("<I12xiI", 0, data, flag * (2 if k.endswith("up") and k != "Wheel" else 1))
        )


class Native(QAbstractNativeEventFilter):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.hwnd = P(int(app.winId()))
        self.handles = {}
        self.regs = set()
        self.hooks = []
        self.callbacks = []
        self.ids = []
        self.gkeys = {}
        self.scan = QTimer(app)
        self.scan.setSingleShot(True)
        self.scan.timeout.connect(self.refresh)
        self.refresh()

    def refresh(self):
        try:
            self.handles = devices()
            wanted = {(1, 2), (1, 6)} | {
                (r[2], r[3]) for r in self.handles.values() if r[2] and r[3]
            }
            for page, usage in wanted - self.regs:
                r = Reg(page, usage, 0x2100, self.hwnd)
                if U.RegisterRawInputDevices(ref(r), 1, C.sizeof(r)):
                    self.regs.add((page, usage))
                else:
                    self.app.log("Raw Input registration failed for %04X/%04X" % (page, usage))
            self.app.connected(self.handles)
        except Exception:
            self.handles = {}
            self.app.connected({})
            self.app.log("Device scan failed. Recheck USB and permissions.")

    def emergency_candidate(self, keys):
        """Probe with a separate ID. Registration is checked again when saving."""
        reserved = set(map(hotkey, keys[:3]))
        for shortcut in ("Ctrl+Alt+K", "Ctrl+Shift+F9", "Ctrl+Alt+F9", "Ctrl+Shift+F10"):
            mod, vk = hotkey(shortcut)
            if (mod, vk) in reserved:
                continue
            if U.RegisterHotKey(self.hwnd, 105, mod | 0x4000, vk):
                if not U.UnregisterHotKey(self.hwnd, 105):
                    raise C.WinError()
                return shortcut
        return None

    def hotkeys(self, keys):
        for i in self.ids:
            U.UnregisterHotKey(self.hwnd, i)
        self.ids = []
        for i, s in reversed(list(enumerate(keys, 101))):
            mod, vk = hotkey(s)
            if U.RegisterHotKey(self.hwnd, i, mod | 0x4000, vk):
                self.ids.append(i)
            else:
                self.app.log("Shortcut unavailable • " + s)
        return 104 in self.ids

    def register_gkeys(self, routes):
        self.clear_gkeys()
        check(not self.gkeys, "Exit this app from the tray to release old hotkeys.")
        try:
            for vk, route in routes.items():
                ident = 200 + vk
                if not U.RegisterHotKey(self.hwnd, ident, 0x4000, vk):
                    raise ValueError(
                        f"Windows could not reserve {route[0]}. Close other remappers or use keypad only with Num Lock on."
                    )
                self.gkeys[ident] = route
        except Exception:
            self.clear_gkeys()
            raise

    def clear_gkeys(self):
        for ident in list(self.gkeys):
            if not U.UnregisterHotKey(self.hwnd, ident):
                self.app.log("Could not release a G-key hotkey. Exit this app from the tray.")
            else:
                del self.gkeys[ident]

    def nativeEventFilter(self, kind, ptr):
        msg = W.MSG.from_address(int(ptr))
        try:
            if msg.hWnd == self.hwnd.value:
                if msg.message == 0x312 and msg.wParam in self.ids:
                    self.app.hot(msg.wParam - 101)
                    return True, 0
                if msg.message == 0x312 and msg.wParam in self.gkeys:
                    if msg.lParam >> 16 == msg.wParam - 200:
                        self.app.gkey_pressed(*self.gkeys[msg.wParam])
                    return True, 0
                if msg.message in (0xFE, 0x219):
                    if msg.message == 0xFE and msg.wParam == 2 and msg.lParam in self.handles:
                        self.app.stop()
                    self.scan.start(220)
                if msg.message == 255:
                    self.raw(P(msg.lParam))
        except Exception:
            self.app.log("Native event failed")
            self.app.stop()
        return False, 0

    def raw(self, h):
        n = I()
        if U.GetRawInputData(h, 0x10000003, None, ref(n), 24) < 0 or not 24 <= n.value <= 1048576:
            return
        buf = C.create_string_buffer(n.value)
        if U.GetRawInputData(h, 0x10000003, buf, ref(n), 24) < 0:
            return
        kind, _, handle = struct.unpack_from("<IIQ", buf)
        if handle not in self.handles or self.handles[handle][1] != self.app.device:
            return
        data = buf.raw[24:]
        if kind == 0:
            flags, delta = struct.unpack_from("<Hh", data, 4)
            self.app.sample()
            for i, b in enumerate(RAW_BUTTONS):
                for j in (0, 1):
                    if flags & (1 << (2 * i + j)):
                        self.app.observe(b, j == 0, "mouse")
            if flags & 1024:
                self.app.observe(MOUSE[5 if delta > 0 else 6], True, "wheel")
        elif kind == 1:
            scan, f, _, vk = struct.unpack_from("<4H", data)
            self.app.observe(
                keyboard_signal(scan, f & 6, vk) or "Other",
                not f & 1,
                f"SC {scan:03X}  VK {vk:02X}",
            )
        else:
            for r in reports(data[8:], *struct.unpack_from("<II", data)):
                self.app.hexreport(handle, r)

    def listen(self, on):
        if bool(self.hooks) == on:
            return
        for h in self.hooks:
            U.UnhookWindowsHookEx(P(h))
        self.hooks = []
        self.callbacks = []
        if not on:
            return

        def make(keyboard):
            @HOOK
            def proc(code, msg, addr):
                try:
                    if code == 0:
                        a, b, c, d = struct.unpack("<4I", C.string_at(addr, 16))
                        if keyboard and not c & 16:
                            signal = keyboard_signal(b, c & 1, a)
                            if self.app.input_event(signal, not c & 128, "VK" + str(a)):
                                return 1
                        elif not keyboard and not d & 1:
                            x, y = struct.unpack("<ii", C.string_at(addr, 8))
                            if msg == 512:
                                self.app.motion(x, y)
                            else:
                                button = {
                                    513: "Left",
                                    514: "Left",
                                    516: "Right",
                                    517: "Right",
                                    519: "Middle",
                                    520: "Middle",
                                    522: MOUSE[6 if c & 0x80000000 else 5],
                                    523: XBUTTONS.get(c >> 16),
                                    524: XBUTTONS.get(c >> 16),
                                }.get(msg)
                                if button and self.app.input_event(
                                    button, msg in (513, 516, 519, 522, 523), None, (x, y)
                                ):
                                    return 1
                except Exception:
                    QTimer.singleShot(0, self.app.stop)
                    QTimer.singleShot(
                        0, lambda: self.app.log("Input hook error. Remapping stopped.")
                    )
                return U.CallNextHookEx(None, code, C.c_size_t(msg), P(addr))

            return proc

        for t in (13, 14):
            cb = make(t == 13)
            self.callbacks.append(cb)
            h = U.SetWindowsHookExW(t, cb, P(C.windll.kernel32.GetModuleHandleW(None)), 0)
            if not h:
                self.listen(False)
                raise C.WinError()
            self.hooks.append(h)

    def close(self):
        self.clear_gkeys()
        self.listen(False)
        self.hotkeys([])
        for page, usage in self.regs:
            r = Reg(page, usage, 1, None)
            U.RegisterRawInputDevices(ref(r), 1, C.sizeof(r))


def startup(enable=None):
    with winreg.CreateKey(
        winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"
    ) as key:
        name = "ZK-M109 Pro"
        if enable:
            args = (
                [sys.executable]
                if getattr(sys, "frozen", False)
                else [
                    str(Path(sys.executable).with_name("pythonw.exe")),
                    str(Path(sys.argv[0]).resolve()),
                ]
            )
            args.append("--tray")
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, subprocess.list2cmdline(args))
        elif enable == False:
            try:
                winreg.DeleteValue(key, name)
            except FileNotFoundError:
                pass
        try:
            winreg.QueryValueEx(key, name)
            return True
        except FileNotFoundError:
            return False


def settings(vals=None):
    def spi(code, n=0, p=None):
        if not U.SystemParametersInfoW(code, n, p, 3 if vals else 0):
            raise C.WinError()

    speed, vert, horiz = I(), I(), I()
    acc = (I * 3)()
    spi(3, 0, acc)
    if vals is None:
        spi(0x70, 0, ref(speed))
        spi(104, 0, ref(vert))
        spi(108, 0, ref(horiz))
        return [
            speed.value,
            bool(acc[2]),
            vert.value,
            horiz.value,
            U.GetDoubleClickTime(),
            bool(U.GetSystemMetrics(23)),
        ]
    s, a, v, h, d, l = vals
    spi(0x71, 0, P(s))
    if bool(acc[2]) != a:
        acc[:] = (6, 10, 1) if a else (0, 0, 0)
        spi(4, 0, acc)
    spi(105, v)
    spi(109, h)
    spi(32, d)
    spi(33, int(l))


def foreground_info():
    from .automatic import BROWSERS

    U.GetForegroundWindow.restype = P
    hwnd = U.GetForegroundWindow()
    pid = I()
    if not hwnd or not U.GetWindowThreadProcessId(P(hwnd), ref(pid)) or pid.value == os.getpid():
        return None
    kernel = C.windll.kernel32
    kernel.OpenProcess.restype = P
    handle = kernel.OpenProcess(0x1000, False, pid.value)
    if not handle:
        return ("", "")
    try:
        path = C.create_unicode_buffer(32768)
        size = I(len(path))
        if not kernel.QueryFullProcessImageNameW(P(handle), 0, path, ref(size)):
            return ("", "")
        exe = path.value.split(chr(92))[-1].casefold()
    finally:
        kernel.CloseHandle(P(handle))
    title = ""
    if exe.removesuffix(".exe") in BROWSERS | {"applicationframehost"}:
        buf = C.create_unicode_buffer(1024)
        U.GetWindowTextW(P(hwnd), buf, len(buf))
        title = buf.value
    return exe, title


class GuiThreadInfo(C.Structure):
    _fields_ = [
        ("size", I),
        ("flags", I),
        ("active", P),
        ("focus", P),
        ("capture", P),
        ("menu", P),
        ("move", P),
        ("caret", P),
        ("rect", W.RECT),
    ]


def editing_text():
    # Only inspect the control class and caret handle, never the text.
    info = GuiThreadInfo()
    info.size = C.sizeof(info)
    if not U.GetGUIThreadInfo(0, ref(info)) or not info.focus:
        return False
    name = C.create_unicode_buffer(128)
    U.GetClassNameW(P(info.focus), name, len(name))
    kind = name.value.casefold()
    return kind == "edit" or kind.startswith(("richedit", "scintilla")) or bool(info.caret)


def active_category(playing, games=None):
    from .automatic import category

    info = foreground_info()
    if info is None:
        return None
    if not info[0]:
        return "Base"
    detected = category(*info, False, games) if games is not None else category(*info, False)
    if detected != "Gaming" and editing_text():
        return "Documents"
    return "Media" if detected == "Base" and playing else detected


class DirectKeys:
    """Run the hook on its own Windows message thread, away from Qt painting."""

    def __init__(self, plan, wheel=False):
        self.wheel = wheel
        self.cycle = None
        from threading import Event, Thread
        from queue import SimpleQueue
        from .direct import ScanFilter

        self.games = None
        self.auto = None
        self.filter = ScanFilter(plan)
        self.events = SimpleQueue()
        self.ready = Event()
        self.done = Event()
        self.tid = None
        self.error = None
        self.thread = Thread(target=self.run, daemon=True)
        self.thread.start()
        if not self.ready.wait(3) or self.error:
            self.close()
            raise ValueError(self.error or "Windows keyboard hook timed out.")

    def close(self):
        self.done.set()
        if self.tid:
            U.PostThreadMessageW(self.tid, 0x12, 0, 0)
        self.thread.join(timeout=0.5)

    def run(self):
        hook = None
        mouse_hook = None
        from .direct import MediaVolume, DocumentG2

        doc = DocumentG2()
        doc_timer = None
        volume = MediaVolume()
        timer = None
        dispatch, release = 0x8001, 0x8002
        U.SetTimer.restype = C.c_size_t

        def effective_group():
            _, playback = self.auto
            group = active_category(playback and playback.playing(), self.games)
            return self.cycle.resolve(group, U.GetForegroundWindow()) if self.cycle else group

        middle_down = False

        @HOOK
        def mouse_callback(code, msg, addr):
            nonlocal middle_down
            try:
                if code == 0 and msg in (519, 520) and not self.done.is_set():
                    flags = I.from_address(addr + 12).value
                    if not flags & 1:
                        if msg == 519 and self.auto and not app_foreground():
                            if not middle_down:
                                self.events.put(("wheel", (now(), U.GetForegroundWindow())))
                            middle_down = True
                            return 1
                        if msg == 520 and middle_down:
                            middle_down = False
                            return 1
            except Exception:
                self.events.put((None, "Wheel hook failed. Switching stopped."))
                self.done.set()
                U.PostQuitMessage(1)
            return U.CallNextHookEx(None, code, C.c_size_t(msg), P(addr))

        def send_track(key, action):
            from .automatic import track_shortcut

            hwnd = U.GetForegroundWindow()
            info = foreground_info()
            shortcut = track_shortcut(*info, action == "Next track") if info else None

            def report(text):
                self.events.put((key, f"Media • G{key-77} • {action} • {text}"))

            def finish(result):
                if self.done.is_set():
                    return
                if result is True:
                    report("Windows session accepted")
                elif result is None:
                    report("Session timed out")
                elif hwnd == U.GetForegroundWindow():
                    try:
                        perform(action, "", output)
                        report("Windows media key sent")
                    except OSError:
                        report("Media key blocked")
                else:
                    report("Focus changed")

            if shortcut:
                if hwnd == U.GetForegroundWindow() and not self.done.is_set():
                    perform("Shortcut", shortcut, output)
                    report(shortcut + " sent")
                return
            _, playback = self.auto
            if not playback or not playback.request_skip(action == "Next track", finish):
                finish(False)

        def send_media(actions):
            for key, action in actions:
                if self.done.is_set():
                    break
                if action in ("Next track", "Previous track"):
                    send_track(key, action)
                    continue
                perform(action, "", output)
                self.events.put((key, f"Media • G{key-77} • sent {action}"))

        def document_input(group, hwnd, scan=None):
            nonlocal doc_timer
            action = doc.step(hwnd, group == "Documents", now(), scan)
            if doc.window and not doc_timer:
                doc_timer = U.SetTimer(None, 0, 30, None)
                if not doc_timer:
                    raise C.WinError()
            elif not doc.window and doc_timer:
                U.KillTimer(None, C.c_size_t(doc_timer))
                doc_timer = None
            if action and not self.done.is_set() and hwnd == U.GetForegroundWindow():
                perform(action, "", output)
                self.events.put((79, f"Documents • G2 • sent {action}"))

        def post(scan):
            hwnd = U.GetForegroundWindow() if self.auto else 0
            if not U.PostThreadMessageW(self.tid, dispatch, scan, P(hwnd) if hwnd else 0):
                raise OSError("Unable to queue action")
            return True

        @HOOK
        def callback(code, msg, addr):
            try:
                if code == 0 and not self.done.is_set():
                    vk, scan, flags = struct.unpack("<III", C.string_at(addr, 12))
                    if self.filter.handle(scan, vk, flags, app_foreground, post):
                        if self.auto and scan in (80, 81) and flags & 128:
                            if not U.PostThreadMessageW(self.tid, release, scan, 0):
                                raise OSError("Unable to queue button release")
                        return 1
            except Exception:
                self.done.set()
                self.events.put((None, "Hook failed. Direct G-keys stopped."))
                U.PostQuitMessage(1)
            return U.CallNextHookEx(None, code, C.c_size_t(msg), P(addr))

        try:
            kernel = C.windll.kernel32
            self.tid = kernel.GetCurrentThreadId()
            msg = W.MSG()
            U.PeekMessageW(ref(msg), None, 0, 0, 0)
            hook = U.SetWindowsHookExW(13, callback, P(kernel.GetModuleHandleW(None)), 0)
            if not hook:
                raise C.WinError()
            if self.wheel:
                mouse_hook = U.SetWindowsHookExW(
                    14, mouse_callback, P(kernel.GetModuleHandleW(None)), 0
                )
                if not mouse_hook:
                    raise C.WinError()
            self.ready.set()
            while not self.done.is_set():
                if U.GetMessageW(ref(msg), None, 0, 0) <= 0:
                    break
                if self.done.is_set():
                    break
                if msg.message == 0x113 and doc_timer and msg.wParam == doc_timer:
                    _, playback = self.auto
                    document_input(
                        effective_group(),
                        U.GetForegroundWindow(),
                    )
                    continue
                if msg.message in (release, 0x113):
                    scan = volume.scan
                    released = msg.message == release
                    if (
                        scan is None
                        or (released and msg.wParam != scan)
                        or (not released and msg.wParam != timer)
                    ):
                        continue
                    if not released and volume.down and scan not in self.filter.held:
                        continue
                    _, playback = self.auto
                    media = effective_group() == "Media"
                    actions = volume.update(now(), U.GetForegroundWindow(), media, released)
                    if volume.scan is None:
                        U.KillTimer(None, C.c_size_t(timer))
                        timer = None
                    if released or not volume.down or scan in self.filter.held:
                        send_media(actions)
                    continue
                if msg.message != dispatch:
                    continue
                scan = msg.wParam
                auto = self.auto
                prefix = ""
                if auto:
                    routes, playback = auto
                    group = effective_group()
                    if (
                        not group
                        or msg.lParam != U.GetForegroundWindow()
                        or scan not in routes[group]
                    ):
                        self.events.put((scan, "Focus changed • Press again."))
                        continue
                    document_input(group, msg.lParam, scan)
                    if group == "Documents" and scan == 79:
                        continue
                    b, k, v = routes[group][scan]
                    prefix = group + " • "
                    if group == "Media" and scan in (80, 81):
                        send_media(volume.press(scan, msg.lParam, now()))
                        if not timer:
                            timer = U.SetTimer(None, 0, 40, None)
                            if not timer:
                                raise C.WinError()
                        continue
                else:
                    b, k, v = self.filter.plan[scan]
                if app_foreground():
                    self.events.put((scan, f"{b} skipped • Focus moved to this window."))
                    continue
                if k != "Disable":
                    perform(k, v, output)
                result = "blocked" if k == "Disable" else "sent " + (v if k == "Shortcut" else k)
                self.events.put((scan, f"{prefix}SC {scan:03X} intercepted • {b} • {result}"))
        except Exception as e:
            self.error = f"Direct G-keys stopped • {e}"
        finally:
            if doc_timer:
                U.KillTimer(None, C.c_size_t(doc_timer))
            if timer:
                U.KillTimer(None, C.c_size_t(timer))
            if mouse_hook:
                U.UnhookWindowsHookEx(P(mouse_hook))
            if hook:
                U.UnhookWindowsHookEx(P(hook))
            if not self.done.is_set():
                self.events.put((None, self.error or "Windows input thread stopped."))
            self.ready.set()
