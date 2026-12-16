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

from recovery import CAMPUS, VERSION, Monitor, Rules
from platforms_wifi import credentials, location_request, LinuxWifi, MacWifi, Unavailable
from portal import sign_in, internet

MAC = sys.platform == "darwin"
HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
ROOT = (HOME / "Library/Application Support/WUT Link") if MAC else CONFIG / "wut-link"
PROFILE = ROOT / "wifi-settings.json"
STATUS = ROOT / "status.json"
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
                write_json(STATUS, dict(result, updated=time.time()))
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
    row = read_json(STATUS)
    if not row or time.time() - row.get("updated", 0) > 75:
        return "等待后台更新，请确认监控进程正在运行"
    return display(row)


def gui():
    import tkinter as tk
    from tkinter import ttk, messagebox
    root = tk.Tk()
    root.title("WUT Link  ·  " + VERSION)
    root.minsize(660, 540)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)
    rules = current_rules()
    title = tk.Frame(root, bg="#0b385f", padx=24, pady=17)
    title.grid(sticky="ew")
    tk.Label(title, text="WUT Link     /     武理校园网助手", bg="#0b385f", fg="white",
             font=("TkDefaultFont", 17, "bold")).pack(anchor="w")
    live = tk.Label(title, text="正在读取状态…", anchor="w", justify="left", wraplength=610,
                    bg="#0b385f", fg="#bfe8ff")
    live.pack(anchor="w", pady=(7, 0))
    tabs = ttk.Notebook(root)
    tabs.grid(row=1, column=0, sticky="nsew", padx=18, pady=14)
    campus, backups, settings = [ttk.Frame(tabs, padding=18) for _ in range(3)]
    for panel, name in zip((campus, backups, settings), ("校园网认证", "备用 Wi-Fi", "远程与启动")):
        tabs.add(panel, text="  " + name + "  ")

    def hint(parent, label):
        ttk.Label(parent, text=label, wraplength=553, justify="left").pack(anchor="w", pady=5)

    def flag(parent, text, initial):
        var = tk.BooleanVar(root, initial)
        ttk.Checkbutton(parent, text=text, variable=var).pack(anchor="w", pady=5)
        return var

    def field(name, value="", hidden=False):
        row = ttk.Frame(campus)
        row.pack(fill="x", pady=4)
        ttk.Label(row, text=name, width=15).pack(side="left")
        entry = ttk.Entry(row, show="●" if hidden else "")
        entry.insert(0, value)
        entry.pack(side="left", fill="x", expand=True)
        return entry

    hint(campus, CAMPUS + "    ·    校园内网")
    login = flag(campus, "在武汉理工大学门户自动认证", rules.login)
    user = field("校园网账号")
    password = field("密码", hidden=True)
    wait = field("等待秒数", str(rules.wait))
    hint(campus, "首次启用自动登录时填写本人账号和密码。之后两项留空可保留钥匙串中的凭据。等待时间为 30 至 300 秒。")
    hint(campus, "门户可能使用 HTTP，请只在可信的校园网内启用自动认证。")
    hint(backups, "每行一个私人 Wi-Fi 名称，按从上到下的顺序尝试。请先在系统中保存对应网络。")
    names = tk.Text(backups, height=6, width=40, wrap="none", padx=8, pady=8, undo=True)
    names.pack(fill="both", expand=True, pady=8)
    names.insert("1.0", "\n".join(rules.backups))
    hint(backups, "这些网络均为外网。两个频段可以分行添加。需要保留校内地址时请留空。")
    recover = flag(settings, "允许自动认证和切换网络（关闭后只观察）", rules.recover)
    startup = flag(settings, "当前用户登录桌面后启动监控", STARTUP.exists())
    hint(settings, "远程工位    /    在被访问的主机上启用。被挤下线后先尝试校园认证，遇到设备上限请释放名额。两次尝试至少间隔 5 分钟。")
    hint(settings, "校内 SSH    /    留空备用列表。更换网络可能导致校内地址失效。恢复联网后请在远端确认服务。")
    hint(settings, "关闭本窗口后监控仍可运行。点击“停止监控”可一直停到下次手动保存。")
    bar = ttk.Frame(root, padding=(18, 0, 18, 17))
    bar.grid(row=2, column=0, sticky="ew")

    def refresh():
        try:
            live.configure(text=status())
        except (OSError, ValueError):
            live.configure(text="无法读取状态文件")
        root.after(3000, refresh)

    def protect(action):
        def wrapped():
            try:
                action()
            except (ValueError, Unavailable) as exc:
                messagebox.showerror("WUT Link", str(exc), parent=root)
            except OSError:
                messagebox.showerror("WUT Link", "无法保存设置或启动后台进程", parent=root)
        return wrapped

    def apply():
        items = tuple(x for x in names.get("1.0", "end-1c").splitlines() if x)
        new = Rules(items, int(wait.get()), login.get(), recover.get())
        if user.get() or password.get():
            if not (user.get().strip() and password.get()):
                raise ValueError("账号和密码需要一起填写")
            credentials("save", [user.get().strip(), password.get()])
            user.delete(0, "end")
            password.delete(0, "end")
        elif new.recover and new.login:
            credentials()
        autostart(startup.get())
        save(new)
        subprocess.Popen(command(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
        live.configure(text="已保存，正在更新监控状态")

    def forget():
        if messagebox.askyesno("WUT Link", "停止监控并删除本机保存的校园网账号和密码？", parent=root):
            save(current_rules(), False)
            credentials("delete")
            user.delete(0, "end")
            password.delete(0, "end")
            live.configure(text="已删除本机登录信息")

    ttk.Button(bar, text="删除凭据", command=protect(forget)).pack(side="left")
    ttk.Button(bar, text="保存并启动", command=protect(apply)).pack(side="right")
    ttk.Button(bar, text="停止监控", command=protect(lambda: save(current_rules(), False))).pack(side="right", padx=10)
    if MAC:
        root.after(500, lambda: setattr(root, "location", location_request()))
    refresh()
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
        if MAC:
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
