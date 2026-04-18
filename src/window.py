"""Main application window."""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QTabWidget, QPushButton, QSizeGrip
)
from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QFont, QMouseEvent

from src.monitor import SystemMonitor
from src.widgets.overview import OverviewWidget
from src.widgets.processes import ProcessWidget


DARK_STYLE = """
QMainWindow, QWidget {
    background-color: #0d1117;
    color: #c9d1d9;
}
QTabWidget::pane {
    border: none;
    background: #0d1117;
}
QTabBar::tab {
    background: #161b22;
    color: #8b949e;
    padding: 4px 14px;
    font-family: Consolas;
    font-size: 8pt;
    border: 1px solid #30363d;
    border-bottom: none;
    border-radius: 4px 4px 0 0;
}
QTabBar::tab:selected {
    background: #1f6feb;
    color: #ffffff;
    border-color: #1f6feb;
}
QTabBar::tab:hover:!selected {
    color: #c9d1d9;
    border-color: #58a6ff;
}
QScrollArea { border: none; }
"""


class TitleBar(QWidget):
    """Custom draggable title bar."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setFixedHeight(28)
        self._drag_pos = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 6, 0)
        layout.setSpacing(6)

        dot = QLabel("●")
        dot.setFont(QFont("Consolas", 8))
        dot.setStyleSheet("color: #3fb950;")

        lbl = QLabel(title)
        lbl.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        lbl.setStyleSheet("color: #c9d1d9;")

        self._topmost_btn = QPushButton("📌")
        self._topmost_btn.setFixedSize(22, 22)
        self._topmost_btn.setCheckable(True)
        self._topmost_btn.setToolTip("Always on top")
        self._topmost_btn.setStyleSheet("""
            QPushButton { background: transparent; border: none; font-size: 10px; }
            QPushButton:checked { background: #1f3a5f; border-radius: 3px; }
            QPushButton:hover { background: #21262d; border-radius: 3px; }
        """)
        self._topmost_btn.clicked.connect(self._toggle_topmost)

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(22, 22)
        close_btn.setStyleSheet("""
            QPushButton { background: transparent; border: none; color: #8b949e; font-size: 10px; }
            QPushButton:hover { background: #f85149; color: #ffffff; border-radius: 3px; }
        """)
        close_btn.clicked.connect(parent.close if parent else lambda: None)

        layout.addWidget(dot)
        layout.addWidget(lbl)
        layout.addStretch()
        layout.addWidget(self._topmost_btn)
        layout.addWidget(close_btn)

        self.setStyleSheet("background: #161b22; border-bottom: 1px solid #30363d;")

    def _toggle_topmost(self, checked):
        win = self.window()
        flags = win.windowFlags()
        if checked:
            win.setWindowFlags(flags | Qt.WindowType.WindowStaysOnTopHint)
        else:
            win.setWindowFlags(flags & ~Qt.WindowType.WindowStaysOnTopHint)
        win.show()

    def mousePressEvent(self, e: QMouseEvent):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = e.globalPosition().toPoint() - self.window().frameGeometry().topLeft()

    def mouseMoveEvent(self, e: QMouseEvent):
        if self._drag_pos and e.buttons() == Qt.MouseButton.LeftButton:
            self.window().move(e.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, e: QMouseEvent):
        self._drag_pos = None


class MainWindow(QMainWindow):
    UPDATE_MS = 1000

    def __init__(self):
        super().__init__()
        self.setWindowTitle("PC Monitor")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.resize(430, 580)
        self.setMinimumSize(380, 400)
        self.setStyleSheet(DARK_STYLE)

        self._monitor = SystemMonitor()

        # Root layout
        root = QWidget()
        self.setCentralWidget(root)
        vbox = QVBoxLayout(root)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)

        self._title_bar = TitleBar("PC Monitor  v1.0", self)
        vbox.addWidget(self._title_bar)

        self._tabs = QTabWidget()
        self._tabs.setDocumentMode(True)
        vbox.addWidget(self._tabs)

        self._overview = OverviewWidget()
        self._processes = ProcessWidget()
        self._tabs.addTab(self._overview, "Overview")
        self._tabs.addTab(self._processes, "Processes")

        # Resize grip (bottom-right corner)
        grip = QSizeGrip(self)
        grip.setFixedSize(14, 14)
        grip.setStyleSheet("background: transparent;")

        self._monitor.start()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(self.UPDATE_MS)

    def _tick(self):
        data = self._monitor.get_data()
        if data:
            self._overview.refresh(data)
        procs = self._monitor.get_processes()
        if procs:
            self._processes.refresh(procs)

    def closeEvent(self, e):
        self._monitor.stop()
        e.accept()

    def resizeEvent(self, e):
        super().resizeEvent(e)
