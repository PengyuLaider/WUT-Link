"""Exercise only a disposable Linux CI display and a mock desktop profile."""
from pathlib import Path
import os
import sys
import time
from types import SimpleNamespace
from unittest import mock

if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_OS") != "Linux"
        or not os.environ.get("WUT_LINK_XVFB") or not os.environ.get("DISPLAY", "").startswith(":")
        or "xvfb-run" not in os.environ.get("XAUTHORITY", "")):
    raise SystemExit("Only run on the dedicated CI Xvfb display")

import tkinter as tk
from PIL import ImageGrab
sys.path.insert(0, str(Path("build/deb/usr/lib/wut-link").resolve()))
import desktop
from recovery import CAMPUS, Rules

OUT = Path("build/screens")
OUT.mkdir(parents=True, exist_ok=True)
pages = ["overview", "campus", "backup", "remote", "settings"]
profile = Rules(("Studio-5G", "Studio", "Mobile Hotspot"), 120, True, True)
row = dict(online=True, ssid=CAMPUS, device="example0", scope="校园内网", work=True,
           observe=False, updated=12*3600+23*60+41, message="可以上网，请另行确认远程服务是否可达")
app = SimpleNamespace(PROFILE=Path(__file__), STARTUP=Path(__file__), MAC=False,
                      preferences=lambda: ("light", 55), current_rules=lambda: profile,
                      read_json=lambda p: {"enabled": True}, live_status=lambda: row,
                      remote_status=lambda: {"state": "off"}, apply_profile=mock.Mock(),
                      save_preferences=mock.Mock(), save=mock.Mock())
errors = []
root = tk.Tk()
root.withdraw()
root.report_callback_exception = lambda t, e, tb: errors.append(str(e))
root.overrideredirect(True)
with mock.patch.object(desktop, "discover", return_value=None):
    ui = desktop.Desktop(root, app)
    ui.meter.sample = lambda *a: None
    root.geometry("1100x720+0+0")
    root.deiconify()
    root.update()
    for theme in ("light", "dark"):
        ui.appearance(theme)
        for page, name in enumerate(pages):
            ui.navigate(page)
            if page == 0:
                ui.meter.down.extend(x * 2**17 for x in
                                     [8,20,12,16,29,10,15,42,40,32,52,70,38,22,16,27,25,21,35,48,55,39,16,12,38,31,44,39,57,49])
                ui.meter.up.extend(x * 2**12 for x in
                                   [2,6,4,2,7,8,15,13,20,9,7,17,15,12,9,6,3,14,18,15,16,21,8,5,7,14,10,22,13,11])
            ui.selected = 1
            ui.render()
            root.update()
            assert not errors, errors
            assert ui.visible_fields == {1: {"user", "password", "wait"}, 2: {"ssid"}}.get(page, set())
            assert len(ui.actions) >= 8
            for item in ui.canvas.find_all():
                if ui.canvas.type(item) == "text":
                    x1, y1, x2, y2 = ui.canvas.bbox(item)
                    assert min(x1, y1) >= 0 and x2 <= 1100 and y2 <= 720, (name, item)
            frame = ImageGrab.grab(bbox=(0, 0, 1100, 720), xdisplay=os.environ["DISPLAY"])
            assert frame.size == (1100, 720) and frame.getextrema()[0][1] > 200
            frame.save(OUT / ("linux-" + name + ("-dark" if ui.dark else "") + ".png"))
    root.geometry("740x516+0+0")
    root.update()
    for page in range(5):
        ui.navigate(page)
        root.update()
        assert ui.rail == 76 and ui.k > 0.70
    ui.navigate(2)
    ui.fields["ssid"].set("Test")
    ui.add()
    ui.move(-1)
    assert ui.backups[2] == "Test"
    ui.move(0)
    assert ui.read_form() == profile
    ui.navigate(1)
    assert ui.controls["password"].cget("show")
    ui.fields["wait"].set("2")
    ui.act(ui.apply)
    app.apply_profile.assert_not_called()
    ui.fields["wait"].set("90")
    ui.apply()
    app.apply_profile.assert_called_once()
    assert ui.page == 0 and ui.active
    ui.power()
    app.save.assert_called_once_with(profile, False)
    assert not errors, errors
    root.destroy()
print("PASS 5 pages, 2 themes, compact layout, form, sorting, save and pause using fixtures")
