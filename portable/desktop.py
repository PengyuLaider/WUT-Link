"""WUT Link 3 desktop. The monitor and terminal interface never import Tk or PIL."""
import json
from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk
from tkinter import filedialog, font, messagebox

from PIL import ImageTk
from glass import backdrop, sail, tint
from platforms_wifi import Unavailable
from recovery import CAMPUS, Rules, VERSION
from remote_client import LABELS, discover
from traffic import Meter, format_rate

PAGES = ("连接概览", "校园网认证", "备用 Wi-Fi", "UU 远程", "设置")
SUBS = ("当前无线连接与实时流量", "只在校园 Wi-Fi 上访问武理认证门户",
        "管理已经在系统中保存的备用网络", "在工位上保持 UU 远程运行", "外观、登录启动与配置迁移")
REMOTE_NOTES = {
    "off": "尚未启用。仅在本机确认需要时开启并保存。",
    "running": "已检测到客户端。实际远程连接请在另一台设备上确认。",
    "limited": "触发重试限制，稍后会继续检查。请先排查客户端退出原因。",
    "headless": "需要本机普通用户的图形桌面。终端监控不会创建桌面会话。",
    "missing": "未识别到受支持的原生客户端。Wi-Fi 监控照常运行。",
    "invalid": "客户端校验未通过，本次没有启动应用。",
    "failed": "启动失败，请先检查客户端是否能正常打开。",
    "paused": "自动恢复已暂停，不影响已运行的客户端或网络监控。",
    "idle": "保存并启动监控后才会检查客户端。",
    "confirm": "暂未检测到客户端，等待下一次检查。",
    "starting": "已经请求启动，正在等待客户端运行。",
    "cooldown": "上次尝试距现在不足一分钟，请稍候。",
}


def system_dark():
    try:
        args = (["/usr/bin/defaults", "read", "-g", "AppleInterfaceStyle"] if sys.platform == "darwin"
                else ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"])
        result = subprocess.run(args, capture_output=True, timeout=1, text=True)
        return result.returncode == 0 and "dark" in result.stdout.lower()
    except (OSError, subprocess.TimeoutExpired):
        return False


class Desktop:
    def __init__(self, root, app):
        self.root, self.app = root, app
        self.mode, self.level = app.preferences()
        self.dark = self.mode == "dark" or (self.mode == "system" and system_dark())
        self.canvas = tk.Canvas(root, highlightthickness=0, borderwidth=0, takefocus=1)
        self.canvas.pack(expand=True, fill="both")
        root.title("WUT Link   ·   " + VERSION)
        root.minsize(740, 516)
        root.geometry(f"{min(root.winfo_screenwidth()-30,1100)}x{min(root.winfo_screenheight()-70,720)}")
        self.logo = ImageTk.PhotoImage(sail(128))
        if sys.platform != "darwin":
            root.iconphoto(True, self.logo)
        installed = set(font.families(root))
        self.face = next((x for x in ("PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei UI",
                                       "WenQuanYi Micro Hei", "Source Han Sans SC") if x in installed),
                         font.nametofont("TkDefaultFont").actual("family"))
        self.fonts = {}
        self.meter = Meter()
        self.fields = {key: tk.StringVar(root) for key in ("user", "password", "wait", "ssid")}
        self.controls = {}
        for key, var in self.fields.items():
            entry = tk.Entry(self.canvas, textvariable=var, show="•" if key == "password" else "",
                             highlightthickness=0, bd=0, relief="flat", exportselection=False)
            self.controls[key] = entry
        self.controls["ssid"].bind("<Return>", lambda e: self.act(self.add))
        self.selected = -1
        self.offset = 0
        self.share_names = self.folded = self.dirty = False
        self.startup = app.STARTUP.exists()
        self.loaded = app.PROFILE.exists()
        self.page = 0 if self.loaded else 1
        self.row = self.remote = {}
        self.active = False
        self.note = "已读取本机配置。" if self.loaded else "填写本人的校园网账号和密码，或关闭自动认证。"
        self.load_rules(app.current_rules())
        self.actions, self.focus_index = [], -1
        self.cache_key = self.pending = self.focus_rect = None
        self.last_theme_check = 0
        self.canvas.bind("<Configure>", self.resize)
        self.canvas.bind("<Motion>", self.hover)
        self.canvas.bind("<Button-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Leave>", lambda e: self.canvas.delete("hover"))
        self.canvas.bind("<MouseWheel>", lambda e: self.scroll(-1 if e.delta > 0 else 1))
        if not app.MAC:
            self.canvas.bind("<Button-4>", lambda e: self.scroll(-1))
            self.canvas.bind("<Button-5>", lambda e: self.scroll(1))
        self.canvas.bind("<Tab>", lambda e: self.traverse(1))
        self.canvas.bind("<Shift-Tab>", lambda e: self.traverse(-1))
        self.canvas.bind("<Return>", self.activate)
        self.canvas.bind("<space>", self.activate)
        self.dragging = False
        for i in range(len(PAGES)):
            root.bind(f"<Control-Key-{i+1}>", lambda e, n=i: self.navigate(n))
        root.bind("<Control-s>", lambda e: self.act(self.apply))
        if app.MAC:
            root.bind("<Command-s>", lambda e: self.act(self.apply))
        self.poll()

    def load_rules(self, rules):
        self.backups = list(rules.backups)
        self.fields["wait"].set(str(rules.wait))
        for k in ("login", "recover", "others", "signal", "uu"):
            setattr(self, k, getattr(rules, k))

    def read_form(self):
        if self.fields["ssid"].get():
            self.navigate(2)
            raise ValueError("请点击“添加网络”或清空尚未添加的 Wi-Fi 名称。")
        seconds = self.fields["wait"].get().strip()
        if not seconds.isdecimal() or len(seconds) > 3 or not 30 <= int(seconds) <= 300:
            self.navigate(1)
            raise ValueError("认证等待时间应为 30 至 300 秒")
        return Rules(tuple(self.backups), int(seconds), self.login, self.recover,
                     self.signal, self.others, self.uu)

    def poll(self):
        try:
            self.active = bool(self.app.read_json(self.app.PROFILE).get("enabled"))
            self.row, self.remote = self.app.live_status(), self.app.remote_status()
            if self.mode == "system" and time.monotonic() - self.last_theme_check > 30:
                self.dark = system_dark()
                self.last_theme_check = time.monotonic()
            if self.root.winfo_viewable() and self.page == 0 and self.active:
                self.meter.sample(self.row.get("device"), self.row.get("ssid"))
            else:
                self.meter.reset()
            if self.root.winfo_viewable() and not self.dragging:
                self.render()
        except (OSError, ValueError, AttributeError, TypeError):
            self.note = "状态暂时不可用，正在等待后台更新。"
            self.row = self.remote = {}
            self.meter.reset()
            self.render()
        finally:
            self.root.after(2000, self.poll)

    def act(self, fn):
        try:
            fn()
        except (ValueError, Unavailable) as exc:
            self.note = str(exc)
        except (OSError, TypeError, KeyError):
            self.note = "无法读取或保存配置，请检查应用目录和权限。"
        self.render()

    def changed(self):
        self.dirty = True
        self.note = "设置已修改，点击“保存并启动”后生效。"

    def toggle(self, key):
        setattr(self, key, not getattr(self, key))
        if key == "share_names":
            self.note = "下次导出会包含备用名称。" if self.share_names else "导出时将省略私人网络名称。"
        elif key != "folded":
            self.changed()

    def navigate(self, page):
        self.page = page
        self.focus_index = -1
        self.canvas.focus_set()
        if page != 0:
            self.meter.reset()
        self.render()

    def add(self):
        name = self.fields["ssid"].get()
        Rules(tuple(self.backups + [name]))
        self.backups.append(name)
        self.selected = len(self.backups)-1
        self.offset = max(0, self.selected-3)
        self.fields["ssid"].set("")
        self.changed()

    def move(self, delta):
        a = self.selected
        if not 0 <= a < len(self.backups):
            return
        if delta == 0:
            self.backups.pop(a)
            self.selected = min(a, len(self.backups)-1)
        elif not self.signal and 0 <= a + delta < len(self.backups):
            self.backups.insert(a+delta, self.backups.pop(a))
            self.selected += delta
        self.offset = max(0, min(self.selected, max(self.offset, self.selected-3), len(self.backups)-4))
        self.changed()

    def scroll(self, delta):
        if self.page == 2:
            self.offset = max(0, min(self.offset+delta, len(self.backups)-4))
            self.render()

    def apply(self):
        rules = self.read_form()
        if rules.uu and not discover():
            self.navigate(3)
            raise ValueError("未识别到本机 UU 客户端，请先关闭 UU 自启或检查安装。")
        try:
            self.app.apply_profile(rules, self.fields["user"].get(), self.fields["password"].get(), self.startup)
        except Unavailable:
            self.navigate(1)
            raise
        self.fields["user"].set("")
        self.fields["password"].set("")
        self.active = self.loaded = True
        self.dirty = False
        self.row, self.remote = {}, {}
        self.note = "已保存并请求启动监控。关闭设置窗口后，后台仍会运行。"
        self.navigate(3 if self.page == 3 else 0)

    def power(self):
        if not self.active:
            self.apply()
            return
        self.app.save(self.app.current_rules(), False)
        self.active = False
        self.row, self.remote = {}, {}
        self.meter.reset()
        self.note = "已请求停止监控。Wi-Fi 和现有 UU 进程均保留。"

    def pause(self):
        pause = self.app.paused_until() <= time.time()
        self.app.pause_uu(pause)
        self.remote = self.app.remote_status()
        self.note = "已暂停 UU 自动恢复一小时。" if pause else "已恢复 UU 检查。"

    def forget(self):
        if messagebox.askyesno("清除凭据", "停止监控并删除已保存的校园网账号和密码？", parent=self.root):
            self.app.forget()
            self.active = self.uu = False
            self.fields["user"].set("")
            self.fields["password"].set("")
            self.note = "已请求停止监控并删除本机校园凭据。"

    def share(self):
        payload = self.read_form().share(self.share_names)
        filename = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json",
                                                initialfile="WUT-Link.json", filetypes=[("JSON", "*.json")])
        if not filename:
            return
        path = Path(filename).resolve()
        if path.is_relative_to(self.app.ROOT.resolve()) or path.suffix.lower() != ".json":
            raise ValueError("请选择本机配置目录之外的 JSON 文件。")
        self.app.write_json(path, payload)
        self.share_names = False
        self.note = "已导出网络规则，未包含账号、密码或 UU 设置。"

    def import_rules(self):
        filename = filedialog.askopenfilename(parent=self.root, filetypes=[("JSON", "*.json")])
        if not filename:
            return
        path = Path(filename)
        if path.stat().st_size > 131072:
            raise ValueError("配置文件过大。")
        try:
            new = Rules.imported(json.loads(path.read_text(encoding="utf-8-sig")))
        except (ValueError, TypeError, RecursionError):
            raise ValueError("请选择使用 WHUT-WLAN 的 WUT Link v1 网络配置。") from None
        old_uu = self.uu
        self.load_rules(new)
        self.uu = old_uu
        self.dirty = True
        self.selected, self.offset = -1, 0
        self.share_names = False
        self.fields["ssid"].set("")
        self.note = "已导入草稿，默认只观察。请检查备用规则并保存。"
        self.navigate(2)

    def appearance(self, mode):
        self.mode = mode
        self.dark = system_dark() if mode == "system" else mode == "dark"
        self.app.save_preferences(self.mode, self.level)

    def resize(self, event):
        if self.pending:
            self.root.after_cancel(self.pending)
        self.pending = self.root.after(55, self.render)

    def pointer(self, e):
        return ((e.x-self.left)/self.k, (e.y-self.top)/self.k)

    def hit(self, e):
        if not self.actions:
            return -1
        px, py = self.pointer(e)
        return next((i for i, (x, y, w, h, fn) in enumerate(self.actions)
                     if x <= px <= x+w and y <= py <= y+h), -1)

    def hover(self, e):
        i = self.hit(e)
        self.canvas.configure(cursor="hand2" if i >= 0 else "")
        self.canvas.delete("hover")
        if i >= 0:
            self.highlight(i, "hover")

    def highlight(self, index, tag):
        x, y, w, h, action = self.actions[index]
        self.box(x, y, w, h, "", min(13, h/2), self.accent, tag)

    def press(self, e):
        index = self.hit(e)
        self.focus_index = -1
        self.canvas.focus_set()
        if index < 0:
            return
        fn = self.actions[index][4]
        if fn == self.slider:
            self.dragging = True
            self.drag(e)
        else:
            self.act(fn)

    def drag(self, e):
        if self.dragging:
            x, _ = self.pointer(e)
            self.level = round(max(0, min(100, (x-self.sx)/self.sw*100)))
            self.render()

    def release(self, event):
        if self.dragging:
            self.dragging = False
            self.act(lambda: self.app.save_preferences(self.mode, self.level))

    def slider(self):
        self.level = (self.level+10) % 110
        self.level = min(100, self.level)
        self.app.save_preferences(self.mode, self.level)

    def traverse(self, step):
        count = len(self.actions)
        n = self.focus_index + step
        fields = (["user", "password", "wait"] if self.page == 1 else ["ssid"] if self.page == 2 else [])
        if n >= count and fields:
            self.controls[fields[0]].focus_set()
            self.focus_index = -1
        elif count:
            self.focus_index = n % count
            self.canvas.delete("focus")
            self.highlight(self.focus_index, "focus")
        return "break"

    def activate(self, e):
        if 0 <= self.focus_index < len(self.actions):
            self.act(self.actions[self.focus_index][4])
        return "break"

    # Canvas coordinates are in logical pixels, scaled once for small displays.
    def pt(self, x, y):
        return round(self.left + x*self.k), round(self.top + y*self.k)

    def box(self, x, y, w, h, color, r=13, border="", tag="shape"):
        pts = [(x+r,y), (x+w-r,y), (x+w,y), (x+w,y+r), (x+w,y+h-r), (x+w,y+h),
               (x+w-r,y+h), (x+r,y+h), (x,y+h), (x,y+h-r), (x,y+r), (x,y)]
        self.canvas.create_polygon([p for pair in pts for p in self.pt(*pair)], smooth=True,
                                   fill=color, outline=border, tags=tag, width=max(1, self.k))

    def dot(self, x, y, r, color, border="", width=1):
        self.canvas.create_oval(*self.pt(x-r,y-r), *self.pt(x+r,y+r), fill=color,
                                outline=border, width=width*self.k)

    def line(self, *coords, color=None, thickness=1, soft=False):
        values = [v for i in range(0, len(coords), 2) for v in self.pt(*coords[i:i+2])]
        self.canvas.create_line(*values, fill=color or self.edge, smooth=soft, capstyle=tk.ROUND,
                                joinstyle=tk.ROUND, width=max(1, thickness*self.k))

    def font(self, size, bold=False):
        key = round(size*self.k), bold
        if key not in self.fonts:
            self.fonts[key] = font.Font(self.root, family=self.face, size=-max(10,key[0]),
                                        weight="bold" if bold else "normal")
        return self.fonts[key]

    def text(self, x, y, text, size=15, color=None, bold=False, anchor="w", width=None, wrap=False):
        f = self.font(size, bold)
        value = str(text)
        if width and not wrap:
            value = value.replace("\n", " ")
            if f.measure(value) > width*self.k:
                value = value[:120]
                while value and f.measure(value+"…") > width*self.k:
                    value = value[:-1]
                value += "…"
        self.canvas.create_text(*self.pt(x,y), text=value, fill=color or self.ink, font=f,
                                anchor=anchor, width=round(width*self.k) if width and wrap else 0)

    def register(self, x, y, w, h, action):
        self.actions.append((x, y, w, h, action))

    def button(self, x, y, w, title, fn, primary=False, enabled=True, danger=False, h=38):
        fill = self.primary if primary else self.fill
        self.box(x, y, w, h, fill, 12, "" if primary else self.edge)
        color = ("#ff879d" if self.dark else "#b62949") if danger else ("white" if primary else self.ink)
        self.text(x+w/2, y+h/2, title, 14, color if enabled else self.dim, primary, "center", w-9)
        if enabled:
            self.register(x, y, w, h, fn)

    def toggle_row(self, x, y, w, label, key):
        on = getattr(self, key)
        self.text(x, y+18, label, 15, bold=True, width=w-52)
        self.box(x+w-43, y+6, 43, 24, self.primary if on else self.dim, 12)
        self.dot(x+w-(12 if on else 31), y+18, 9, "#ffffff")
        self.register(x-4, y, w+8, 36, lambda: self.toggle(key))

    def segment(self, x, y, w, options, selected, fn):
        self.box(x, y, w, 40, self.track, 13)
        span = (w-6)/len(options)
        for i, (code, label) in enumerate(options):
            left = x+3+i*span
            if code == selected:
                self.box(left, y+3, span, 34, self.fill, 11)
            self.text(left+span/2, y+20, label, 14,
                      self.accent if code == selected else self.muted, code == selected, "center")
            self.register(left, y, span, 40, lambda v=code: fn(v))

    def entry(self, x, y, w, key):
        self.box(x, y, w, 44, self.input_bg, 13, self.edge)
        widget = self.controls[key]
        widget.configure(font=self.font(15), bg=self.input_bg, fg=self.ink,
                         insertbackground=self.ink, selectbackground=self.primary, selectforeground="white")
        a, b = self.pt(x+11, y+5)
        widget.place(x=a, y=b, width=round((w-22)*self.k), height=round(34*self.k))
        self.visible_fields.add(key)

    def icon(self, x, y, n, c):
        def stroke(*vals):
            self.line(*[value + (y if i%2 else x) for i, value in enumerate(vals)], color=c, thickness=2)
        if n == 0:
            for a in (-10, 2):
                for b in (-10, 2):
                    self.box(x+a, y+b, 8, 8, "", 2, c)
        elif n == 1:
            stroke(-11,-3,0,-9,11,-3,0,2,-11,-3)
            stroke(-7,0,-7,5,0,8,7,5,7,0)
            stroke(11,-3,11,4)
        elif n == 2:
            for radius in (6, 12, 18):
                self.canvas.create_arc(*self.pt(x-radius,y+9-radius), *self.pt(x+radius,y+9+radius),
                                       start=49, extent=82, style="arc", outline=c, width=max(1,2*self.k))
            self.dot(x, y+9, 1.5, c)
        elif n == 3:
            self.box(x-11, y-9, 22, 15, "", 3, c)
            stroke(0,6,0,10)
            stroke(-5,10,5,10)
            stroke(-4,-2,-1,1,4,-4)
        elif n == 4:
            for yy, xx in ((-7,-4), (0,5), (7,-3)):
                stroke(-10,yy,10,yy)
                self.dot(x+xx,y+yy,3,c)
        elif n == 5:
            stroke(0,-8,0,8)
            stroke(-6,2,0,8,6,2)
        elif n == 6:
            stroke(0,8,0,-8)
            stroke(-6,-2,0,-8,6,-2)
        else:
            stroke(-7,-7,0,-10,7,-7,7,2,0,10,-7,2,-7,-7)
            stroke(-3,-1,-1,2,4,-3)

    def section(self, x, y, label, glyph, color=None):
        color = color or self.accent
        self.box(x, y, 38, 38, tint(self.fill, color, .14), 14)
        self.icon(x+19,y+19,glyph,color)
        self.text(x+51,y+19,label,18,bold=True)

    def panels(self):
        x = self.start
        parts = [(17,16, self.rail,688,26,"rail"),(x,638,852,66,22,"bar")]
        if self.page == 0:
            parts.extend([(x,78,425,206,23,"hero"), (x+439,78,199,206,23,"card"),
                          (x+652,78,200,206,23,"card"), (x,298,425,68,20,"card"),
                          (x+439,298,199,68,20,"card"), (x+652,298,200,68,20,"card"),
                          (x,380,425,238,23,"card"), (x+439,380,413,238,23,"card")])
        else:
            rows = {1: [(78,340),(432,150)], 2: [(78,356),(448,165)],
                    3: [(78,149),(241,178),(433,158)], 4: [(78,154),(246,148),(408,196)]}
            parts.extend((x, y, 852, h, 23, "card") for y, h in rows[self.page])
        return parts

    def render(self):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if w < 400 or h < 320:
            return
        self.pending = None
        mini = self.folded or w < 945
        logical = 982 if mini else 1100
        self.rail = 76 if mini else 194
        self.start = 34+self.rail
        self.k = min(w/logical, h/720)
        self.left, self.top = (w-logical*self.k)/2, (h-720*self.k)/2
        self.actions, self.visible_fields = [], set()
        self.ink, self.muted, self.accent, self.teal, self.violet, self.fill, self.input_bg, self.edge, self.dim, self.track = (
            ("#f2f6ff","#bfceea","#8fbdff","#64e2c0","#c2acff","#263965","#112044","#415586","#7387a5","#14254c")
            if self.dark else
            ("#14244a","#475c80","#245ee8","#047c6b","#7241d9","#f4f8ff","#f8faff","#c4d6ef","#879ab9","#dae5f8"))
        self.primary = "#335eea" if self.dark else "#2864ed"
        key = w, h, mini, self.page, self.dark, self.level
        if key != self.cache_key:
            parts = [(*self.pt(x,y),round(p*self.k),round(q*self.k),round(r*self.k),kind)
                     for x,y,p,q,r,kind in self.panels()]
            self.paper = ImageTk.PhotoImage(backdrop(w,h,self.dark,self.level,parts))
            self.emblem = ImageTk.PhotoImage(sail(round(44*self.k)))
            self.cache_key = key
        self.canvas.delete("all")
        self.canvas.create_image(0,0, anchor="nw", image=self.paper)
        self.chrome(mini, w)
        (self.home, self.campus, self.networks, self.remote_page, self.settings)[self.page]()
        for name, widget in self.controls.items():
            if name not in self.visible_fields:
                widget.place_forget()
        if 0 <= self.focus_index < len(self.actions):
            self.highlight(self.focus_index, "focus")

    def chrome(self, mini, width):
        x, end = self.start, self.start+852
        self.canvas.create_image(*self.pt(55 if mini else 63,57), image=self.emblem)
        if not mini:
            self.text(94,45,"WUT Link",21,bold=True)
            self.text(95,70,"武理校园网助手",12,self.muted)
            self.dot(47,582,4,self.teal if self.row else self.dim)
            state = "监控运行中" if self.row else "等待后台" if self.active else "监控未启动"
            self.text(60,582,state,13,bold=True)
            self.text(42,607,"WUT Link   ·   "+VERSION,12,self.muted)
        self.line(34,631, self.rail,631)
        for i, label in enumerate(PAGES):
            top = 107 + i*55 if i < 4 else 642
            color = "white" if i == self.page else self.muted
            if i == self.page:
                self.box(27, top, self.rail-20, 47, self.primary, 16)
            self.icon(55, top+23, i, color)
            if not mini:
                self.text(80,top+23,label,15,color, i == self.page)
            self.register(27, top, self.rail-20, 47, lambda n=i: self.navigate(n))
        if width >= 945:
            self.box(x+5,34,21,17,"",3,self.ink)
            self.line(x+13,34,x+13,51,color=self.ink)
            self.register(x,24,34,38,lambda:self.toggle("folded"))
        self.text(x+43,42,PAGES[self.page],24,bold=True)
        self.text(x+201,45,SUBS[self.page],14,self.muted)
        self.button(end-108,23,108,"切换浅色" if self.dark else "切换深色",
                    lambda:self.appearance("light" if self.dark else "dark"))
        self.icon(x+30,671,7,self.accent)
        self.text(x+54,671,self.note,13,self.muted,width=606,wrap=True)
        self.button(end-160,650,146,"保存并启动",self.apply,True,h=42)

    def rate(self, x, title, values, color, icon):
        self.box(x+17,96,34,34,tint(self.fill,color,.15),13)
        self.icon(x+34,113,icon,color)
        self.text(x+63,113,title,15,bold=True)
        label, unit = format_rate(values[-1] if values else None)
        self.text(x+18,161,label,30,bold=True)
        self.text(x+25+self.font(30,True).measure(label)/self.k,166,unit,14,self.muted)
        peak = "峰值   "+" ".join(format_rate(max(values))) if values else ("等待采样" if self.active else "未启用监控")
        self.text(x+19,191,peak,12,self.muted)
        self.line(x+16,263,x+182,263)
        if not values:
            return
        amplitude = max(1,max(values))
        points = [(x+182-(len(values)-1-i)*166/29, 260-46*v/amplitude) for i,v in enumerate(values)]
        if len(points)>1:
            self.canvas.create_polygon(*[p for point in [(points[0][0],263),*points,(x+182,263)]
                                         for p in self.pt(*point)], fill=tint(self.fill,color,.14))
            self.line(*[p for point in points for p in point], color=color, thickness=2.4, soft=True)
        self.dot(*points[-1],4,color,"white",1.5)

    def choose_mode(self, value):
        self.recover = value
        self.changed()

    def home(self):
        x = self.start
        r = self.row
        live = bool(r)
        online = r.get("online")
        label = ("监控未启动" if not self.active else "已联网" if online else
                 "等待校园认证" if online is False and r.get("ssid")==CAMPUS and self.login and self.recover
                 else "网络不可用" if online is False else "等待检测")
        self.box(x+22,103,132,30,"#164c9f",15,"#8bbbff")
        self.dot(x+38,118,5,"#4ce2b7" if online else "#ffbc6a")
        self.text(x+51,118,label,13,"white",True)
        self.icon(x+35,165,2,"white")
        self.text(x+54,165,"当前 Wi-Fi",14,"white")
        self.text(x+23,201,r.get("ssid") or ("等待连接" if self.active else "尚未接管"),29,"white",True,width=265)
        self.icon(x+34,245,7,"white")
        self.text(x+54,245,(r.get("scope","—")+"   ·   "+
                            ("工作网络" if r.get("work") else "普通网络" if live and r.get("ssid") else "—")),14,"white")
        for radius, color in ((47,"#97b6ff"),(41,"#6f9bf6"),(34,"#e1f4ff")):
            self.dot(x+357,171,radius,color,"#d3ecff")
        self.canvas.create_arc(*self.pt(x+344,158),*self.pt(x+370,184),
                               start=131, extent=278, style="arc", outline="#245ad7", width=3*self.k)
        self.line(x+357,154,x+357,171,color="#245ad7",thickness=3)
        self.text(x+357,237,"停止监控" if self.active else "启动监控",13,"white",anchor="center")
        self.register(x+307,119,100,132,self.power)
        self.rate(x+439,"下载速度",self.meter.down,self.accent,5)
        self.rate(x+652,"上传速度",self.meter.up,self.violet,6)
        self.text(x+24,332,"监控模式",15,bold=True)
        self.segment(x+125,312,283,[(True,"自动恢复"),(False,"只观察")],self.recover,self.choose_mode)
        self.toggle_row(x+457,314,163,"自动认证","login")
        self.toggle_row(x+670,314,163,"UU 自启","uu")
        self.text(x+22,410,"连接详情",18,bold=True)
        now = time.strftime("%H:%M:%S",time.localtime(r["updated"])) if r.get("updated") else "—"
        mode = "只观察" if r.get("observe") else "自动恢复"
        for i,(name,value) in enumerate([
            ("互联网访问",{True:"可上网", False:"暂不可用", None:"未确认"}[online]),
            ("当前模式",mode if "observe" in r else "等待更新" if self.active else "已停止"),
            ("最近检测",now)]):
            y = 448+i*37
            self.dot(x+28,y,4,self.teal if online and i==0 else self.accent)
            self.text(x+44,y,name,14,self.muted)
            self.text(x+402,y,value,15,self.teal if i==0 and online else self.ink,True,"e")
        self.line(x+23,548,x+402,548)
        self.text(x+22,578,r.get("message") or ("等待监控进程更新状态。" if self.active else "确认设置后，点击“保存并启动”。"),
                  13,self.muted,width=380,wrap=True)
        self.text(x+461,410,"快捷管理",18,bold=True)
        remote_label = LABELS.get(self.remote.get("state"), "未启用" if not self.uu else "等待检查")
        for i,(value,color) in enumerate([(CAMPUS,self.accent),(f"{len(self.backups)} 个网络",self.teal),
                                           (remote_label,self.violet)]):
            y = 456+i*56
            self.box(x+462,y-17,34,34,tint(self.fill,color,.15),12)
            self.icon(x+479,y,i+1,color)
            self.text(x+508,y,PAGES[i+1])
            self.text(x+799,y,value,14,self.muted,anchor="e")
            self.line(x+818,y-5,x+823,y,x+818,y+5,color=self.muted,thickness=2)
            self.register(x+455,y-23,380,46,lambda n=i+1:self.navigate(n))

    def campus(self):
        x = self.start+24
        self.section(x,99,"武汉理工大学",1)
        self.box(x+684,103,120,30,tint(self.fill,self.teal,.15))
        self.text(x+744,118,"校园内网",14,self.teal,True,"center")
        self.line(x,155,x+804,155)
        self.text(x,188,"校园 Wi-Fi",15,self.muted)
        self.text(x+135,188,CAMPUS,17,bold=True)
        self.toggle_row(x,211,804,"在武理门户自动填写账号并登录","login")
        self.text(x,273,"校园网账号")
        self.text(x+411,273,"密码")
        self.entry(x,292,392,"user")
        self.entry(x+411,292,393,"password")
        self.icon(x+12,366,7,self.teal)
        self.text(x+38,365,"首次启用需填写本人账号和密码。两项均留空可沿用本机保存的凭据。",14,self.muted)
        self.text(x+38,391,"校园门户可能使用 HTTP，请仅在可信网络上启用自动认证。",13,self.muted)
        self.section(x,451,"认证等待时间",4,self.violet)
        self.text(x,516,"超时后尝试已保存的备用网络",16,bold=True)
        self.text(x,549,"可设为 30 至 300 秒。只观察模式不会主动认证或换网。",14,self.muted)
        self.entry(x+660,501,103,"wait")
        self.text(x+778,524,"秒")

    def networks(self):
        x = self.start+24
        self.section(x,94,"备用网络列表",2,self.teal)
        self.text(x+804,113,"同一路由器的两个频段可分别添加，都归为外网。",14,self.muted,anchor="e")
        self.entry(x,148,670,"ssid")
        self.button(x+684,148,120,"添加网络",self.add,True,h=44)
        self.box(x,207,804,158,self.input_bg,14,self.edge)
        if not self.backups:
            self.text(x+402,285,"先在系统中保存 Wi-Fi，再在上方输入完整名称。",15,self.muted,anchor="center")
        for n in range(self.offset, min(len(self.backups), self.offset+4)):
            y = 230+(n-self.offset)*37
            if self.selected == n:
                self.box(x+5,y-18,794,36,tint(self.fill,self.accent,.2),10)
            self.icon(x+26,y,2,self.accent)
            self.text(x+51,y,self.backups[n],15,bold=True,width=640)
            self.text(x+777,y,"外网",13,self.muted,anchor="e")
            self.register(x+6,y-17,790,34,lambda i=n:setattr(self,"selected",i))
        active = 0 <= self.selected < len(self.backups)
        self.button(x,379,85,"上移",lambda:self.move(-1),enabled=active and self.selected>0 and not self.signal)
        self.button(x+96,379,85,"下移",lambda:self.move(1),enabled=active and self.selected+1<len(self.backups) and not self.signal)
        self.button(x+718,379,86,"移除",lambda:self.move(0),danger=True,enabled=active)
        if len(self.backups)>4:
            self.button(x+220,379,88,"上一页",lambda:self.scroll(-4),enabled=self.offset>0)
            self.text(x+413,398,f"{self.offset+1} – {self.offset+4}  /  {len(self.backups)}",14,self.muted,anchor="center")
            self.button(x+521,379,88,"下一页",lambda:self.scroll(4),enabled=self.offset+4<len(self.backups))
        self.section(x,465,"切换优先级",4)
        self.toggle_row(x,514,804,"优先连接信号最强的备用 Wi-Fi，忽略列表顺序","signal")
        self.toggle_row(x,556,804,"列表用尽后，继续尝试附近其他已保存的网络","others")

    def detect(self):
        try:
            path = discover()
        except (ValueError, OSError):
            path = None
        self.detected = str(path) if path else "未识别到受支持的安装项"

    def remote_page(self):
        x = self.start+24
        state = self.remote.get("state", "off")
        self.section(x,98,"UU 远程客户端",3,self.violet)
        color = self.teal if state == "running" else self.muted
        self.box(x+229,102,145,30,tint(self.fill,color,.14))
        self.text(x+301,117,LABELS.get(state,"等待检查"),14,color,True,"center")
        self.button(x+669,99,135,"立即恢复" if state=="paused" else "暂停 1 小时",self.pause,
                    enabled=state not in ("off","idle"))
        self.text(x,166,REMOTE_NOTES.get(state,"等待后台确认客户端状态。"),15,width=800)
        self.text(x,199,f"本次监控已尝试启动 {self.remote.get('attempts',0)} 次。保持客户端登录且已授权，才能远程访问。",
                  14,self.muted)
        self.section(x,259,"自动启动与恢复",7)
        self.toggle_row(x,307,804,"监控期间检测 UU 远程，连续两次确认退出后尝试启动","uu")
        self.toggle_row(x,343,804,"当前用户登录桌面后启动监控","startup")
        self.text(x,394,"每 10 秒检查一次，重试至少间隔 60 秒。主动退出前可暂停一小时。",14,self.muted)
        self.section(x,449,"本机安装项",4,self.teal)
        self.button(x+655,450,149,"重新识别",self.detect)
        if not hasattr(self,"detected"):
            self.detect()
        self.text(x,518,self.detected,16,bold=True,width=795)
        msg = ("只识别系统应用目录中的 UURemote.app，启动前检查应用标识与签名。" if self.app.MAC else
               "仅兼容可识别的系统级原生桌面安装项。无桌面会话、Wine 和未识别的客户端不自动启动。")
        self.text(x,558,msg,14,self.muted,width=796,wrap=True)

    def settings(self):
        x = self.start+24
        self.section(x,99,"液态玻璃",4,self.violet)
        self.segment(x+464,98,340,[("light","浅色"),("dark","深色"),("system","跟随系统")],
                     self.mode,self.appearance)
        self.text(x,166,"玻璃通透度")
        self.sx, self.sw = x+122, 610
        value = self.sx+self.level*self.sw/100
        self.line(self.sx,166,self.sx+self.sw,166,color=self.track,thickness=6)
        self.line(self.sx,166,value,166,color=self.primary,thickness=6)
        self.dot(value,166,9,"white",self.primary,3)
        self.register(self.sx-9,149,self.sw+18,34,self.slider)
        self.text(x+804,166,f"{self.level}%",15,self.accent,True,"e")
        self.text(x,203,"外观立即保存。向左滑动，让文字背景更实。",14,self.muted)
        self.section(x,263,"后台监控",7)
        self.toggle_row(x,307,804,"当前用户登录桌面后启动监控","startup")
        self.toggle_row(x,347,804,"允许自动认证和切换网络，关闭后只观察","recover")
        self.section(x,425,"配置与凭据",1,self.teal)
        self.toggle_row(x,470,804,"导出配置时包含私人 Wi-Fi 名称","share_names")
        self.text(x,521,"配置不含账号、密码或 UU 自启选项。导入后请检查网络规则，再保存并启动。",14,self.muted)
        self.button(x,548,132,"导入配置…",self.import_rules)
        self.button(x+144,548,132,"导出配置…",self.share)
        self.button(x+662,548,142,"删除凭据…",self.forget,danger=True)
