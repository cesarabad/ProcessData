"""Background data collection thread."""
import psutil
import threading
import time
from collections import deque

try:
    import wmi as _wmi_mod
    _WMI_OK = True
except ImportError:
    _WMI_OK = False

try:
    import win32gui
    import win32process
    _WIN32_OK = True
except ImportError:
    _WIN32_OK = False

HISTORY = 60  # seconds of rolling history


def _fmt_bytes(b):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(b) < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} PB"


class SystemMonitor:
    def __init__(self):
        self._lock = threading.Lock()
        self._running = False
        self._thread = None

        self._cpu_hist = deque([0.0] * HISTORY, maxlen=HISTORY)
        self._ram_hist = deque([0.0] * HISTORY, maxlen=HISTORY)
        self._temp_hist = deque([0.0] * HISTORY, maxlen=HISTORY)

        self._prev_disk = None
        self._prev_net = None
        self._prev_ts = None

        self._data = {}
        self._procs = []

        self._wmi_root = None
        self._wmi_ohm = None
        self._wmi_lhm = None
        if _WMI_OK:
            try:
                self._wmi_root = _wmi_mod.WMI(namespace="root/wmi")
            except Exception:
                pass
            try:
                self._wmi_ohm = _wmi_mod.WMI(namespace="root/OpenHardwareMonitor")
            except Exception:
                pass
            try:
                self._wmi_lhm = _wmi_mod.WMI(namespace="root/LibreHardwareMonitor")
            except Exception:
                pass

    # ── public ──────────────────────────────────────────────────────────────

    def start(self):
        psutil.cpu_percent(interval=None)  # prime
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def get_data(self):
        with self._lock:
            return dict(self._data)

    def get_processes(self):
        with self._lock:
            return list(self._procs)

    # ── collection loop ──────────────────────────────────────────────────────

    def _loop(self):
        while self._running:
            try:
                self._collect()
            except Exception:
                pass
            time.sleep(1.0)

    def _collect(self):
        now = time.monotonic()

        cpu_pct = psutil.cpu_percent(interval=None)
        freq = psutil.cpu_freq()
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()

        disk = psutil.disk_io_counters()
        net = psutil.net_io_counters()

        disk_r = disk_w = net_s = net_r = 0.0
        if self._prev_ts:
            dt = now - self._prev_ts
            if dt > 0 and self._prev_disk:
                disk_r = (disk.read_bytes - self._prev_disk.read_bytes) / dt
                disk_w = (disk.write_bytes - self._prev_disk.write_bytes) / dt
                net_s = (net.bytes_sent - self._prev_net.bytes_sent) / dt
                net_r = (net.bytes_recv - self._prev_net.bytes_recv) / dt

        self._prev_disk = disk
        self._prev_net = net
        self._prev_ts = now

        self._cpu_hist.append(cpu_pct)
        self._ram_hist.append(mem.percent)

        temps = self._get_temps()
        primary_temp = self._primary_temp(temps)
        self._temp_hist.append(primary_temp if primary_temp is not None else 0.0)

        fps_info = self._get_fps_info()
        procs = self._get_procs()

        with self._lock:
            self._data = {
                "cpu_pct": cpu_pct,
                "cpu_freq": freq.current if freq else 0.0,
                "cpu_freq_max": freq.max if freq else 0.0,
                "cpu_count": psutil.cpu_count(logical=True),
                "cpu_hist": list(self._cpu_hist),
                "ram_pct": mem.percent,
                "ram_used": mem.used,
                "ram_total": mem.total,
                "ram_hist": list(self._ram_hist),
                "swap_pct": swap.percent,
                "disk_read": max(0.0, disk_r),
                "disk_write": max(0.0, disk_w),
                "net_sent": max(0.0, net_s),
                "net_recv": max(0.0, net_r),
                "temps": temps,
                "temp_hist": list(self._temp_hist),
                "fps_info": fps_info,
            }
            self._procs = procs

    # ── temperatures ─────────────────────────────────────────────────────────

    def _get_temps(self):
        temps = {}

        # psutil (works on Linux; rarely on Windows without special drivers)
        try:
            st = psutil.sensors_temperatures()
            if st:
                for chip, entries in st.items():
                    for e in entries:
                        label = e.label or chip
                        temps[label] = round(e.current, 1)
                if temps:
                    return temps
        except Exception:
            pass

        # LibreHardwareMonitor WMI namespace (preferred, more detailed)
        if self._wmi_lhm:
            try:
                for s in self._wmi_lhm.Sensor():
                    if s.SensorType == "Temperature":
                        temps[s.Name] = round(s.Value, 1)
                if temps:
                    return temps
            except Exception:
                self._wmi_lhm = None

        # OpenHardwareMonitor WMI namespace
        if self._wmi_ohm:
            try:
                for s in self._wmi_ohm.Sensor():
                    if s.SensorType == "Temperature":
                        temps[s.Name] = round(s.Value, 1)
                if temps:
                    return temps
            except Exception:
                self._wmi_ohm = None

        # ACPI thermal zones (coarse, always available)
        if self._wmi_root:
            try:
                for z in self._wmi_root.MSAcpi_ThermalZoneTemperature():
                    c = round((z.CurrentTemperature / 10.0) - 273.15, 1)
                    if 0 < c < 150:
                        name = z.InstanceName.split("\\")[-1] if "\\" in z.InstanceName else "Thermal"
                        temps[name] = c
            except Exception:
                pass

        return temps

    def _primary_temp(self, temps):
        if not temps:
            return None
        priority = ["CPU Package", "CPU Total", "Core #0", "CPU", "Thermal", "Package id 0"]
        for key in priority:
            if key in temps:
                return temps[key]
        return next(iter(temps.values()))

    # ── foreground / FPS ─────────────────────────────────────────────────────

    def _get_fps_info(self):
        if not _WIN32_OK:
            return None
        try:
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd:
                return None
            title = win32gui.GetWindowText(hwnd) or ""
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            try:
                proc_name = psutil.Process(pid).name()
            except Exception:
                proc_name = "unknown"
            return {"title": title[:50], "process": proc_name, "fps": None}
        except Exception:
            return None

    # ── processes ─────────────────────────────────────────────────────────────

    def _get_procs(self):
        procs = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info", "status"]):
            try:
                info = p.info
                rss = info["memory_info"].rss if info["memory_info"] else 0
                procs.append({
                    "pid": info["pid"],
                    "name": info["name"] or "",
                    "cpu": info["cpu_percent"] or 0.0,
                    "ram": rss,
                    "status": info["status"] or "",
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        procs.sort(key=lambda x: x["cpu"], reverse=True)
        return procs[:30]
