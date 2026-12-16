"""WHUT captive portal adapter. The headless browser uses private pipes, not a TCP port."""
import json
import os
import select
import shutil
import signal
import sys
import tempfile
import time
from contextlib import contextmanager, ExitStack
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from platforms_wifi import run, Unavailable

PROBE = "http://www.msftconnecttest.com/connecttest.txt"
PATH = "/tpl/whut/login.html"


def portal_origin(url):
    if not url or any(c.isspace() or ord(c) < 32 for c in url) or "\\" in url:
        return None
    try:
        u = urlsplit(url)
        args = parse_qs(u.query, max_num_fields=64)
    except ValueError:
        return None
    if u.scheme not in ("http", "https") or u.path != PATH or u.fragment:
        return None
    host = "172.30.21.100"
    if u.netloc not in (host, host + (":443" if u.scheme == "https" else ":80")):
        return None
    if args.get("acip") and (args.get("ip") or args.get("userip")):
        return u.scheme + "://" + host + PATH


def probe(device, *options):
    try:
        return run("curl", "-q", "--silent", "--noproxy", "*", "--ipv4", "--interface", device,
                   "--max-time", "3", "--connect-timeout", "2", *options, timeout=5)
    except Unavailable:
        return ""


def internet(device):
    if not shutil.which("curl"):
        raise Unavailable("请先安装 curl")
    result = probe(device, "--max-filesize", "1024", "--header", "Cache-Control: no-cache",
                   "--write-out", "\n%{http_code}", PROBE)
    if result.strip() == "Microsoft Connect Test\n200":
        return True
    status = probe(device, "--head", "--output", os.devnull, "--write-out", "%{http_code}",
                   "https://www.baidu.com/")
    return len(status) == 3 and status[0] in "23" and status.isdigit()


def browser_path():
    if sys.platform == "darwin":
        for folder in (Path("/Applications"), Path.home() / "Applications"):
            for product in ("Google Chrome", "Microsoft Edge", "Chromium"):
                path = folder / (product + ".app") / "Contents/MacOS" / product
                if path.is_file():
                    return str(path)
    else:
        for name in ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
            binary = shutil.which(name)
            if binary:
                return binary
    raise Unavailable("未找到受支持的 Chromium 系浏览器")


class Pipe:
    def __init__(self, sender, reader):
        self.sender, self.reader = sender, reader
        self.number = 0
        self.buffer = b""
        self.deadline = time.monotonic() + 22
        self.session = None

    def remaining(self):
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError()
        return left

    def call(self, method, **params):
        self.number += 1
        packet = dict(id=self.number, method=method, params=params)
        if self.session and not method.startswith("Browser."):
            packet["sessionId"] = self.session
        data = json.dumps(packet).encode() + b"\0"
        while data:
            if not select.select([], [self.sender], [], self.remaining())[1]:
                raise TimeoutError()
            data = data[os.write(self.sender, data[:4096]):]
        while True:
            while b"\0" not in self.buffer:
                if not select.select([self.reader], [], [], self.remaining())[0]:
                    raise TimeoutError()
                part = os.read(self.reader, 65536)
                if not part or len(self.buffer) > 2**21:
                    raise OSError()
                self.buffer += part
            raw, self.buffer = self.buffer.split(b"\0", 1)
            result = json.loads(raw)
            if result.get("id") == self.number:
                if "error" in result:
                    raise OSError()
                return result["result"]

    def evaluate(self, expression):
        return self.call("Runtime.evaluate", expression=expression, returnByValue=True)["result"].get("value")


@contextmanager
def browser():
    import fcntl
    binary = browser_path()
    with ExitStack() as stack:
        tmp = stack.enter_context(tempfile.TemporaryDirectory(prefix="wut-link-", ignore_cleanup_errors=True))

        def pair():
            fds = os.pipe()
            for fd in fds:
                stack.callback(os.close, fd)
            return fds

        source, sender = pair()
        reader, dest = pair()
        actions = [(os.POSIX_SPAWN_OPEN, i, os.devnull, os.O_RDWR, 0) for i in range(3)]
        for old, target in ((source, 3), (dest, 4)):
            high = fcntl.fcntl(old, fcntl.F_DUPFD_CLOEXEC, 5)
            stack.callback(os.close, high)
            actions.append((os.POSIX_SPAWN_DUP2, high, target))
        args = [binary, "--headless=new", "--no-first-run", "--no-default-browser-check",
                "--disable-background-networking", "--remote-debugging-pipe", "--no-proxy-server",
                "--user-data-dir=" + tmp, "about:blank"]
        pid = os.posix_spawn(binary, args, os.environ, file_actions=actions)
        channel = Pipe(sender, reader)
        try:
            yield channel
        finally:
            channel.deadline = time.monotonic() + 1
            try:
                channel.call("Browser.close")
            except (OSError, ValueError, KeyError):
                pass
            for _ in range(20):
                if os.waitpid(pid, os.WNOHANG)[0]:
                    break
                time.sleep(0.1)
            else:
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                os.waitpid(pid, 0)


FORM = """((expected, pair) => {
 if (location.origin + location.pathname !== expected || location.username || location.password) return false;
 const byId = id => document.getElementById(id);
 const visible = el => el && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden';
 const user = byId('username'), password = byId('password'), button = byId('login-account');
 if (!visible(user) || !visible(password) || !visible(button) || button.disabled ||
     visible(byId('codeNumber')) || password.type !== 'password' ||
     typeof window.checkForm !== 'function') return false;
 if (!pair) return true;
 user.value = pair[0]; password.value = pair[1];
 for (const field of [user, password]) field.dispatchEvent(new Event('input', {bubbles:true}));
 button.click();
 return true;
})"""


def submit(url, valid, read_credentials):
    expected = portal_origin(url)
    if not expected or not valid():
        return ""
    with browser() as client:
        target = client.call("Target.createTarget", url="about:blank")["targetId"]
        client.session = client.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        client.call("Page.navigate", url=url)
        while not client.evaluate(FORM + "(" + json.dumps(expected) + ",null)"):
            client.remaining()
            time.sleep(0.3)
        if not valid():
            return ""
        pair = read_credentials()
        if not valid():
            return ""
        expression = FORM + "(" + json.dumps(expected) + "," + json.dumps(pair) + ")"
        if client.evaluate(expression):
            time.sleep(4)
            return "已提交登录，正在确认能否上网"
        return "页面已变更，请手动认证"


def sign_in(device, valid, read_credentials):
    for address in (PROBE, "http://1.1.1.1/"):
        url = probe(device, "--output", os.devnull, "--write-out", "%{redirect_url}", address)
        if portal_origin(url):
            try:
                return submit(url, valid, read_credentials)
            except Unavailable as exc:
                return str(exc)
            except (OSError, KeyError, ValueError):
                return "未能完成认证，请检查浏览器、凭据或验证码"
    return ""
