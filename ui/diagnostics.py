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
        self.reset()
        QVBoxLayout(self).addWidget(
            box(
                box(
                    self.info,
                    row(
                        btn("Scan again", app.scan),
                        btn("Capability test", app.capabilities),
                        btn("Calibrate", self.calibrate, True),
                    ),
                    card=True,
                ),
                box(
                    row(
                        label("Live input", "sub"),
                        self.filter,
                        self.freeze,
                        btn("Clear", self.clear),
                        btn("Export", self.export),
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
        self.line(f'{b}  /  {signal}   {"DOWN" if down else "UP"}   {desc}')
        t = now()
        if self.end > t and b == "Left":
            if down:
                if self.press and t - self.press <= self.app.c["times"]["Double interval"]:
                    self.doubles += 1
                self.press = t
                self.clicks += 1
            elif self.press:
                self.duration = t - self.press
        if self.wizard and down and signal in SIGNALS:
            self.wizard = None
            self.candidate = signal
            self.detect.setText("Received   •   " + signal)

    def calibrate(self):
        check(self.app.device, "Connect and select a matching mouse first.")
        self.app.stop()
        d = QDialog(self)
        d.setWindowTitle("Confirm physical inputs")
        self.wizard = d
        self.candidate = None
        self.detect = label("Waiting for a signal", "blue")
        options = combo(BUTTONS[1:])
        options.setCurrentText("G1")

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
