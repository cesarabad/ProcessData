"""Entry point for PC Monitor."""
import os
import sys

os.environ.setdefault("PYQTGRAPH_QT_LIB", "PySide6")

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from src.window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PC Monitor")
    app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
