from .widgets import *
from core.engine import now
from datetime import datetime
from collections import deque


class Graph(QWidget):
    def __init__(self):
        super().__init__()
        self.values = deque(maxlen=90)
        self.setMinimumHeight(90)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#008cff"), 2))
        high = max([100, *self.values])
        w = self.width() / 90
        p.drawPolyline(
            QPolygonF(
                [
                    QPointF(i * w, self.height() - 4 - v / high * (self.height() - 8))
                    for i, v in enumerate(self.values)
                ]
            )
        )
        p.end()


class KeyCheck(QDialog):
    """A non-executing view of Raw Input and the shared keypad hook."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.setWindowTitle("Check G2–G4")
        self.setMinimumWidth(500)
        self.intercepted = set()
        self.received = set()
        self.rows = {}
        content = []
        for b in SIDE_KEYS:
            signal = app.c["signals"].get(b)
            status = label("Waiting", "muted")
            self.rows[b] = (signal, status)
            content.append(
                box(
                    label(f"{b}   /   {signal or 'Not calibrated'}", "sub"),
                    label(summary(app.c, b)),
                    status,
                    card=True,
                )
            )
        mode = (
            "Shared Input ON • Press G2, G3 and G4 on the mouse. The hook also sees physical keypad keys."
            if app.enabled
            else "Remapping OFF • Detection only. Close this check and choose Apply and enable to test interception."
        )
        QVBoxLayout(self).addWidget(
            box(
                label(app.c["active"] + "   /   Saved actions", "title"),
                mode,
                *content,
                "Actions are paused here. Mouse means the selected device sent a signal. Intercepted means the shared hook blocked the matching key. Close to resume.",
                btn("Close", self.accept, True),
            )
        )
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_rows)
        self.timer.start(80)

    def raw(self, signal, button):
        self.received.add(signal)
        if signal == "Tab" and not button:
            self.setWindowTitle("Tab detected • Close and use Identify G3")

    def update_rows(self):
        for signal, status in self.rows.values():
            parts = []
            if signal in self.received:
                parts.append("Mouse")
            if signal in self.intercepted:
                parts.append("Intercepted")
            message = "   •   ".join(parts) or "Waiting"
            if message != status.text():
                status.setText(message)


class Diagnostics(QFrame):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.info = label("", "muted")
        self.graph = Graph()
        self.rate = label("Move the selected mouse to measure events.", "sub")
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(500)
        self.view.setMinimumHeight(170)
        self.navigation = QCheckBox("Include navigation keys (Num Lock off)")
        self.freeze = QCheckBox("Pause display")
        self.seconds = spin(1, 120, 10)
        self.result = label("Count left presses during a timed test.")
        self.filter = combo(["All events", "Buttons", "Raw HID"])
        self.filter.currentIndexChanged.connect(self.clear)
        self.flush = QTimer(self)
        self.flush.setSingleShot(True)
        self.flush.timeout.connect(self.render_lines)
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.update_stats)
        self.wizard = None
        self.side_capture = None
        self.g3_capture = None
        self.last_action = label("Test remapping in another app. Actions appear here.", "muted")
        self.reset()
        QVBoxLayout(self).addWidget(
            box(
                box(
                    self.info,
                    row(
                        btn("Scan again", app.scan),
                        btn("Capability test", app.capabilities),
                        btn("Calibrate", self.calibrate),
                        btn("Set up arrows", lambda: self.side_wizard(arrows=True), True),
                        btn("Set up G2–G4", self.side_wizard, True),
                    ),
                    card=True,
                ),
                box(
                    row(
                        self.navigation,
                        btn("Test Q/E/R", lambda: app.start_gkeys(True)),
                        btn("Start Windows G-keys", app.start_gkeys, True),
                    ),
                    row(
                        label("Live input", "sub"),
                        self.filter,
                        self.freeze,
                        btn("Clear", self.clear),
                        btn("Export", self.export),
                    ),
                    row(
                        self.last_action,
                        btn("Identify G3", self.identify_g3, True),
                        btn("Check G2–G4", self.check_keys),
                    ),
                    self.view,
                    card=True,
                ),
                box(
                    self.rate,
                    self.graph,
                    "Observed mouse events per second • 0.5 s windows, including idle time. This does not read the hardware polling setting.",
                    card=True,
                ),
                row("Duration (s)", self.seconds, btn("Start click test", self.start), self.result),
            )
        )

    def reset(self):
        self.last_action.setText("Test remapping in another app. Actions appear here.")
        self.graph.values.clear()
        self.graph.update()
        self.timer.stop()
        self.count = 0
        self.end = 0
        self.view.clear()
        self.rate.setText("Move the selected mouse to measure events.")
        self.result.setText("Left click test")
        self.buffer = []

    def sample(self):
        if not self.isVisible():
            return
        if not self.timer.isActive():
            self.last = now()
            self.timer.start()
        self.count += 1

    def update_stats(self):
        t = now()
        if self.count or self.end:
            self.graph.values.append(round(self.count * 1000 / max(1, t - self.last)))
            self.graph.update()
            v = self.graph.values
            self.rate.setText(
                f"{v[-1]} Hz     /     Avg {sum(v)/len(v):.0f}     •     Min {min(v)}     •     Max {max(v)}"
            )
        else:
            self.timer.stop()
        self.last = t
        self.count = 0
        if self.end:
            dt = max(0.01, (min(self.end, t) - self.begin) / 1000)
            self.result.setText(
                f"{self.clicks} clicks   •   {self.clicks/dt:.1f} CPS   •   {self.doubles} close pairs   •   {self.duration} ms held"
            )
            if t >= self.end:
                self.end = 0

    def start(self):
        self.begin = self.last = now()
        self.end = self.begin + self.seconds.value() * 1000
        self.clicks = self.doubles = self.duration = self.press = 0
        self.timer.start()

    def clear(self):
        self.buffer = []
        self.view.clear()

    def render_lines(self):
        if self.buffer:
            self.view.appendPlainText("\n".join(self.buffer))
            self.buffer.clear()

    def line(self, s, raw=False):
        if (
            self.isVisible()
            and not self.freeze.isChecked()
            and self.filter.currentIndex() in (0, 1 + int(raw))
        ):
            if len(self.buffer) < 500:
                self.buffer.append(datetime.now().strftime("%H:%M:%S.%f")[:-3] + "   " + s)
            if not self.flush.isActive():
                self.flush.start(50)

    def event_input(self, b, down, desc, signal):
        self.line(
            f'{b}  /  {SIGNAL_NAMES.get(signal,signal)}   {"DOWN" if down else "UP"}   {desc}'
        )
        t = now()
        if self.end > t and b == "Left":
            if down:
                if self.press and t - self.press <= self.app.c["times"]["Double interval"]:
                    self.doubles += 1
                self.press = t
                self.clicks += 1
            elif self.press:
                self.duration = t - self.press
        if self.g3_capture:
            self.g3_capture(signal, down, desc)
        if self.side_capture:
            self.side_capture(signal, down)
        if self.wizard and down and signal in SIGNALS:
            self.wizard = None
            self.candidate = signal
            self.detect.setText("Received   •   " + SIGNAL_NAMES.get(signal, signal))

    def identify_g3(self):
        app = self.app
        device = app.device
        check(device, "Select the connected mouse first.")
        check(not app.studio.rec, "Finish recording first.")
        app.stop()
        d = QDialog(self)
        d.setWindowTitle("Identify G3")
        d.setFixedWidth(510)
        title = label("", "sub")
        events = QPlainTextEdit()
        events.setReadOnly(True)
        events.setMaximumBlockCount(12)
        events.setFixedHeight(120)
        save = btn("Save G3 signal", d.accept, True)
        save.setAutoDefault(False)
        state = {}

        def reset():
            state.update(key=None, down=False, count=0, invalid=False)
            events.clear()
            save.setEnabled(False)
            title.setText("Press and release G3 twice, slowly.")

        def capture(signal, down, description):
            if device != app.device:
                d.reject()
                return
            if signal in MOUSE:
                return
            events.appendPlainText(f"{signal}  {'DOWN' if down else 'UP'}   {description}")
            if state["invalid"]:
                return
            if signal not in G3_INPUTS or state["key"] not in (None, signal):
                title.setText(
                    "Mixed or unknown signals. Do not assign Tab. Try again or share the readings."
                )
                state["invalid"] = True
                save.setEnabled(False)
                return
            if down:
                state.update(key=signal, down=True)
                save.setEnabled(False)
                title.setText("Release G3")
            elif state["down"]:
                state["down"] = False
                state["count"] += 1
                if state["count"] < 2:
                    title.setText("Press and release G3 once more")
                    return
                title.setText(
                    "Detected "
                    + signal
                    + (
                        " • Plain keyboard Tab would also be affected. Separate permission required."
                        if signal == "Tab"
                        else " • Save to use this signal for G3."
                    )
                )
                save.setEnabled(True)

        reset()
        QVBoxLayout(d).addWidget(
            box(
                title,
                "Only input from the selected mouse is shown. Remapping is off. Avoid other buttons during this check.",
                events,
                "Current G3 signal   •   " + app.c["signals"].get("G3", "Unknown"),
                "Saved actions   •   " + summary(app.c, "G3"),
                row(btn("Start over", reset), btn("Cancel", d.reject), save),
                card=True,
            )
        )
        self.g3_capture = capture
        try:
            accepted = d.exec()
        finally:
            self.g3_capture = None
            d.deleteLater()
        if accepted:
            check(
                device == app.device
                and not state["invalid"]
                and not state["down"]
                and state["count"] >= 2,
                "Repeat the signal check.",
            )
            app.commit(g3_layout(app.c, state["key"]))
            app.pick("G3")
            app.trigger.setCurrentText("Single")
            app.statusBar().showMessage(
                "G3 calibrated. Choose your action and click Apply and enable.", 9000
            )

    def check_keys(self):
        check(not self.app.gkey_mode, "Use Notepad for Windows G-keys or stop first.")
        app = self.app
        check(app.device, "Select the connected mouse first.")
        check(
            not app.studio.rec and not app.player.rows, "Finish recording or stop playback first."
        )
        check(
            not app.enabled
            or (
                not app.gesture.down and not app.gesture.pending and not app.queue and not app.held
            ),
            "Release all buttons and wait for pending actions.",
        )
        d = KeyCheck(app)
        app.key_test = d
        try:
            d.exec()
        finally:
            app.key_test = None
            app.key_test_down.clear()
            d.timer.stop()
            d.deleteLater()

    def side_wizard(self, arrows=False):
        labels = ARROWS if arrows else SIDE_KEYS
        allowed = ARROWS if arrows else SIGNALS[7:]
        layout = arrow_layout if arrows else side_layout
        device = self.app.device
        check(device, "Connect and select the mouse first.")
        self.app.stop()
        d = QDialog(self)
        d.setWindowTitle(
            "Identify Back and Forward" if arrows else "Identify the three keypad buttons"
        )
        d.setMinimumWidth(450)
        captured = []
        held = set()
        prompt = label("", "sub")
        result = label("", "blue")
        save = btn("Save layout", d.accept, True)

        def update():
            result.setText(
                "     ".join(f"{b} = {SIGNAL_NAMES.get(s,s)}" for b, s in zip(labels, captured))
            )
            save.setEnabled(len(captured) == len(labels) and not held)
            prompt.setText(
                "Release the button"
                if held
                else (
                    "Confirm these signals"
                    if len(captured) == len(labels)
                    else "Press " + labels[len(captured)] + " on the mouse"
                )
            )

        def capture(s, down):
            if self.app.device != device:
                d.reject()
                return
            if s not in allowed:
                return
            if not down:
                held.discard(s)
                update()
            elif not held and len(captured) < len(labels):
                if s in captured:
                    prompt.setText("Same signal. Try the next button.")
                    return
                held.add(s)
                captured.append(s)
                update()

        def restart():
            captured.clear()
            held.clear()
            update()

        QVBoxLayout(d).addWidget(
            box(
                prompt,
                result,
                (
                    "Press and release the upper arrow nearer the cable, then the lower arrow nearer your palm. This identifies the physical buttons. Choose their actions in Button Assignment."
                    if arrows
                    else "Press and release G2, G3 and G4 in order. Skip G1 and the red trigger. Each button must send a different keypad signal."
                ),
                "Saving applies to all profiles and leaves remapping off.",
                row(btn("Start over", restart), btn("Cancel", d.reject), save),
                card=True,
            )
        )
        update()
        self.side_capture = capture
        try:
            accepted = d.exec()
        finally:
            self.side_capture = None
        if accepted:
            check(device == self.app.device, "Device changed during calibration.")
            self.app.commit(layout(self.app.c, captured))
            self.app.statusBar().showMessage(
                "Layout saved • Choose a profile and enable remapping.", 9000
            )

    def calibrate(self):
        check(self.app.device, "Connect and select a matching mouse first.")
        self.app.stop()
        d = QDialog(self)
        d.setWindowTitle("Confirm physical inputs")
        self.wizard = d
        self.candidate = None
        self.detect = label("Waiting for a signal", "blue")
        options = combo(BUTTONS[1:])
        options.setCurrentText("G2")

        def apply():
            b = options.currentText()
            s = self.candidate
            check(s and s != "Left", "A unique signal other than Left is required.")
            c = deepcopy(self.app.c)
            m = c["signals"]
            old = m.get(b)
            other = next((x for x in m if m[x] == s), None)
            if other and other != b:
                check(
                    old,
                    "Signal already belongs to " + other + ". No independent assignment confirmed.",
                )
                if not ask(d, "Swap with " + other + "?"):
                    return
                m[other] = old
            m[b] = s
            self.app.commit(c)
            self.detect.setText("Saved   •   " + b)
            self.candidate = None

        # Mouse clicks on Confirm would replace a pending signal. Freeze on the first press.
        def arm():
            self.candidate = None
            self.detect.setText("Press the physical button")
            self.wizard = d

        QVBoxLayout(d).addWidget(
            box(
                "Choose a control, click Listen, then press it once. Check both Num Lock states. Use only a distinct signal.",
                options,
                self.detect,
                row(btn("Listen", arm), btn("Confirm", apply, True), btn("Done", d.accept)),
                card=True,
            )
        )
        self.wizard = None
        d.exec()
        self.wizard = None

    def export(self):
        f = choose(self, True)
        if f:
            write(
                f,
                dict(
                    device=self.info.text(),
                    events=self.view.textCursor().selectedText() or self.view.toPlainText(),
                    errors=self.app.errors,
                    rates=list(self.graph.values),
                    clicks=self.result.text(),
                ),
            )
