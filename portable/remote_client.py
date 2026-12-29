"""Optional recovery for an already installed desktop client.

No downloader, account automation or remote access configuration. A missing,
ambiguous or untrusted installation must never trigger a launch.
"""
from collections import deque
from pathlib import Path
import configparser
import os
import plistlib
import re
import shlex
import stat
import subprocess
import sys
import time


BUNDLE = "com.netease.uuremote"
APP = Path("/Applications/UURemote.app")
LABELS = {
    "off": "未启用", "paused": "已暂停", "missing": "未识别客户端", "invalid": "未通过校验",
    "idle": "监控未运行", "headless": "无桌面会话", "unknown": "等待检查", "running": "运行中",
    "confirm": "等待复查", "starting": "已请求启动", "failed": "启动失败", "cooldown": "等待重试",
    "limited": "已限制重试",
}


def mac_client():
    if not APP.is_dir():
        return None
    if APP.is_symlink():
        raise ValueError("应用路径无效")
    with (APP / "Contents/Info.plist").open("rb") as f:
        if plistlib.load(f).get("CFBundleIdentifier") != BUNDLE:
            raise ValueError("应用标识不匹配")
    return APP


def mac_signed(path):
    if path != APP or mac_client() != APP:
        return False
    verify = subprocess.run(["/usr/bin/codesign", "--verify", "--strict", "-R",
                             '=anchor apple generic and identifier "com.netease.uuremote"', str(APP)],
                            capture_output=True, timeout=10)
    if verify.returncode:
        return False
    info = subprocess.run(["/usr/bin/codesign", "-dv", "--verbose=4", str(APP)],
                          capture_output=True, text=True, timeout=8)
    if info.returncode or not re.search(r"^Authority=Developer ID Application: .*NetEase",
                                       info.stderr, re.MULTILINE | re.IGNORECASE):
        return False
    return subprocess.run(["/usr/sbin/spctl", "--assess", "--type", "execute", str(APP)],
                          capture_output=True, timeout=15).returncode == 0


def linux_trusted(path):
    """System installations only. Reject user-writable files and parent directories."""
    if not path.is_absolute() or not path.is_file():
        return False
    path = path.resolve(strict=True)
    if not any(path.is_relative_to(base) for base in ("/opt", "/usr/bin", "/usr/lib",
                                                       "/usr/share", "/usr/local")):
        return False
    for part in (path, *path.parents):
        st = part.stat()
        if st.st_uid != 0 or st.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            return False
    return True


def desktop_executable(text):
    # Only recognize specific desktop applications, never execute the Exec field.
    config = configparser.ConfigParser(interpolation=None, strict=False)
    config.read_string(text)
    entry = config["Desktop Entry"]
    names = {"uuremote", "网易uu远程", "uu远程", "neteaseuuremote"}
    if entry.get("Type") != "Application" or not any(
            entry.get(k, "").replace(" ", "").lower() in names
            for k in ("Name", "Name[zh_CN]", "Name[en]")):
        return None
    argv = shlex.split(entry.get("Exec", ""))
    if not argv or any(a not in ("%U", "%u", "%F", "%f") for a in argv[1:]):
        return None
    path = Path(argv[0])
    if not path.is_absolute() or path.name.lower() not in ("uuremote", "uu-remote", "uuyc"):
        return None
    return path


def linux_client():
    found = set()
    for folder in (Path("/usr/share/applications"), Path("/usr/local/share/applications")):
        for entry in folder.glob("*.desktop"):
            if "uu" not in entry.name.lower() or not linux_trusted(entry):
                continue
            try:
                path = desktop_executable(entry.read_text(encoding="utf8"))
                if path and linux_trusted(path):
                    path = path.resolve(strict=True)
                    if path.name.lower() not in ("uuremote", "uu-remote", "uuyc"):
                        continue
                    with path.open("rb") as f:
                        if f.read(4) == b"\x7fELF" and os.access(path, os.X_OK):
                            found.add(path)
            except (configparser.Error, ValueError, KeyError, OSError):
                continue
    if len(found) > 1:
        raise ValueError("存在多个客户端")
    return next(iter(found), None)


def discover():
    return mac_client() if sys.platform == "darwin" else linux_client()


def desktop_session():
    if sys.platform == "darwin":
        return os.getuid() != 0 and Path("/dev/console").stat().st_uid == os.getuid()
    return (os.getuid() != 0 and bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
            and not os.environ.get("SSH_CONNECTION"))


def observe():
    if not desktop_session():
        return "headless"
    target = discover()
    if not target:
        return "missing"
    if sys.platform == "darwin":
        from AppKit import NSRunningApplication
        return "running" if NSRunningApplication.runningApplicationsWithBundleIdentifier_(BUNDLE) else "absent"
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid != os.getuid():
                continue
            if (entry / "comm").read_text(errors="replace").strip().lower() != target.name.lower():
                continue
            if (entry / "exe").samefile(target):
                return "running"
            return "unknown"
        except (FileNotFoundError, ProcessLookupError):
            continue
    return "absent"


_children = []


def launch(allowed):
    path = discover()
    if not path or not desktop_session():
        return "missing"
    if sys.platform == "darwin":
        if not mac_signed(path):
            return "invalid"
    elif not linux_trusted(path):
        return "invalid"
    if not allowed() or observe() != "absent":
        return "unknown"
    if sys.platform == "darwin":
        # A fixed, verified application bundle only. Never resolve arbitrary URLs.
        result = subprocess.run(["/usr/bin/open", "-g", str(APP)], timeout=10, capture_output=True)
        return "starting" if result.returncode == 0 else "failed"
    _children[:] = [child for child in _children if child.poll() is None]
    if _children:
        return "running"
    _children.append(subprocess.Popen([str(path)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL, start_new_session=True))
    return "starting"


class ClientPolicy:
    def __init__(self, clock=time.monotonic, inspect=observe, start=launch):
        self.clock, self.inspect, self.start = clock, inspect, start
        self.history = deque()
        self.misses = self.attempts = 0
        self.last = None

    def tick(self, enabled, paused, allowed):
        now = self.clock()
        while self.history and now - self.history[0] >= 600:
            self.history.popleft()
        if not enabled or paused:
            self.misses = 0
            return "paused" if enabled else "off"
        try:
            state = self.inspect()
        except Exception:
            state = "unknown"
        if state != "absent":
            self.misses = 0
            return state
        self.misses += 1
        if self.misses < 2:
            return "confirm"
        if len(self.history) >= 3:
            return "limited"
        if self.history and now - self.history[-1] < 60:
            return "cooldown"
        self.misses = 0
        if not allowed():
            return "off"
        self.history.append(now)
        self.attempts += 1
        self.last = time.time()
        try:
            return self.start(allowed)
        except Exception:
            return "failed"
