"""Network policy shared by the Linux and macOS clients. No I/O at import."""
from dataclasses import dataclass

VERSION = "2.2.0"
CAMPUS = "WHUT-WLAN"


@dataclass(frozen=True)
class Rules:
    backups: tuple = ()
    wait: int = 120
    login: bool = True
    recover: bool = False

    def __post_init__(self):
        if type(self.wait) is not int or not 30 <= self.wait <= 300:
            raise ValueError("认证等待时间应为 30 至 300 秒")
        if type(self.login) is not bool or type(self.recover) is not bool:
            raise ValueError("请检查自动恢复选项")
        for name in self.backups:
            if (not isinstance(name, str) or not name.strip() or len(name.encode()) > 32
                    or not name.isprintable() or name == CAMPUS):
                raise ValueError("备用名称不能与校园网相同，长度应在 1 至 32 字节之间")
        if len(set(self.backups)) != len(self.backups):
            raise ValueError("请删除重复的 Wi-Fi 名称")

    @classmethod
    def load(cls, data):
        if data.get("campusSsid") != CAMPUS or not isinstance(data.get("backupSsids"), list):
            raise ValueError("校园网配置无效")
        return cls(tuple(data["backupSsids"]), data["loginWaitSeconds"], data["autoLogin"], data["recover"])

    def public(self):
        return dict(campusSsid=CAMPUS, backupSsids=list(self.backups),
                    loginWaitSeconds=self.wait, autoLogin=self.login, recover=self.recover)


class Monitor:
    """One tick at a time. Inject the Wi-Fi adapter, clock and portal for tests."""
    def __init__(self, rules, wifi, internet, sign_in, clock, active=lambda: True):
        self.rules, self.wifi = rules, wifi
        self.internet, self.sign_in = internet, sign_in
        self.clock, self.active = clock, active
        self.link = None
        self.source = ""
        self.next_login = self.next_switch = 0
        self.tried = set()

    def result(self, message, online=None):
        name = self.link[1] if self.link else ""
        scope = ("校园内网" if name == CAMPUS else "外网") if name else "未连接"
        return dict(ssid=name, scope=scope, work=name in (CAMPUS,) + self.rules.backups,
                    online=online, message=message, observe=not self.rules.recover)

    def unchanged(self):
        return self.active() and self.wifi.current() == self.link

    def tick(self):
        link = self.wifi.current()
        device, name = link
        now = self.clock()
        if self.link != link:
            if self.link and self.link[0] != device:
                self.source = ""
                self.tried.clear()
            self.link = link
            self.since, self.failures = now, 0
            self.deadline, self.action = None, ""
            self.last = self.result("等待检测")
            self.next_probe = 0
        if name and name not in (CAMPUS,) + self.rules.backups:
            self.tried.clear()
            self.source = ""
            return self.result("手动连接的其他 Wi-Fi，保持当前连接")
        if not name:
            if self.rules.recover and now - self.since >= 6:
                return self.switch()
            return self.result("等待 Wi-Fi 连接", False)
        self.source = name
        if now < self.next_probe:
            return self.last
        self.next_probe = now + 8
        online = self.internet(device)
        if not self.unchanged():
            self.link = None
            return self.result("连接或配置已变更，重新检测")
        if online:
            self.failures = self.next_switch = 0
            self.deadline, self.action = None, ""
            self.tried.clear()
            self.last = self.result("可以上网，请另行确认远程服务是否可达", True)
        else:
            self.failures += 1
            if self.failures < 3:
                self.last = self.result(f"互联网检测失败 {self.failures} / 3，复查中")
            elif not self.rules.recover:
                self.last = self.result("只观察，当前无法上网", False)
            elif name == CAMPUS:
                self.last = self.campus()
            else:
                self.last = self.switch()
        return self.last

    def campus(self):
        now = self.clock()
        if self.deadline is None:
            self.deadline = now + self.rules.wait
        message = "等待武理认证页"
        if not self.rules.login:
            message = "已关闭自动认证，等待手动登录"
        elif self.action:
            message = self.action
        elif now < self.next_login:
            message = "短期内已尝试登录，请检查在线设备名额"
        else:
            # Only a verified redirect can start a login. Do not resubmit a
            # rejected password on every probe or fight other logged-in devices.
            self.action = self.sign_in(self.link[0], self.unchanged)
            if self.action:
                self.next_login = self.clock() + 300
                self.deadline = self.clock() + self.rules.wait
                message = self.action
        if self.clock() < self.deadline:
            return self.result(message, False)
        return self.switch(message)

    def switch(self, reason="网络不可用"):
        now = self.clock()
        if now < self.next_switch:
            return self.result(reason + "，稍后复查", False)
        device, name = self.link
        targets = (CAMPUS,) + self.rules.backups
        if not name and self.source:
            targets = tuple(x for x in targets if x != self.source) + (self.source,)
        if name:
            self.tried.add(name)
        if name == CAMPUS and not self.rules.backups:
            return self.result(reason + "，保持校园网连接", False)
        saved = self.wifi.available(device)
        for candidate in targets:
            if candidate in self.tried or candidate not in saved:
                continue
            if not self.unchanged():
                return self.result("连接已变更，取消切换")
            self.tried.add(candidate)
            if self.wifi.connect(device, saved[candidate]):
                return self.result(f"已请求连接 {candidate}，等待复查")
        self.next_switch = self.clock() + 90
        self.tried.clear()
        return self.result(reason + "，暂无可用备用网络", False)
