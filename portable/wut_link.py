#!/usr/bin/env python3
"""WUT Link desktop and foreground monitor."""
import argparse
import getpass
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import time
import threading
import remote_client
from dataclasses import replace

from recovery import CAMPUS, VERSION, Monitor, Rules
from platforms_wifi import credentials, location_request, LinuxWifi, MacWifi, Unavailable
from portal import sign_in, internet

MAC = sys.platform == "darwin"
HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
ROOT = (HOME / "Library/Application Support/WUT Link") if MAC else CONFIG / "wut-link"
PROFILE = ROOT / "wifi-settings.json"
STATUS = ROOT / "status.json"
APPEARANCE = ROOT / "appearance.json"
REMOTE = ROOT / "uu-status.json"
PAUSE = ROOT / "uu-pause.json"
LABEL = "io.github.pengyulaider.wut-link"
STARTUP = (HOME / "Library/LaunchAgents" / (LABEL + ".plist")) if MAC else CONFIG / "autostart/wut-link.desktop"


def write_file(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(payload)
    os.replace(temp.name, path)


def write_json(path, data):
    write_file(path, json.dumps(data, ensure_ascii=False, indent=2).encode())


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def command():
    if getattr(sys, "frozen", False):
        return [sys.executable, "--monitor"]
    return [sys.executable, str(Path(__file__).resolve()), "--monitor"]


def autostart(enable):
    if not enable:
        STARTUP.unlink(missing_ok=True)
    elif MAC:
        write_file(STARTUP, plistlib.dumps(dict(Label=LABEL, ProgramArguments=command(), RunAtLoad=True)))
    else:
        def quote(item):
            if any(ch in item for ch in '\n\r'):
                raise ValueError("程序路径不能含换行")
            for ch in ('\\', '"', '$', chr(96)):
                item = item.replace(ch, '\\' + ch)
            return '"' + item.replace('\\', '\\\\').replace('%', '%%') + '"'
        exe = " ".join(quote(item) for item in command())
        write_file(STARTUP, ("[Desktop Entry]\nType=Application\nName=WUT Link\nExec=" + exe + "\n").encode())


def current_rules():
    data = read_json(PROFILE)
    return Rules.load(data) if data else Rules()


def save(rules, enabled=True):
    write_json(PROFILE, dict(rules.public(), enabled=enabled, revision=time.time_ns()))


def preferences():
    try:
        options = read_json(APPEARANCE)
        mode = options.get("theme")
        return (mode if mode in ("dark", "light", "system") else "system",
                min(100, max(0, int(options.get("glass", 55)))))
    except (AttributeError, OSError, ValueError, TypeError):
        return "system", 55


def save_preferences(theme, glass):
    write_json(APPEARANCE, {"theme": theme, "glass": glass})


def pause_uu(pause):
    write_json(PAUSE, {"until": time.time() + 3600 if pause else 0})


def paused_until():
    return float(read_json(PAUSE).get("until", 0))


def watch_uu(stop):
    policy = remote_client.ClientPolicy()
    while not stop.is_set():
        try:
            state = read_json(PROFILE)
            enabled = state.get("enabled") is True and state.get("keepUuRemote") is True
            def allowed():
                return (not stop.is_set() and enabled and read_json(PROFILE) == state
                        and paused_until() <= time.time())
            label = policy.tick(enabled, paused_until() > time.time(), allowed)
            if enabled:
                write_json(REMOTE, dict(state=label, attempts=policy.attempts, last=policy.last,
                                        revision=state.get("revision"), updated=time.time()))
        except (ValueError, OSError, AttributeError, TypeError):
            pass
        stop.wait(10)


def live_status():
    data = read_json(PROFILE)
    row = read_json(STATUS)
    if (not data.get("enabled") or not row or row.get("revision") != data.get("revision")
            or not 0 <= time.time() - row.get("updated", 0) <= 75):
        return {}
    return row


def remote_status():
    data = read_json(PROFILE)
    if not data.get("keepUuRemote"):
        return {"state": "off"}
    if not data.get("enabled"):
        return {"state": "idle"}
    if paused_until() > time.time():
        return {"state": "paused"}
    row = read_json(REMOTE)
    if row.get("revision") != data.get("revision") or not 0 <= time.time() - row.get("updated", 0) <= 45:
        return {"state": "unknown"}
    return row


def apply_profile(rules, user, password, startup):
    if rules.uu and not remote_client.discover():
        raise ValueError("未找到可识别的 UU 原生客户端。请检查安装，或关闭 UU 自启后保存。")
    if user or password:
        if not (user.strip() and password):
            raise ValueError("账号和密码需要一起填写")
        credentials("save", [user.strip(), password])
    elif rules.recover and rules.login:
        credentials()
    autostart(startup)
    save(rules)
    subprocess.Popen(command(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


def forget():
    save(replace(current_rules(), uu=False), False)
    credentials("delete")
    PAUSE.unlink(missing_ok=True)
    REMOTE.unlink(missing_ok=True)


def monitor(ask=False, foreground=False):
    import fcntl
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (ROOT / "watch.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if foreground:
                print("监控已在本机运行。")
            return
        ephemeral = None
        if ask:
            if not sys.stdin.isatty():
                raise Unavailable("临时登录需要交互式终端")
            ephemeral = [input("校园网账号 ").strip(), getpass.getpass("校园网密码 ")]
            if not all(ephemeral):
                raise ValueError("请填写完整的账号和密码")
        wifi = MacWifi() if MAC else LinuxWifi()
        stop_client = threading.Event()
        worker = threading.Thread(target=watch_uu, args=(stop_client,), daemon=True)
        worker.start()
        try:
            run_monitor(wifi, ephemeral, foreground)
        finally:
            stop_client.set()
            worker.join(timeout=1)


def run_monitor(wifi, ephemeral, foreground):
    previous = snapshot = None
    policy = None
    last_report = 0
    while True:
        data = read_json(PROFILE)
        if not data.get("enabled"):
            if foreground:
                print("尚未启用监控。请先运行 --configure。")
            return
        if snapshot != data:
            old_login = policy.next_login if policy else 0
            snapshot = data
            policy = Monitor(Rules.load(data), wifi, internet,
                             lambda d, ok: sign_in(d, ok, lambda: ephemeral or credentials()),
                             time.monotonic, lambda: read_json(PROFILE) == snapshot)
            policy.next_login = old_login
        try:
            result = policy.tick()
        except Unavailable as exc:
            result = {"message": str(exc)}
        except Exception:
            result = {"message": "暂时无法查询无线状态，请检查环境和系统权限"}
        if previous != result or time.monotonic() - last_report >= 12:
            if foreground and previous != result:
                print(display(result), flush=True)
            write_json(STATUS, dict(result, updated=time.time(), revision=data.get('revision')))
            previous, last_report = result, time.monotonic()
        time.sleep(3)


def display(row):
    if "scope" not in row:
        return row.get("message", "等待监控启动")
    mode = "工作网络" if row["work"] else "非工作网络"
    online = {True: "可上网", False: "无法上网", None: "未确认"}[row["online"]]
    return " · ".join((row["ssid"] or "—", row["scope"], mode, online)) + "\n" + row["message"]


def status():
    if not read_json(PROFILE).get("enabled"):
        return "监控未启用"
    row = live_status()
    if not row:
        return "等待后台更新，请确认监控进程正在运行"
    text = display(row)
    if current_rules().uu:
        text += "\nUU 远程 · " + remote_client.LABELS[remote_status()["state"]]
    return text


def gui():
    try:
        from desktop import Desktop
        import tkinter as tk
    except ImportError:
        raise Unavailable("桌面需安装 Tk、Pillow 和 ImageTk，终端配置请用 --configure") from None
    root = tk.Tk()
    window = Desktop(root, sys.modules[__name__])
    if MAC:
        root.after(500, lambda: setattr(root, "location", location_request()))
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description="WUT Link · 武理校园网助手")
    parser.add_argument("--version", action="version", version=VERSION)
    actions = parser.add_mutually_exclusive_group()
    for name in ("monitor", "foreground", "configure", "stop", "status", "self-test"):
        actions.add_argument("--" + name, action="store_true")
    parser.add_argument("--ask", action="store_true", help="仅在前台临时输入凭据")
    args = parser.parse_args()
    if args.ask and not args.foreground:
        parser.error("--ask 与 --foreground 一起使用")
    if args.self_test:
        import tkinter
        from PIL import ImageTk
        from desktop import Desktop
        from traffic import Meter
        assert Desktop and ImageTk and Meter
        if MAC:
            import psutil
            from AppKit import NSRunningApplication
            assert psutil.net_io_counters and NSRunningApplication.runningApplicationsWithBundleIdentifier_
            import CoreLocation, CoreWLAN
            from keyring.backends.macOS import Keyring
            assert CoreWLAN.CWWiFiClient and CoreLocation.CLLocationManager and Keyring
            assert hasattr(CoreWLAN.CWInterface, "scanForNetworksWithName_error_")
            assert hasattr(CoreLocation.CLLocationManager, "requestWhenInUseAuthorization")
        assert tkinter.TkVersion >= 8.6 and Rules.load(Rules().public()) == Rules()
        return
    if args.monitor or args.foreground:
        monitor(args.ask, args.foreground)
    elif args.configure:
        if not sys.stdin.isatty():
            raise Unavailable("请在交互式终端中配置")
        print("校园网 WHUT-WLAN。门户可能使用 HTTP。请确认目标主机和网络可信。")
        items = []
        while True:
            name = input("备用 Wi-Fi（每次一个，回车结束） ")
            if not name:
                break
            items.append(name)
        wait = int(input("认证等待秒数 [120] ") or 120)
        recover = input("允许自动登录和切换 Wi-Fi？[y/N] ").lower() == "y"
        login = input("启用校园自动登录？[y/N] ").lower() == "y"
        # A terminal setup must not inherit implicit fallbacks or desktop launches.
        rules = Rules(tuple(items), wait, login, recover)
        if login and input("保存到系统钥匙串？[y/N] ").lower() == "y":
            pair = [input("账号 ").strip(), getpass.getpass("密码 ")]
            if not all(pair):
                raise ValueError("请提供账号和密码")
            credentials("save", pair)
        save(rules)
        print("配置已保存。可运行 --foreground，临时输入凭据请加 --ask。")
    elif args.stop:
        save(current_rules(), False)
    elif args.status:
        print(status())
    else:
        gui()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, Unavailable, OSError) as exc:
        sys.exit(str(exc))
    except KeyboardInterrupt:
        pass
