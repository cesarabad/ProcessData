"""Processes tab: sortable table of top resource consumers."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QHBoxLayout, QPushButton, QLabel
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QColor


def _fmt_bytes(b):
    for unit in ("B", "KB", "MB", "GB"):
        if abs(b) < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} GB"


COLS = ["Name", "CPU %", "RAM", "PID"]
SORT_CPU = 0
SORT_RAM = 1


class ProcessWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

        # Sort toggle
        ctrl = QHBoxLayout()
        ctrl.setSpacing(6)
        lbl = QLabel("Sort by:")
        lbl.setFont(QFont("Consolas", 8))
        lbl.setStyleSheet("color: #8b949e;")
        self._btn_cpu = QPushButton("CPU%")
        self._btn_ram = QPushButton("RAM")
        for btn in (self._btn_cpu, self._btn_ram):
            btn.setFont(QFont("Consolas", 8))
            btn.setFixedHeight(20)
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton { background: #21262d; color: #8b949e; border: 1px solid #30363d; border-radius: 3px; padding: 0 8px; }
                QPushButton:checked { background: #1f6feb; color: #ffffff; border-color: #1f6feb; }
                QPushButton:hover { border-color: #58a6ff; }
            """)
        self._btn_cpu.setChecked(True)
        self._btn_cpu.clicked.connect(lambda: self._set_sort(SORT_CPU))
        self._btn_ram.clicked.connect(lambda: self._set_sort(SORT_RAM))
        ctrl.addWidget(lbl)
        ctrl.addWidget(self._btn_cpu)
        ctrl.addWidget(self._btn_ram)
        ctrl.addStretch()

        # Table
        self._table = QTableWidget(0, len(COLS))
        self._table.setHorizontalHeaderLabels(COLS)
        self._table.setFont(QFont("Consolas", 8))
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSortingEnabled(False)
        self._table.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        hdr = self._table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self._table.setColumnWidth(1, 54)
        self._table.setColumnWidth(2, 70)
        self._table.setColumnWidth(3, 52)
        self._table.verticalHeader().setDefaultSectionSize(18)

        self._table.setStyleSheet("""
            QTableWidget { background: #0d1117; alternate-background-color: #161b22;
                           border: none; color: #c9d1d9; gridline-color: #30363d; }
            QHeaderView::section { background: #161b22; color: #8b949e; border: none;
                                   border-bottom: 1px solid #30363d; padding: 2px 4px;
                                   font-size: 8pt; font-family: Consolas; }
            QScrollBar:vertical { background: #0d1117; width: 6px; }
            QScrollBar::handle:vertical { background: #30363d; border-radius: 3px; }
        """)

        layout.addLayout(ctrl)
        layout.addWidget(self._table)

        self._sort_by = SORT_CPU

    def _set_sort(self, by):
        self._sort_by = by
        self._btn_cpu.setChecked(by == SORT_CPU)
        self._btn_ram.setChecked(by == SORT_RAM)

    def refresh(self, procs: list):
        if self._sort_by == SORT_RAM:
            procs = sorted(procs, key=lambda p: p["ram"], reverse=True)

        self._table.setRowCount(len(procs))
        for row, p in enumerate(procs):
            cpu = p["cpu"]
            ram = p["ram"]

            name_item = QTableWidgetItem(p["name"])
            cpu_item = QTableWidgetItem(f"{cpu:.1f}%")
            ram_item = QTableWidgetItem(_fmt_bytes(ram))
            pid_item = QTableWidgetItem(str(p["pid"]))

            # Color CPU usage
            if cpu > 50:
                cpu_item.setForeground(QColor("#f85149"))
            elif cpu > 20:
                cpu_item.setForeground(QColor("#d29922"))
            else:
                cpu_item.setForeground(QColor("#3fb950"))

            cpu_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            ram_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            pid_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            self._table.setItem(row, 0, name_item)
            self._table.setItem(row, 1, cpu_item)
            self._table.setItem(row, 2, ram_item)
            self._table.setItem(row, 3, pid_item)
