"""Operating-system adapters. No Wi-Fi passwords are read by this app."""
import json
import os
import subprocess
import sys


class Unavailable(RuntimeError):
    pass


def run(*args, data=None, timeout=12):
    env = dict(os.environ, LC_ALL="C" if sys.platform == "darwin" else "C.UTF-8", LANG="C")
    try:
        p = subprocess.run(args, capture_output=True, input=data, timeout=timeout,
                           encoding="utf-8", errors="strict", env=env, check=False)
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        raise Unavailable("系统网络工具不可用或超时，请检查依赖和权限") from None
    if p.returncode:
        raise Unavailable("系统操作失败，请检查 Wi-Fi、钥匙串或网络管理权限")
    return p.stdout.rstrip("\n")


class LinuxWifi:
    def nm(self, *args):
        flags = () if "-g" in args else ("--terse",)
        return run("nmcli", "--wait", "15", *flags, "--escape", "no", *args, timeout=19)

    def profile(self, uid):
        name = self.nm("-g", "802-11-wireless.ssid", "connection", "show", "uuid", uid)
        if not name or "\n" in name:
            raise Unavailable("无法确认 Wi-Fi 名称")
        return name

    def current(self):
        idle = []
        for row in self.nm("-f", "DEVICE,TYPE,STATE", "device", "status").splitlines():
            parts = row.rsplit(":", 2)
            if len(parts) != 3 or parts[1] != "wifi":
                continue
            device, _, state = parts
            if state == "connected":
                uid = self.nm("-g", "GENERAL.CON-UUID", "device", "show", device)
                name = self.profile(uid)
                # Never infer the SSID from a user's editable profile title.
                active = self.nm("-f", "IN-USE,SSID", "device", "wifi", "list",
                                 "ifname", device, "--rescan", "no")
                if "*:" + name not in active.splitlines():
                    raise Unavailable("暂时无法核实已连接的 Wi-Fi，暂停操作")
                return device, name
            if state == "disconnected":
                idle.append(device)
            elif state != "unavailable":
                raise Unavailable("无线网卡正在切换或由其他服务管理，稍后再试")
        if idle:
            return idle[0], ""
        raise Unavailable("未找到可用的 NetworkManager 无线网卡")

    def available(self, device):
        self.strength = {}
        for row in self.nm("-f", "SIGNAL,SSID", "device", "wifi", "list", "ifname",
                           device, "--rescan", "auto").splitlines():
            signal, sep, name = row.partition(":")
            if sep and name and signal.isdecimal():
                self.strength[name] = max(int(signal), self.strength.get(name, 0))
        result = {}
        for row in self.nm("-f", "UUID,TYPE", "connection", "show").splitlines():
            uid, _, kind = row.partition(":")
            if kind in ("802-11-wireless", "wifi"):
                try:
                    name = self.profile(uid)
                except Unavailable:
                    continue
                if name in self.strength:
                    result.setdefault(name, uid)
        return result

    def connect(self, device, uid):
        try:
            self.nm("connection", "up", "uuid", uid, "ifname", device)
            return True
        except Unavailable:
            return False


class MacWifi:
    def interface(self):
        import CoreWLAN
        from CoreLocation import CLLocationManager
        if CLLocationManager.authorizationStatus() not in (3, 4):
            raise Unavailable("请在系统设置中允许 WUT Link 使用定位服务以读取 Wi-Fi")
        interface = CoreWLAN.CWWiFiClient.sharedWiFiClient().interface()
        if not interface or not interface.powerOn():
            raise Unavailable("请开启 Mac 的 Wi-Fi")
        return interface

    def current(self):
        interface = self.interface()
        name = interface.ssid()
        if not name:
            # Link-active with a masked SSID must never trigger a switch.
            status = run("/sbin/ifconfig", str(interface.interfaceName()))
            if "status: inactive" not in status:
                raise Unavailable("Wi-Fi 名称不可见，已暂停自动操作")
        return str(interface.interfaceName()), str(name or "")

    def available(self, device):
        remembered = run("/usr/sbin/networksetup", "-listpreferredwirelessnetworks", device)
        saved = {x[1:] if x.startswith("\t") else x.lstrip() for x in remembered.splitlines()[1:]}
        interface = self.interface()
        if str(interface.interfaceName()) != device:
            raise Unavailable("无线网卡已变更")
        networks, error = interface.scanForNetworksWithName_error_(None, None)
        if error is not None:
            raise Unavailable("Wi-Fi 扫描失败，请检查定位权限")
        self.strength = {}
        for network in networks:
            name = network.ssid()
            if name and name in saved:
                key = str(name)
                self.strength[key] = max(int(network.rssiValue()), self.strength.get(key, -1000))
        return {key: key for key in self.strength}

    def connect(self, device, name):
        try:
            response = run("/usr/sbin/networksetup", "-setairportnetwork", device, name, timeout=25)
            return not response.strip()
        except Unavailable:
            return False


def location_request():
    from CoreLocation import CLLocationManager
    manager = CLLocationManager.alloc().init()
    if manager.authorizationStatus() == 0:
        manager.requestWhenInUseAuthorization()
    return manager


def credentials(operation="read", value=None):
    """Only a fixed key is exposed in argv. Account and password stay together."""
    label = "io.github.pengyulaider.wut-link"
    try:
        if sys.platform == "darwin":
            from keyring.backends.macOS import Keyring
            key = Keyring()
            if operation == "save":
                key.set_password(label, "campus", json.dumps(value))
                return
            if operation == "delete":
                key.delete_password(label, "campus")
                return
            raw = key.get_password(label, "campus")
        else:
            attrs = ("application", label, "profile", "campus")
            if operation == "save":
                run("secret-tool", "store", "--label=WUT Link", *attrs, data=json.dumps(value))
                return
            if operation == "delete":
                run("secret-tool", "clear", *attrs)
                return
            raw = run("secret-tool", "lookup", *attrs)
        pair = json.loads(raw)
        if isinstance(pair, list) and len(pair) == 2 and all(isinstance(x, str) and x for x in pair):
            return pair
    except Exception:
        pass
    raise Unavailable("请确认已填写账号和密码，并且系统钥匙串或 Secret Service 可用")
