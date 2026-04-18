# PC Monitor

A lightweight Windows system monitor with real-time CPU, RAM, temperature, and process tracking.

## Requirements

- Python 3.10+
- Windows 10/11

## Setup

```bash
pip install -r requirements.txt
```

> **Note:** PySide6 is already included in Anaconda. If you use a plain `python -m venv`, install with `pip install -r requirements.txt` as usual.

## Run

```bash
python main.py
```

## Features

| Feature | Notes |
|---|---|
| CPU % + frequency | Real-time, updated every second |
| RAM usage | Used / Total with percentage |
| Disk I/O | Read and write rates |
| Network I/O | Upload and download rates |
| Temperatures | Requires LibreHardwareMonitor or OpenHardwareMonitor running as a service for accurate core temps. Falls back to ACPI thermal zones. |
| FPS | Shows active window/process. True FPS counters require game overlay integration (e.g. FRAPS, RivaTuner). |
| Graphs | 60-second rolling history: CPU (blue), RAM (green), Temp (red, scaled 0–120°C) |
| Process table | Top 30 processes, sortable by CPU% or RAM |

## Temperature setup (optional but recommended)

For accurate CPU/GPU temperatures:

1. Download [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor)
2. Run it with administrator privileges
3. Enable: *Options → WMI Provider*
4. PC Monitor will auto-detect it on next start

## UI

- **Drag** the title bar to move the window
- **📌** button: toggle always-on-top
- **✕** button: close
- Window is resizable from any edge/corner

## Architecture

```
main.py                  → QApplication entry point
src/
  monitor.py             → Background thread: psutil + WMI data collection
  window.py              → QMainWindow with frameless design + 1s QTimer
  widgets/
    overview.py          → Metric rows + pyqtgraph scrolling plots
    processes.py         → Sortable QTableWidget of processes
```
