from .widgets import *
from core.engine import *
import sys, webbrowser

if sys.platform == "win32":
    from core import windows as win


class Runtime:
    def initialize(self):
        self.device = None
        self.skip_mouse = set()
        self.handles = {}
        self.native = None
        self.direct = None
        self.pending_wheel = None
        self.cycle = None
        self.boot_pending = False
        self.auto_routes = None
        self.playback = None
        self.auto_timer = QTimer(self)
        self.auto_timer.setInterval(200)
        self.auto_timer.timeout.connect(self.refresh_auto)
        self.direct_timer = QTimer(self)
        self.direct_timer.setInterval(30)
        self.direct_timer.timeout.connect(self.poll_direct)
        self.gkey_mode = None
        self.shared = False
        self.tab_consent = False
        self.enabled = False
        self.gesture = None
        self.temporary = None
        self.queue = []
        self.key_test = None
        self.key_test_down = set()
        self.interceptions = {}
        self.last_key_route = {}
        self.held = {}
        self.player = Player(lambda k, v: win.output(k, v))
        self.clock = QTimer(self)
        self.clock.setTimerType(Qt.PreciseTimer)
        self.clock.setInterval(6)
        self.clock.timeout.connect(self.tick)
        self.restore_timer = QTimer(self)
        self.restore_timer.setSingleShot(True)
        self.restore_timer.timeout.connect(self.unflash)

    def attach(self):
        if sys.platform == "win32":
            self.native = win.Native(self)
            QApplication.instance().installNativeEventFilter(self.native)
            self.native.hotkeys(self.c["hotkeys"])
            self.state()
            self.startup.setChecked(win.startup())
            if self.auto_boot.isChecked() and not self.store.error:
                self.boot_pending = True
                self.resume_auto()
        else:
            self.log("Windows APIs unavailable on this platform.")

    def ready(self):
        check(
            self.native and 104 in self.native.ids,
            "Emergency stop unavailable. Open Settings and click Find emergency shortcut.",
        )
        return True

    def connected(self, handles):
        if self.handles != handles and self.device:
            self.stop()
        self.handles = handles
        groups = list(dict.fromkeys(v[1] for v in handles.values() if v[2:4] == (1, 2)))
        last = self.device
        self.devices.blockSignals(True)
        self.devices.clear()
        for i, g in enumerate(groups):
            self.devices.addItem("ZK-M109   /   " + str(i + 1), g)
        self.devices.setPlaceholderText("Select device" if groups else "No device found")
        if last in groups:
            self.devices.setCurrentIndex(groups.index(last))
        elif len(groups) == 1:
            self.devices.setCurrentIndex(0)
        else:
            self.devices.setCurrentIndex(-1)
        self.devices.blockSignals(False)
        self.choose_device()

    def choose_device(self):
        g = self.devices.currentData()
        if self.device != g:
            pending = self.boot_pending
            self.stop()
            self.boot_pending = pending
            self.diag.reset()
            self.lightlog.clear()
            self.device = g
        info = []
        for i, (path, group, page, usage, rev) in enumerate(self.handles.values()):
            if group == g:
                mi = re.search(r"MI_[0-9A-F]{2}", path)
                info.append(
                    f'#{i+1}    {mi[0] if mi else "HID"}     Usage {page:04X}/{usage:04X}'
                    + ("    " + str(rev) if rev else "")
                )
        self.diag.info.setText(
            "ZK-M109 candidate   /   258A : 0028\n" + "\n".join(info)
            if g
            else "Select a connected 258A : 0028 mouse."
        )
        self.status.setText(
            "●  Connected"
            if g
            else "○  Select device" if self.devices.count() else "○  Disconnected"
        )
        self.status.setStyleSheet("color:#22C55E" if g else "color:#F59E0B")
        self.caps.setText(
            "   •   ".join([f"{len(info)} collections", "Raw Input", "Windows input"])
            if g
            else "Offline editing   •   Hardware status unavailable"
        )

        if self.boot_pending and self.device:
            QTimer.singleShot(0, self, self.resume_auto)

    def save_auto_boot(self):
        write(
            self.auto_file,
            dict(
                enabled=self.auto_boot.isChecked(),
                background=self.background_media.isChecked(),
                games=sorted(self.games),
                wheel=self.wheel_switch.isChecked(),
            ),
        )

    def set_auto_boot(self, checked):
        if checked and not ask(
            self,
            "Start automatic G2–G4 switching now and on every app launch? Matching number pad keys on all keyboards will also be remapped. This checks the foreground app, browser tab title and optional playback status locally. Stop all pauses switching until you restart or enable it again.",
        ):
            self.auto_boot.setChecked(False)
            return
        try:
            self.save_auto_boot()
        except Exception:
            self.auto_boot.setChecked(not checked)
            raise
        self.boot_pending = checked and not self.auto_routes
        if self.boot_pending:
            self.resume_auto()
        elif not checked:
            self.statusBar().showMessage(
                "Automatic startup off • Stop all ends the current session.", 8000
            )

    def resume_auto(self):
        if not self.boot_pending:
            return
        if not self.device:
            self.auto_label.setText(
                "Waiting for the mouse • Select a device if more than one is connected."
            )
            return
        self.boot_pending = False
        try:
            self.ready()
            self.start_direct(automatic=True, from_boot=True)
        except Exception as e:
            self.stop()
            message = "Automatic switching could not start • " + str(e)
            self.auto_label.setText(message)
            self.log(message)
            self.statusBar().showMessage(message)

    def scan(self):
        if self.native:
            self.native.refresh()

    def capabilities(self):
        self.scan()
        result = "Mouse Only   /   No independent suppression with Raw Input. Monitoring only.\nShared Input   /   "
        try:
            self.ready()
            check(not self.studio.rec, "Finish recording first")
            check(not self.gkey_mode, "Stop Windows G-keys first.")
            self.native.listen(True)
            self.native.listen(self.enabled)
            result += "Hook installation succeeded. Verify suppression manually in a blank document. All keyboards and mice share the hooks."
        except Exception as e:
            result += str(e)
        QMessageBox.information(self, "Capabilities", self.diag.info.text() + "\n\n" + result)

    def sample(self):
        self.diag.sample()

    def hexreport(self, h, r):
        s = (
            f"#{list(self.handles).index(h)+1}  First byte / possible ID {r[0]:02X}    "
            + r.hex(" ").upper()
        )
        self.diag.line(s, True)
        if self.lightlog.isVisible():
            self.lightlog.appendPlainText(s)

    def physical(self, s):
        return next((b for b, v in self.c["signals"].items() if v == s), None)

    def observe(self, s, down, desc):
        b = self.watched_pads.get(s, self.physical(s)) if self.direct else self.physical(s)
        self.diag.event_input(b or "Unknown", down, desc, s)
        if down and s in G3_INPUTS:
            if self.key_test is not None:
                self.key_test.raw(s, b)
            elif s == "Tab" and not b:
                self.diag.last_action.setText(
                    "Tab received from the mouse. Use Identify G3 to confirm."
                )
            elif not self.enabled:
                self.diag.last_action.setText(
                    f"{b or s} • Remapping OFF. Use Apply and enable in Button Assignment."
                )
            elif self.gkey_mode:
                if s in self.watched_pads:
                    self.check_route(s)
            elif b and not self.gesture.p.get(b) and not list(self.gesture.pairs(b)):
                self.diag.last_action.setText(f"{b} • No active assignment. Windows receives {s}.")
            elif b:
                self.check_route(s)
        if b and (self.mouse.isVisible() or self.mapmouse.isVisible()):
            for m in (self.mouse, self.mapmouse):
                if down:
                    m.live.add(b)
                else:
                    m.live.discard(b)
                m.display(self.c)
            if down:
                self.restore_timer.start(220)

    def check_route(self, signal):
        # Raw Input and hook/hotkey messages can arrive in either order.
        session = self.interceptions
        t = now()

        def verify():
            if (
                self.enabled
                and self.interceptions is session
                and session.get(signal, -1000) < t - 150
            ):
                msg = f"{signal} seen • No matching interception confirmed. Test Q/E/R in Notepad."
                self.diag.last_action.setText(msg)
                self.diag.line(msg)

        QTimer.singleShot(200, self, verify)

    def unflash(self):
        for m in (self.mouse, self.mapmouse):
            m.live.clear()
            m.display(self.c)

    def motion(self, x, y):
        st = self.studio
        if (
            st.rec
            and not st.paused
            and st.move.isChecked()
            and (not st.rec.last or now() - st.rec.last >= 16)
        ):
            st.rec.add(now(), "Move", f"{x},{y}")

    def input_event(self, s, down, vk, point=None):
        st = self.studio
        if st.rec:
            if point and s not in MOUSE[5:]:
                if down:
                    self.skip_mouse.discard(s)
                    if win.over_app(*point):
                        self.skip_mouse.add(s)
                        return False
                elif s in self.skip_mouse:
                    self.skip_mouse.remove(s)
                    return False
            if not st.paused:
                k = "Key" if vk else "Mouse"
                st.rec.add(
                    now(), "Wheel" if s in MOUSE[5:] else k + (" down" if down else " up"), vk or s
                )
            return False
        if s == "Tab":
            if not self.tab_consent or self.c["signals"].get("G3") != "Tab":
                return False
            # Keep modified shortcuts and their repeats native. If a bare press
            # was consumed, still pair its release even if a modifier changed.
            if (
                down
                and s not in self.key_test_down
                and not (self.gesture and "G3" in self.gesture.down)
            ):
                if win.modifier_down():
                    return False
        if self.key_test is not None:
            # Test only inside the focused dialog. Never execute actions while testing.
            if not down and s in self.key_test_down:
                self.key_test_down.discard(s)
                return True
            if down and s in G3_INPUTS and win.app_foreground():
                if s not in self.key_test_down:
                    self.key_test_down.add(s)
                    self.key_test.intercepted.add(s)
                return True
            return False
        if not self.enabled or self.gkey_mode or not s:
            return False
        b = self.physical(s)
        if not b:
            return False
        if down and b not in self.gesture.down:
            if win.app_foreground():
                return False
            if point and win.over_app(*point):
                return False
        t = now()
        used = self.gesture.event(b, down, t)
        if used:
            if down and s in G3_INPUTS:
                self.interceptions[s] = t
                self.last_key_route[b] = s
            if s.startswith("Scroll"):
                self.gesture.event(b, False, t)
            self.clock.start() if not self.clock.isActive() else None
        return used

    def newgesture(self, n):
        self.gesture = Gestures(
            self.c["profiles"][n],
            self.c["times"],
            self.enqueue_action,
            lambda b: self.queue.append((b, None, False)),
        )

    def enqueue_action(self, b, a):
        state = self.gesture.down.get(b, {})
        self.queue.append((b, a, state.get("m", {}).get("Hold") is a))

    def release_output(self, b):
        for item in reversed(self.held.get(b, [])[:]):
            try:
                win.output(*item)
                self.held[b].remove(item)
            except OSError:
                self.log("Release blocked. Press and release the affected control.")
        if not self.held.get(b):
            self.held.pop(b, None)

    def hold_output(self, b, k, v):
        if k == "Shortcut":
            events = [("Key", "VK" + str(vk)) for vk in chord(v)]
        elif k in CLICKS and CLICKS[k] in MOUSE[:5]:
            events = [("Mouse", CLICKS[k])]
        else:
            return self.run_action(b, k, v)
        for op, arg in events:
            win.output(op + " down", arg)
            self.held.setdefault(b, []).append((op + " up", arg))

    def show_profile(self, name, manual):
        if not hasattr(self, "profile_popup"):
            self.profile_popup = QLabel(
                self,
                Qt.Tool
                | Qt.FramelessWindowHint
                | Qt.WindowStaysOnTopHint
                | Qt.WindowDoesNotAcceptFocus
                | Qt.WindowTransparentForInput,
            )
            self.profile_popup.setAttribute(Qt.WA_ShowWithoutActivating)
            self.profile_popup.setAttribute(Qt.WA_TransparentForMouseEvents)
            self.profile_popup.setTextFormat(Qt.PlainText)
            self.profile_popup.setStyleSheet(
                "background:#101b31;color:#eaf7ff;border:2px solid #38c8fe;padding:14px 26px;font:600 16px 'Segoe UI';"
            )
            self.popup_timer = QTimer(self)
            self.popup_timer.setSingleShot(True)
            self.popup_timer.timeout.connect(self.profile_popup.hide)
        popup = self.profile_popup
        popup.setText(("Manual" if manual else "Auto") + "   •   " + name)
        popup.adjustSize()
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        rect = screen.availableGeometry()
        popup.move(rect.center().x() - popup.width() // 2, rect.top() + 48)
        popup.show()
        self.popup_timer.start(1450)

    def wheel_press(self, t, hwnd):
        if not self.cycle or not self.auto_routes:
            return
        if self.pending_wheel:
            then, target = self.pending_wheel
            self.pending_wheel = None
            if target == hwnd and t - then <= 320:
                self.refresh_auto(-1, hwnd)
                return
            if target == hwnd:
                self.refresh_auto(1, hwnd)
        self.pending_wheel = (t, hwnd)

    def refresh_auto(self, step=0, target=None):
        if not self.auto_routes or not self.direct:
            return
        hwnd = win.U.GetForegroundWindow()
        if target and hwnd != target:
            return
        group = win.active_category(self.playback and self.playback.playing(), self.games)
        if self.cycle:
            group = self.cycle.update(group, hwnd, step)
        if group:
            changed = self.auto_group != group
            self.auto_group = group
            self.direct.filter.plan = self.auto_routes[group]
            self.watched_pads = {
                pad(scan, False): v[0] for scan, v in self.direct.filter.plan.items()
            }
            if self.cycle and (changed or step or self.first_profile):
                self.first_profile = False
                position = list(self.cycle.names).index(group) + 1
                self.show_profile(
                    f"{position}/{len(self.cycle.names)}   {self.cycle.names[group]}", bool(step)
                )
        name = self.c["active"] if self.auto_group == "Base" else self.auto_group
        fallback = self.c["active"]
        if self.cycle:
            name = self.cycle.names.get(self.auto_group, name)
            fallback = self.cycle.names[self.cycle.base]
            if self.auto_group in self.cycle.limited:
                name += " (supported singles only)"
        note = (
            " • Background detection unavailable"
            if self.playback and self.playback.unavailable
            else ""
        )
        self.auto_label.setText(f"Active / last used • {name}    |    Fallback • {fallback}" + note)
        self.modeinfo.setText(f"Auto • ON  /  {name}")
        self.tray.setToolTip("ZK-M109 Pro • " + name)

    def start_direct(self, automatic=False, from_boot=False, *, resume=False):
        from core.direct import direct_plan

        check(self.device and self.native, "Connect and select the mouse first.")
        check(
            not self.studio.rec and self.key_test is None and self.diag.g3_capture is None,
            "Finish recording or calibration first.",
        )
        self.stop()
        if 104 not in self.native.ids and not self.fix_emergency():
            return
        self.ready()
        from core.automatic import plans, Playback, wheel_plan

        wheel = automatic and self.wheel_switch.isChecked()
        plan = (
            wheel_plan(self.c, self.c["active"])[0]
            if wheel
            else direct_plan(self.c, allow_empty=automatic)
        )
        routes = plans(self.c, plan, wheel=wheel) if automatic else None
        description = "\n".join(
            f"{b}   /   SC {scan:03X}   →   {v if k=='Shortcut' else k}"
            for scan, (b, k, v) in plan.items()
        )
        heading = f"Start Direct G-keys for {self.c['active']}?"
        if automatic:
            heading = "Start automatic G2–G4 switching?"
            description = (
                self.game_summary.text()
                + "\nDocuments • Copy (double press to paste) / Redo / Undo"
                + chr(10)
                + "Media taps • Play/pause / Volume up / Volume down\nHold G3 to raise volume or G4 to lower it.\nDouble tap G3 for next or G4 for previous."
                + chr(10)
                + "Other apps • "
                + self.c["active"]
                + chr(10)
                + (description or "Original keys")
                + chr(10)
                + chr(10)
                + (
                    "Wheel clicks on all mice switch profiles. Single goes forward, double goes back. Saved profiles use supported G2–G4 Single actions only.\n"
                    if self.wheel_switch.isChecked()
                    else ""
                )
                + "Checks the foreground app and browser tab title locally."
                + (
                    " Checks Windows playback status too."
                    if self.background_media.isChecked()
                    else ""
                )
            )
        if not (automatic and (resume or (from_boot and self.auto_boot.isChecked()))) and not ask(
            self,
            f"{heading}\n\n{description}\n\nThis also remaps the matching number pad keys on every keyboard in other apps, with Num Lock on or off. Dedicated navigation keys stay unchanged. Other mouse assignments are suspended.\n\nStop with {self.c['hotkeys'][3]} or Stop all.",
        ):
            return
        self.ready()
        check(self.device, "Mouse disconnected.")
        if wheel:
            from core.automatic import ProfileCycle

            self.cycle = ProfileCycle(self.c, routes)
            if self.cycle.limited:
                self.log(
                    "Supported Single actions only in "
                    + ", ".join(self.cycle.names[k] for k in self.cycle.limited)
                )
        self.direct = win.DirectKeys(plan, wheel=True) if wheel else win.DirectKeys(plan)
        self.direct.cycle = self.cycle
        self.watched_pads = {pad(scan, False): route[0] for scan, route in plan.items()}
        self.gkey_mode = "Auto" if automatic else "Direct G-keys"
        self.enabled = True
        if automatic:
            self.auto_group = self.cycle.base if self.cycle else "Base"
            self.first_profile = True
            self.auto_routes = routes
            self.playback = Playback() if self.background_media.isChecked() else None
            self.direct.games = self.games
            self.direct.auto = (routes, self.playback)
            self.auto_timer.start()
        self.direct_timer.start()
        self.state()
        if automatic:
            self.refresh_auto()
        self.direct_status("Waiting for a press • Click in another app to test.")

    def direct_status(self, text):
        self.diag.last_action.setText(text)
        self.diag.line(text)
        self.statusBar().showMessage(text)

    def poll_direct(self):
        while self.direct and not self.direct.events.empty():
            scan, text = self.direct.events.get_nowait()
            if scan == "wheel":
                self.wheel_press(*text)
                continue
            if scan is None:
                self.stop()
            else:
                self.interceptions[pad(scan, False)] = now()
            self.direct_status(text)
        if self.pending_wheel and now() - self.pending_wheel[0] > 320:
            _, hwnd = self.pending_wheel
            self.pending_wheel = None
            self.refresh_auto(1, hwnd)

    def start_gkeys(self, test=False):
        check(self.device and self.native, "Connect and select the mouse first.")
        check(
            not self.studio.rec and self.key_test is None and self.diag.g3_capture is None,
            "Finish recording or calibration first.",
        )
        self.stop()
        if 104 not in self.native.ids and not self.fix_emergency():
            return
        self.ready()
        routes = gkey_plan(self.c, self.diag.navigation.isChecked(), test)
        description = "\n".join(
            f"{name}   →   {b}   /   {v if k=='Shortcut' else k}"
            for name, b, k, v in routes.values()
        )
        if not ask(
            self,
            ("Temporary Q/E/R test" if test else self.c["active"])
            + "\n\n"
            + description
            + "\n\nReserve these unmodified keys on ALL keyboards, including any listed navigation keys? They will be blocked even inside this app. Actions run only in other apps. Other mouse assignments are suspended.\n\nStop with "
            + self.c["hotkeys"][3]
            + " or Stop all.",
        ):
            return
        self.ready()
        check(self.device, "Mouse disconnected.")
        self.watched_pads = {name: b for name, b, _, _ in routes.values() if name in PAD_NAV}
        self.native.register_gkeys(routes)
        self.gkey_mode = "Q/E/R test" if test else "Windows G-keys"
        self.gkey_count = 0
        self.enabled = True
        self.state()
        self.diag.last_action.setText(
            "Waiting for a Windows hotkey • Click in Notepad and press a G-key."
        )

    def gkey_pressed(self, name, b, k, v):
        if self.direct or not self.gkey_mode or not self.enabled:
            return
        for signal, button in self.watched_pads.items():
            if b == button:
                self.interceptions[signal] = now()
        if win.app_foreground():
            self.diag.last_action.setText(
                f"{name} received • Click inside another app to send the action."
            )
            return
        self.gkey_count += 1
        try:
            if k != "Disable":
                perform(k, v, win.output)
            result = "blocked" if k == "Disable" else "sent " + (v if k == "Shortcut" else k)
        except Exception:
            self.stop()
            result = "send failed • stopped. Test in normal, non-admin Notepad."
        message = f"#{self.gkey_count}   {name} received   /   {b}   •   {result}"
        self.diag.last_action.setText(message)
        self.diag.line(message)

    def toggle(self):
        if self.enabled:
            self.stop()
            return
        check(self.diag.g3_capture is None, "Finish identifying G3 first.")
        check(self.key_test is None, "Close the G-key check first.")
        self.ready()
        check(self.shared, "Choose Shared Input explicitly in Settings. Mouse Only monitors input.")
        check(self.device, "Connect and select the mouse first.")
        check(
            any(
                m and b in self.c["signals"]
                for b, m in self.c["profiles"][self.c["active"]].items()
            ),
            "Choose a profile with an assignment on a recognized button.",
        )
        check(not self.studio.rec, "Finish recording first.")
        if self.c["signals"].get("G3") == "Tab" and not self.tab_consent:
            self.tab_consent = ask(
                self,
                "G3 is calibrated as Tab. Remapping it will also replace plain Tab on ALL physical keyboards outside this app. Modified shortcuts such as Alt+Tab are excluded. Allow this until you stop remapping?",
            )
            if not self.tab_consent:
                self.statusBar().showMessage("Tab permission declined. Remapping stays off.", 8000)
                return
        self.newgesture(self.c["active"])
        self.native.listen(True)
        self.enabled = True
        self.state()
        self.statusBar().showMessage("Remapping ON • Test in another app such as Notepad", 8000)

    def stop(self):
        self.pending_wheel = None
        self.cycle = None
        if hasattr(self, "profile_popup"):
            self.popup_timer.stop()
            self.profile_popup.hide()
        if self.boot_pending:
            self.boot_pending = False
            self.auto_label.setText("Automatic startup paused for this session.")
        if self.auto_routes:
            self.auto_timer.stop()
            if self.playback:
                self.playback.stop.set()
                self.playback = None
            self.auto_routes = None
            self.auto_label.setText("Off • The selected profile is your fallback.")
        if self.direct:
            self.direct_timer.stop()
            self.direct.close()
            self.direct = None
            self.statusBar().clearMessage()
        if self.gkey_mode:
            self.gkey_mode = None
            self.native.clear_gkeys()
            self.diag.last_action.setText("Windows G-keys stopped.")
        self.tab_consent = False
        self.enabled = False
        if self.key_test is not None:
            self.key_test.reject()
        self.interceptions = {}
        self.last_key_route.clear()
        self.queue.clear()
        self.gesture = None
        self.temporary = None
        self.clock.stop()
        self.player.stop()
        for b in list(self.held):
            self.release_output(b)
        if self.native:
            self.native.listen(False)
        self.studio.finish(False)
        self.state()

    def state(self):
        self.tray.setToolTip("ZK-M109 Pro")
        if self.native:
            registered = 104 in self.native.ids
            self.stopkey.setText(
                ("Emergency • " if registered else "Unavailable • ") + self.c["hotkeys"][3]
            )
            self.stopkey.setStyleSheet("color:#22C55E" if registered else "color:#F59E0B")
        self.wheel_switch.setEnabled(not self.auto_routes)
        self.background_media.setEnabled(not self.auto_routes)
        self.auto_start.setEnabled(not self.auto_routes)
        self.diag.navigation.setEnabled(not self.gkey_mode)
        self.togglebtn.setText("Disable remapping" if self.enabled else "Enable remapping")
        self.modeinfo.setText(
            (self.gkey_mode or ("Shared Input" if self.shared else "Mouse Only"))
            + ("   •   ON" if self.enabled else "   •   OFF")
            + ("  /  Tab shared" if self.tab_consent else "")
        )

    def play(self, b, m, t):
        self.ready()
        check(not self.studio.rec, "Finish recording first.")
        check(not self.gkey_mode, "Stop Windows G-keys before macro playback.")
        self.player.start(b, m, t)
        self.clock.start()

    def tick(self):
        try:
            t = now()
            if self.gesture:
                self.gesture.tick(t)
            while self.queue:
                b, a, hold = self.queue.pop(0)
                if a:
                    if hold:
                        self.hold_output(b, *a)
                    else:
                        self.run_action(b, *a)
                else:
                    self.release_output(b)
                    if self.player.mode == "While held" and self.player.owner == b:
                        self.player.stop()
                    if self.temporary == b:
                        self.temporary = None
                        self.gesture.p = self.c["profiles"][self.c["active"]]
            self.player.tick(t)
            if not self.player.rows and not (
                self.gesture and (self.gesture.down or self.gesture.pending)
            ):
                self.clock.stop()
        except Exception as e:
            self.log("Action failed • " + type(e).__name__ + " • Test in a non-elevated app.")
            self.stop()

    def run_action(self, b, k, v):
        route = self.last_key_route.get(b)
        text = k + (" " + v if k == "Shortcut" else "")
        self.diag.last_action.setText(f"{self.c['active']}   •   {b}   /   {text}")
        if self.c["notify"]:
            self.tray.showMessage(b, k, QSystemTrayIcon.Information, 800)
        if k == "Disable":
            self.diag.last_action.setText(f"{b} • Input suppressed by Disable")
            return
        if k == "Macro":
            self.play(b, self.c["macros"][v], now())
        elif k == "Profile":
            self.activate(v)
        elif k == "Temporary profile":
            check(not self.temporary)
            self.temporary = b
            self.gesture.p = self.c["profiles"][v]
        elif k == "Toggle button":
            self.gesture.muted.symmetric_difference_update([v])
        elif k == "Toggle remapping":
            self.stop()
        elif k == "Snippet":
            win.output("Text", self.c["snippets"][v])
        elif k == "Website":
            webbrowser.open(v)
        elif k == "Browser":
            webbrowser.open("about:blank")
        elif k == "Terminal":
            os.startfile("wt.exe")
        elif k == "Open path":
            check(Path(v).exists())
            os.startfile(v)
        else:
            perform(k, v, win.output)
        if route and self.enabled:
            self.diag.last_action.setText(
                f"{route} intercepted   •   {b}   →   {text}   •   {self.c['active']}"
            )

    def hot(self, i):
        if i == 3:
            self.stop()
        elif i == 0:
            self.toggle()
        elif i == 1:
            self.reveal()
            self.go(3)
        elif self.isVisible() and self.tray.isVisible():
            self.hide()
        else:
            self.reveal()

    def reveal(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
