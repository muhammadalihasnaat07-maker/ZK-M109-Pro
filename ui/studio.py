from .widgets import *
from core.engine import Recorder, now


class Studio(QFrame):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.undo = []
        self.redo = []
        self.clip = None
        self.rec = None
        self.name = QLineEdit()
        self.name.setPlaceholderText("Macro name")
        self.category = QLineEdit()
        self.category.setPlaceholderText("Category")
        self.mode = combo(["Once", "Count", "While held", "Toggle"])
        self.count = spin(1, 999, 1)
        self.speed = spin(10, 500, 100)
        self.speed.setSuffix(" %")
        self.events = QListWidget()
        self.events.setMinimumHeight(180)
        self.events.setDragDropMode(QAbstractItemView.InternalMove)
        self.events.model().rowsAboutToBeMoved.connect(lambda *_: self.snapshot())
        self.events.currentRowChanged.connect(self.select)
        self.delay = spin(0, 3600000, 50)
        self.delay.setSuffix(" ms")
        self.op = combo(OPS)
        self.val = QLineEdit()
        self.op.currentTextChanged.connect(self.hint)
        self.val.setPlaceholderText("Ctrl+C")
        self.move = QCheckBox("Coordinates + motion")
        self.pause = btn("Pause", self.pausing)
        self.pause.setEnabled(False)
        self.badge = QPushButton("●  Recording   •   Stop")
        self.badge.setWindowFlags(Qt.Tool | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        self.badge.setStyleSheet("background:#BA2239;color:white;padding:12px")
        self.badge.clicked.connect(lambda: self.finish(True))
        self.badge.closeEvent = lambda e: e.ignore()
        self.library = combo([])
        search = QLineEdit()
        search.setPlaceholderText("Search macros or category")
        self.search = search
        search.textChanged.connect(self.refresh)
        self.form = box(
            row(self.name, self.category, btn("Save macro", self.save, True)),
            row(
                "Playback",
                self.mode,
                "Count",
                self.count,
                "Speed",
                self.speed,
                btn("Play", self.play),
                btn("Stop all", app.stop),
            ),
            label("SEQUENCE     /     Delay before step     •     Drag to reorder", "blue"),
            self.events,
            row(
                self.delay,
                self.op,
                self.val,
                btn("Add", lambda: self.edit("Add")),
                btn("Update", lambda: self.edit("Update")),
            ),
            row(
                *[
                    btn(k, lambda k=k: self.edit(k))
                    for k in ["Delete", "Duplicate", "Copy", "Paste", "Undo", "Redo"]
                ]
            ),
            card=True,
        )
        self.lib = box(
            row(search, self.library, btn("Load", self.load), btn("New", self.new)),
            row(
                *[
                    btn(k, lambda k=k: app.manage("macros", k, self.library.currentData()))
                    for k in ["Rename", "Duplicate", "Delete", "Import", "Export"]
                ]
            ),
        )
        QVBoxLayout(self).addWidget(
            box(
                self.lib,
                row(
                    btn("● Record", self.record, True),
                    self.move,
                    self.pause,
                    btn("Finish", lambda: self.finish(True)),
                    btn("Cancel", lambda: self.finish(False)),
                ),
                self.form,
            )
        )

    def hint(self, k):
        self.val.setPlaceholderText(
            {
                "Move": "x,y",
                "Shortcut": "Ctrl+C",
                "Wheel": "Scroll up",
                "Repeat": "Times",
                "Wait": "Leave empty",
                "End repeat": "Leave empty",
            }.get(k, "Left" if "Mouse" in k else "A or VK65")
        )

    def refresh(self):
        last = self.library.currentData()
        self.library.clear()
        for n, m in self.app.c["macros"].items():
            title = (m["category"] + " / " if m["category"] else "") + n
            if self.search.text().casefold() in title.casefold():
                self.library.addItem(title, n)
        if last and self.library.findData(last) >= 0:
            self.library.setCurrentIndex(self.library.findData(last))

    def rows(self):
        return [self.events.item(i).data(Qt.UserRole) for i in range(self.events.count())]

    def showrows(self, rows, index=0):
        self.events.clear()
        for d, k, v in rows:
            item = QListWidgetItem(f"{d:>6} ms       {k}      {v}")
            item.setData(Qt.UserRole, [d, k, v])
            self.events.addItem(item)
        self.events.setCurrentRow(min(index, len(rows) - 1))

    def select(self, i):
        if i >= 0:
            d, k, v = self.events.item(i).data(Qt.UserRole)
            self.delay.setValue(d)
            self.op.setCurrentText(k)
            self.val.setText(v)

    def snapshot(self):
        self.undo = (self.undo + [self.rows()])[-24:]
        self.redo.clear()

    def edit(self, k):
        rows = self.rows()
        i = self.events.currentRow()
        v = [self.delay.value(), self.op.currentText(), self.val.text()]
        if k in ("Undo", "Redo"):
            a, b = (self.undo, self.redo) if k == "Undo" else (self.redo, self.undo)
            if a:
                b.append(rows)
                self.showrows(a.pop(), i)
            return
        if i < 0 and k not in ("Add", "Paste"):
            return
        if k == "Copy":
            self.clip = rows[i]
            return
        if k == "Delete" and not ask(self, "Delete selected step?"):
            return
        if k == "Paste" and not self.clip:
            return
        self.snapshot()
        if k == "Delete":
            rows.pop(i)
        elif k == "Update":
            rows[i] = v
        else:
            value = self.clip if k == "Paste" else rows[i] if k == "Duplicate" else v
            i += 1
            rows.insert(i, value)
        self.showrows(rows, i)

    def data(self):
        m = dict(
            rows=self.rows(),
            mode=self.mode.currentText(),
            count=self.count.value(),
            speed=self.speed.value(),
            category=self.category.text(),
        )
        macro(m)
        return m

    def new(self):
        if self.events.count() and not ask(self, "Replace the current editor contents?"):
            return False
        self.name.clear()
        self.category.clear()
        self.showrows([])
        self.mode.setCurrentIndex(0)
        self.speed.setValue(100)
        self.count.setValue(1)
        self.undo.clear()
        self.redo.clear()
        return True

    def load(self):
        n = self.library.currentData()
        if n and self.new():
            m = self.app.c["macros"][n]
            self.name.setText(n)
            self.category.setText(m["category"])
            self.mode.setCurrentText(m["mode"])
            self.speed.setValue(m["speed"])
            self.count.setValue(m["count"])
            self.showrows(m["rows"])

    def save(self):
        n = self.name.text().strip()
        nameok(n)
        m = self.data()
        c = deepcopy(self.app.c)
        if n in c["macros"] and not ask(self, "Replace this macro?"):
            return
        c["macros"][n] = m
        self.app.commit(c)
        self.search.clear()
        self.library.setCurrentIndex(self.library.findData(n))

    def play(self):
        m = self.data()
        check(m["mode"] != "While held", "Bind this macro to Single and hold the button.")
        if ask(self, "Play these inputs globally in 2 seconds? Check the destination first."):
            self.app.play("preview", m, now() + 2000)

    def record(self):
        if self.rec or not self.app.ready():
            return
        if not ask(
            self,
            "Record global keys and mouse clicks until Finish? Never type sensitive information during capture.",
        ):
            return
        self.app.stop()
        self.app.native.listen(True)
        self.rec = Recorder()
        self.paused = False
        self.form.setEnabled(False)
        self.lib.setEnabled(False)
        self.pause.setEnabled(True)
        self.badge.move(30, 30)
        self.badge.show()

    def pausing(self):
        if self.rec:
            self.paused = not self.paused
            self.rec.last = None
            self.pause.setText("Resume" if self.paused else "Pause")
            self.badge.setText("Paused  •  Finish" if self.paused else "● Recording  •  Finish")

    def finish(self, keep):
        if self.rec is None:
            return
        rows = self.rec.rows
        self.rec = None
        self.app.native.listen(False)
        self.badge.hide()
        self.form.setEnabled(True)
        self.lib.setEnabled(True)
        self.pause.setEnabled(False)
        self.pause.setText("Pause")
        self.badge.setText("● Recording  •  Stop")
        if keep:

            self.snapshot()
            self.showrows(self.rows() + rows)
