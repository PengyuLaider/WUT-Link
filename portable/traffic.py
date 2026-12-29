"""Local-only, per-interface traffic display. Never initiate a transfer."""
from collections import deque
import re
import sys
import time
from pathlib import Path


def byte_counts(device):
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,32}", device) or device in (".", ".."):
        raise ValueError("无法识别无线网卡")
    if sys.platform == "darwin":
        import psutil
        row = psutil.net_io_counters(pernic=True, nowrap=False).get(device)
        if row is None:
            raise OSError("无线网卡不可用")
        return row.bytes_recv, row.bytes_sent
    base = Path("/sys/class/net") / device / "statistics"
    return int((base / "rx_bytes").read_text()), int((base / "tx_bytes").read_text())


def format_rate(value):
    if value is None:
        return "—", ""
    for unit in ("B/s", "KB/s", "MB/s", "GB/s"):
        if value < 1024 or unit == "GB/s":
            return (f"{value:.0f}" if value >= 100 or unit == "B/s" else f"{value:.2f}"), unit
        value /= 1024


class Meter:
    def __init__(self, read=byte_counts, clock=time.monotonic):
        self.read, self.clock = read, clock
        self.down, self.up = deque(maxlen=30), deque(maxlen=30)
        self.reset()

    def reset(self):
        self.prev = None
        self.down.clear()
        self.up.clear()

    def sample(self, device, ssid):
        if not ssid or not device:
            self.reset()
            return
        try:
            rx, tx = self.read(device)
        except (ImportError, OSError, TypeError, ValueError):
            self.reset()
            return
        now = self.clock()
        key = device, ssid
        if self.prev:
            prior, start, old_rx, old_tx = self.prev
            dt = now - start
            if key != prior or not 0 < dt <= 7 or rx < old_rx or tx < old_tx:
                self.reset()
            else:
                self.down.append((rx - old_rx) / dt)
                self.up.append((tx - old_tx) / dt)
        self.prev = (key, now, rx, tx)
