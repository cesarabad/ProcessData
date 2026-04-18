"""Overview tab: metric cards + scrolling graphs."""
import os
os.environ.setdefault("PYQTGRAPH_QT_LIB", "PySide6")
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor
import pyqtgraph as pg
import numpy as np


def _fmt_bytes_rate(b):
    for unit in ("B/s", "KB/s", "MB/s", "GB/s"):
        if abs(b) < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} GB/s"


def _fmt_bytes(b):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(b) < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} TB"


def _color_for(pct):
    if pct < 60:
        return "#3fb950"
    if pct < 85:
        return "#d29922"
    return "#f85149"


class MetricRow(QWidget):
    """Single metric row: label | bar | value."""

    BAR_CHARS = 12

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 1, 0, 1)
        layout.setSpacing(8)

        font_mono = QFont("Consolas", 9)

        self._lbl = QLabel(label)
        self._lbl.setFont(QFont("Consolas", 9))
        self._lbl.setFixedWidth(36)
        self._lbl.setStyleSheet("color: #8b949e;")

        self._bar = QLabel()
        self._bar.setFont(font_mono)
        self._bar.setFixedWidth(90)

        self._val = QLabel()
        self._val.setFont(font_mono)
        self._val.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        layout.addWidget(self._lbl)
        layout.addWidget(self._bar)
        layout.addWidget(self._val)

    def update(self, pct: float, value_text: str):
        filled = round(pct / 100 * self.BAR_CHARS)
        filled = max(0, min(self.BAR_CHARS, filled))
        bar = "█" * filled + "░" * (self.BAR_CHARS - filled)
        color = _color_for(pct)
        self._bar.setText(bar)
        self._bar.setStyleSheet(f"color: {color};")
        self._val.setText(value_text)
        self._val.setStyleSheet(f"color: {color};")

    def set_text(self, text: str, color: str = "#c9d1d9"):
        self._bar.setText("")
        self._val.setText(text)
        self._val.setStyleSheet(f"color: {color};")


class InfoRow(QWidget):
    """Simple label: value row (no bar)."""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 1, 0, 1)
        layout.setSpacing(8)

        self._lbl = QLabel(label)
        self._lbl.setFont(QFont("Consolas", 9))
        self._lbl.setFixedWidth(36)
        self._lbl.setStyleSheet("color: #8b949e;")

        self._val = QLabel()
        self._val.setFont(QFont("Consolas", 9))
        self._val.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        layout.addWidget(self._lbl)
        layout.addWidget(self._val)

    def set_value(self, text: str, color: str = "#c9d1d9"):
        self._val.setText(text)
        self._val.setStyleSheet(f"color: {color};")


class GraphWidget(QWidget):
    """Scrolling line graph for CPU, RAM (and optionally temp)."""

    HISTORY = 60
    BG = "#0d1117"
    COLORS = {
        "cpu": "#58a6ff",
        "ram": "#3fb950",
        "temp": "#ff7b72",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        pg.setConfigOptions(antialias=True)
        self._plot = pg.PlotWidget(background=self.BG)
        self._plot.setFixedHeight(110)
        self._plot.showGrid(x=False, y=True, alpha=0.15)
        self._plot.setYRange(0, 100, padding=0)
        self._plot.setXRange(0, self.HISTORY - 1, padding=0)
        self._plot.getAxis("bottom").setStyle(showValues=False)
        self._plot.getAxis("left").setStyle(tickFont=QFont("Consolas", 7))
        self._plot.getAxis("left").setWidth(28)
        self._plot.getAxis("left").setTextPen(pg.mkPen("#8b949e"))
        self._plot.getPlotItem().setContentsMargins(0, 0, 0, 0)
        self._plot.setMenuEnabled(False)
        self._plot.setMouseEnabled(x=False, y=False)

        x = np.arange(self.HISTORY)
        self._curves = {}
        for key, color in self.COLORS.items():
            pen = pg.mkPen(color=color, width=1.5)
            self._curves[key] = self._plot.plot(x, np.zeros(self.HISTORY), pen=pen, name=key)

        # Legend
        legend_layout = QHBoxLayout()
        legend_layout.setContentsMargins(28, 0, 0, 0)
        legend_layout.setSpacing(16)
        for key, color in self.COLORS.items():
            dot = QLabel(f"— {key.upper()}")
            dot.setFont(QFont("Consolas", 8))
            dot.setStyleSheet(f"color: {color};")
            legend_layout.addWidget(dot)
        legend_layout.addStretch()

        layout.addWidget(self._plot)
        legend_w = QWidget()
        legend_w.setLayout(legend_layout)
        layout.addWidget(legend_w)

    def update_data(self, cpu_hist, ram_hist, temp_hist):
        x = np.arange(len(cpu_hist))
        self._curves["cpu"].setData(x, np.array(cpu_hist, dtype=float))
        self._curves["ram"].setData(x, np.array(ram_hist, dtype=float))
        temp_data = np.array(temp_hist, dtype=float)
        # Scale temp to 0-100 for display (assume 0-120°C range)
        temp_scaled = np.clip(temp_data / 120.0 * 100.0, 0, 100)
        self._curves["temp"].setData(x, temp_scaled)


class OverviewWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(2)

        self._cpu_row = MetricRow("CPU")
        self._ram_row = MetricRow("RAM")
        self._dsk_row = InfoRow("DISK")
        self._net_row = InfoRow("NET")
        self._tmp_row = InfoRow("TEMP")
        self._fps_row = InfoRow("FPS")

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #30363d;")

        self._graph = GraphWidget()

        for w in (self._cpu_row, self._ram_row, self._dsk_row,
                  self._net_row, self._tmp_row, self._fps_row):
            layout.addWidget(w)

        layout.addSpacing(4)
        layout.addWidget(sep)
        layout.addSpacing(4)
        layout.addWidget(self._graph)

    def refresh(self, data: dict):
        cpu = data.get("cpu_pct", 0)
        freq = data.get("cpu_freq", 0)
        freq_max = data.get("cpu_freq_max", 0)
        freq_txt = f"{freq:.0f}/{freq_max:.0f} MHz" if freq_max else f"{freq:.0f} MHz"
        self._cpu_row.update(cpu, f"{cpu:.1f}%  {freq_txt}")

        ram_pct = data.get("ram_pct", 0)
        ram_used = data.get("ram_used", 0)
        ram_total = data.get("ram_total", 1)
        self._ram_row.update(
            ram_pct,
            f"{ram_pct:.1f}%  {_fmt_bytes(ram_used)}/{_fmt_bytes(ram_total)}"
        )

        dr = data.get("disk_read", 0)
        dw = data.get("disk_write", 0)
        self._dsk_row.set_value(f"R:{_fmt_bytes_rate(dr)}  W:{_fmt_bytes_rate(dw)}")

        ns = data.get("net_sent", 0)
        nr = data.get("net_recv", 0)
        self._net_row.set_value(f"↑{_fmt_bytes_rate(ns)}  ↓{_fmt_bytes_rate(nr)}")

        temps = data.get("temps", {})
        if temps:
            parts = []
            priority = ["CPU Package", "CPU Total", "Core #0", "CPU", "Package id 0"]
            shown = set()
            for key in priority:
                if key in temps and key not in shown:
                    parts.append(f"CPU:{temps[key]:.0f}°C")
                    shown.add(key)
                    break
            # Add GPU if present
            for key in temps:
                if "gpu" in key.lower() and key not in shown:
                    parts.append(f"GPU:{temps[key]:.0f}°C")
                    shown.add(key)
                    break
            # Fallback: first available
            if not parts:
                first_key = next(iter(temps))
                parts.append(f"{first_key}:{temps[first_key]:.0f}°C")

            temp_str = "  ".join(parts)
            primary = list(temps.values())[0]
            color = _color_for(primary / 1.2)  # scale: 85°C → yellow
            self._tmp_row.set_value(temp_str, color)
        else:
            self._tmp_row.set_value("N/A — run LibreHardwareMonitor for temps", "#8b949e")

        fps_info = data.get("fps_info")
        if fps_info:
            proc = fps_info.get("process", "")
            title = fps_info.get("title", "")
            display = title if title else proc
            if len(display) > 40:
                display = display[:37] + "..."
            self._fps_row.set_value(f"active: {display}", "#8b949e")
        else:
            self._fps_row.set_value("N/A", "#8b949e")

        cpu_hist = data.get("cpu_hist", [0] * 60)
        ram_hist = data.get("ram_hist", [0] * 60)
        temp_hist = data.get("temp_hist", [0] * 60)
        self._graph.update_data(cpu_hist, ram_hist, temp_hist)
