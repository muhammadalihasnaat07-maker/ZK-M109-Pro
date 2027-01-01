from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *
from PySide6.QtSvg import QSvgRenderer
from core.model import *

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def btn(title, fn, primary=False):
    w = QPushButton(title)
    w.setCursor(Qt.PointingHandCursor)
    w.clicked.connect(lambda: fn())
    if primary:
        w.setObjectName("primary")
    return w


class Selector(QComboBox):
    """Mouse keypad navigation must not silently select a different binding."""

    def keyPressEvent(self, event):
        if event.modifiers() & Qt.KeypadModifier and event.key() in (
            Qt.Key_End,
            Qt.Key_Down,
            Qt.Key_PageDown,
            Qt.Key_Left,
            Qt.Key_1,
            Qt.Key_2,
            Qt.Key_3,
            Qt.Key_4,
        ):
            event.accept()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event):
        if self.view().isVisible():
            super().wheelEvent(event)
        else:
            event.ignore()


def combo(items):
    w = Selector()
    w.addItems(list(items))
    w.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    w.setMinimumContentsLength(8)
    return w


def spin(lo, hi, v):
    w = QSpinBox()
    w.setRange(lo, hi)
    w.setValue(v)
    return w


def label(s, role=""):
    w = QLabel(s)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(role)
    w.setWordWrap(True)
    return w


def box(*items, h=False, card=False):
    w = QFrame()
    w.setObjectName("card" if card else "plain")
    l = (QHBoxLayout if h else QVBoxLayout)(w)
    m = 16 if card else 0
    l.setContentsMargins(m, m, m, m)
    l.setSpacing(10)
    for i in items:
        if i is None:
            l.addStretch()
        elif isinstance(i, str):
            l.addWidget(label(i, "muted"))
        else:
            l.addWidget(i)
    return w


def row(*items):
    return box(*items, h=True)


def ask(w, s):
    return (
        QMessageBox.question(w, "ZK-M109 Pro", s, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        == QMessageBox.Yes
    )


def choose(w, save=False):
    return (QFileDialog.getSaveFileName if save else QFileDialog.getOpenFileName)(
        w, "Local JSON", "", "JSON (*.json)"
    )[0]


def theme(light):
    bg, side, card, border, fg, sub, field = (
        ("#EFF4FA", "#FFFFFF", "#FFFFFF", "#CAD6E3", "#132439", "#465B71", "#EDF3FA")
        if light
        else ("#090D14", "#101722", "#151E2C", "#273448", "#F1F5F9", "#94A3B8", "#0F1723")
    )
    return f"""
    QWidget {{color:{fg};font:10pt 'Segoe UI';}}
    QMainWindow,QDialog,QMenu,QMessageBox,QScrollArea,QScrollArea>QWidget>QWidget {{background:{bg}}}
    #rail {{background:{side};border-right:1px solid {border}}}
    #card {{background:{card};border:1px solid {border};border-radius:15px}}
    #title {{font-size:25px;font-weight:700}}
    #sub {{font-size:16px;font-weight:600}}
    #brand {{font-size:18px;font-weight:800;color:{fg}}}
    #muted {{color:{sub}}}
    #blue {{color:{'#0069C4' if light else '#37BDFF'};font-weight:700}}
    QPushButton,QLineEdit,QComboBox,QSpinBox,QPlainTextEdit,QListWidget,QTableWidget,QKeySequenceEdit,QTextBrowser,QAbstractItemView {{background:{field};border:1px solid {border};padding:7px;border-radius:7px;selection-background-color:#006bc5;selection-color:white}}
    QPushButton {{padding:9px 13px;font-weight:600}}
    QPushButton:hover,QPushButton:focus,QLineEdit:focus,QComboBox:focus {{border:1px solid #008CFF}}
    QPushButton:disabled {{color:{sub}}}
    #primary {{background:#006fd4;color:white;border-color:#008cff}}
    #primary:hover {{background:#008cff}}
    #nav {{text-align:left;border:none;background:transparent;padding:11px 12px;color:{sub}}}
    #nav:hover {{background:{field};color:{fg}}}
    #nav:checked {{background:{'#DFEFFF' if light else '#102F50'};color:{'#0068BA' if light else '#45C3FF'}}}
    QHeaderView::section,QMenu::item {{background:{side};padding:6px;border:none}}
    QMenu::item:selected {{background:#006bc5;color:white}}
    QScrollArea {{border:none}}
    QScrollBar:vertical {{background:{bg};width:10px}}
    QScrollBar::handle:vertical {{background:{border};min-height:22px;border-radius:4px}}
    QToolTip {{background:{side};color:{fg}}}
    """


class Mouse(QWidget):
    spots = [
        (86, 104, "L"),
        (184, 104, "R"),
        (134, 100, "M"),
        (354, 134, "▲"),
        (361, 179, "▼"),
        (134, 64, "↑"),
        (134, 135, "↓"),
        (299, 138, "G1"),
        (296, 172, "G2"),
        (295, 206, "G3"),
        (295, 240, "G4"),
        (39, 114, "T"),
        (135, 166, "D"),
        (136, 207, "✦"),
    ]

    def __init__(self, select):
        super().__init__()
        self.setMinimumSize(340, 330)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.svg = QSvgRenderer(str(ASSETS / "mouse.svg"))
        self.selected = "G2"
        self.live = set()
        self.dots = {}
        for b, (x, y, s) in zip(BUTTONS, self.spots):
            w = btn(s, lambda b=b: select(b))
            w.setParent(self)
            w.setAccessibleName(b)
            self.dots[b] = w

    def area(self):
        scale = min(self.width() / 440, self.height() / 420)
        return scale, (self.width() - 440 * scale) / 2, (self.height() - 420 * scale) / 2

    def resizeEvent(self, e):
        a, x, y = self.area()
        for w, (i, j, _) in zip(self.dots.values(), self.spots):
            w.setGeometry(round(x + i * a) - 13, round(y + j * a) - 13, 26, 26)

    def mousePressEvent(self, event):
        scale, dx, dy = self.area()
        x, y = (event.position().x() - dx) / scale, (event.position().y() - dy) / scale
        if 55 < x < 116 and 75 < y < 184:
            b = "Left"
        elif 155 < x < 208 and 55 < y < 182:
            b = "Right"
        elif 350 < x < 385 and 55 < y < 112:
            b = "Red trigger"
        else:
            d, b = min(
                ((x - i) ** 2 + (y - j) ** 2, b) for b, (i, j, _) in zip(BUTTONS, self.spots)
            )
            if d > 24**2:
                return
        self.dots[b].click()

    def paintEvent(self, e):
        p = QPainter(self)
        a, x, y = self.area()
        self.svg.render(p, QRectF(x, y, 440 * a, 420 * a))
        p.end()

    def display(self, c):
        for b, w in self.dots.items():
            supported = b in c["signals"]
            color = (
                "#087442"
                if b in self.live
                else "#006fd4" if b == self.selected else "#101927" if supported else "#43331d"
            )
            border = "#31d98b" if b in self.live else "#00b7ff" if supported else "#f59e0b"
            w.setStyleSheet(
                f'QPushButton{{padding:0;border-radius:13px;background:{color};border:1px solid {border};color:white;font:bold 11px "Segoe UI"}} QPushButton:hover{{background:#008cff}}'
            )
            w.setToolTip(b + " • " + summary(c, b))


def summary(c, b):
    if b not in c["signals"]:
        return {"G1": "Pointer slowdown reported", "Red trigger": "Shares left clicks"}.get(
            b, "Unverified"
        )
    m = c["profiles"][c["active"]].get(b, {})
    return (
        " / ".join(
            t + " · " + a[0] + (" " + a[1] if a[0] == "Shortcut" else "") for t, a in m.items()
        )
        or "Original"
    )
