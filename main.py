import sys, os, traceback
from pathlib import Path
from PySide6.QtCore import QLockFile, QStandardPaths, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from core.model import Store
from ui.window import Window


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ZK-M109 Pro")
    root = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    root = (
        root / "data"
        if (root / "portable.flag").exists()
        else Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    )
    root.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(
        str(Path(QStandardPaths.writableLocation(QStandardPaths.TempLocation)) / "ZKM109Pro.lock")
    )
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(
            None, "ZK-M109 Pro", "Already running or lock unavailable. Check the system tray."
        )
        return
    w = Window(Store(root))

    def error(kind, value, tb):
        traceback.print_exception(kind, value, tb)
        w.stop()
        w.log("Request failed • " + kind.__name__)
        QMessageBox.warning(
            w,
            "Could not complete request",
            (
                str(value)[:240]
                if kind is ValueError
                else "Check file format, access and device status."
            ),
        )

    sys.excepthook = error
    app.aboutToQuit.connect(w.shutdown)
    w.attach()
    hidden = "--tray" in sys.argv and w.tray.isVisible() and not w.store.error
    if not hidden:
        w.show()
    if not hidden and not w.store.path.exists():
        QTimer.singleShot(100, w.wizard)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
