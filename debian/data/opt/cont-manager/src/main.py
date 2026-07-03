import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# QTermWidget relies on X11 for window embedding
os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QTimer
from src.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Container Manager")

    icon_path = os.path.join(os.path.dirname(__file__), "..", "assetes", "app-icon.svg")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    window = MainWindow()
    window.show()
    QTimer.singleShot(0, window._refresh)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
