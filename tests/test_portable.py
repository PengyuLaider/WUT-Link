from pathlib import Path
from unittest import TestCase, mock
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portable"))
import portal
import platforms_wifi as system
from recovery import Rules, Monitor, CAMPUS
import wut_link as app

PORTAL = "http://172.30.21.100/tpl/whut/login.html?acip=fixture&ip=fixture"
HOME = "Home:5G"


class Fixture:
    name = CAMPUS
    t = clicks = 0
    works = success = False
    redirect = 0

    def __init__(self, observe=False, backups=(HOME, "Home-2G")):
        self.attempts = []
        self.nearby = {name: name for name in (CAMPUS, HOME, "Home-2G", "Other")}
        self.monitor = Monitor(Rules(backups, 30, True, not observe), self, lambda d: self.works,
                               self.login, lambda: self.t)

    def current(self):
        return "wlan0", self.name

    def login(self, device, ok):
        assert ok() and self.name == CAMPUS
        if self.t < self.redirect:
            return ""
        self.clicks += 1
        self.works = self.success
        return "submitted"

    def available(self, device):
        return self.nearby

    def connect(self, device, target):
        self.name = target
        self.attempts.append(target)
        return True

    def at(self, *times):
        for t in times:
            self.t = t
            result = self.monitor.tick()
        return result


class RemoteTests(TestCase):
    def test_device_evicted_then_delayed_redirect(self):
        wifi = Fixture()
        wifi.works = wifi.success = True
        self.assertTrue(wifi.at(0)["online"])
        wifi.works, wifi.redirect = False, 40
        self.assertFalse(wifi.at(8, 16, 24, 32)["online"])
        self.assertFalse(wifi.at(40)["online"])
        self.assertTrue(wifi.at(48)["online"])
        self.assertEqual((wifi.clicks, wifi.attempts), (1, []))

    def test_loss_and_second_eviction_cooldown(self):
        wifi = Fixture()
        wifi.success = True
        wifi.at(0, 8, 16, 24)
        wifi.works = False
        wifi.at(32, 40, 48, 56)
        self.assertEqual(wifi.clicks, 1)

    def test_rejection_does_not_repeat_or_leave_campus(self):
        wifi = Fixture(backups=())
        result = wifi.at(*range(0, 620, 8))
        self.assertEqual((result["scope"], result["online"], result["work"]), ("校园内网", False, True))
        self.assertEqual((wifi.clicks, wifi.attempts), (1, []))

    def test_fallback_order_and_no_unlisted_network(self):
        wifi = Fixture()
        wifi.at(0, 8, 16, 40)
        self.assertEqual(wifi.attempts, [])
        wifi.at(48, 56, 64, 72, 80, 88, 96)
        self.assertEqual(wifi.attempts, [HOME, "Home-2G"])
        self.assertEqual(wifi.clicks, 1)

    def test_backup_dropped(self):
        wifi = Fixture()
        wifi.name, wifi.works = HOME, True
        self.assertEqual(wifi.at(0)["scope"], "外网")
        wifi.name = ""
        wifi.at(8, 12)
        self.assertFalse(wifi.attempts)
        wifi.at(14)
        self.assertEqual(wifi.attempts, [CAMPUS])

    def test_observation(self):
        wifi = Fixture(observe=True)
        wifi.at(0, 8, 16, 56, 150)
        self.assertEqual((wifi.clicks, wifi.attempts), (0, []))

    def test_manual_change(self):
        wifi = Fixture()
        wifi.name = "WHUT-WLAN-Guest"
        self.assertFalse(wifi.at(0, 8, 16, 300)["work"])
        self.assertEqual((wifi.clicks, wifi.attempts), (0, []))

    def test_no_change_when_scan_interrupted(self):
        wifi = Fixture()
        wifi.name = HOME
        def switch(device):
            wifi.name = "Other"
            return wifi.nearby
        wifi.available = switch
        wifi.at(0, 8, 16)
        self.assertFalse(wifi.attempts)

    def test_no_actions_after_stop(self):
        wifi = Fixture()
        wifi.monitor.active = lambda: False
        wifi.at(0, 8, 16, 90)
        self.assertEqual((wifi.clicks, wifi.attempts), (0, []))


class AdapterTests(TestCase):
    def test_linux_profile_not_title(self):
        wifi = system.LinuxWifi()
        wifi.nm = mock.Mock(side_effect=["wlan0:wifi:connected", "uid", HOME, "*:" + HOME,
                                         "67:" + HOME, "uid:802-11-wireless", HOME, ""])
        self.assertEqual(wifi.current(), ("wlan0", HOME))
        self.assertEqual(wifi.available("wlan0"), {HOME: "uid"})
        self.assertTrue(wifi.connect("wlan0", "uid"))
        wifi.nm.assert_called_with("connection", "up", "uuid", "uid", "ifname", "wlan0")

    def test_mismatch_blocks_actions(self):
        wifi = system.LinuxWifi()
        wifi.nm = mock.Mock(side_effect=["wlan0:wifi:connected", "id", CAMPUS, "*:" + HOME])
        with self.assertRaises(system.Unavailable):
            wifi.current()

    def test_mac_only_saved_and_visible(self):
        wifi = system.MacWifi()
        interface = mock.Mock()
        interface.interfaceName.return_value = "en0"
        interface.ssid.return_value = HOME
        wifi.interface = lambda: interface
        self.assertEqual(wifi.current(), ("en0", HOME))
        network = mock.Mock()
        network.ssid.return_value = CAMPUS
        network.rssiValue.return_value = -63
        interface.scanForNetworksWithName_error_.return_value = ([network], None)
        with mock.patch.object(system, "run", return_value="Networks:\n\tWHUT-WLAN\n\tOther"):
            self.assertEqual(wifi.available("en0"), {CAMPUS: CAMPUS})

    def test_redirect_allowlist(self):
        self.assertTrue(portal.portal_origin(PORTAL))
        for url in ("https://example.org/", PORTAL.split("?")[0], PORTAL.replace("100/", "100:8000/"),
                    PORTAL.replace("100/", "100@evil/"), PORTAL + "#fragment", PORTAL.replace("login", "other")):
            self.assertIsNone(portal.portal_origin(url))

    def test_no_secret_read_if_network_changes(self):
        with mock.patch.object(portal, "browser") as browser:
            browser.return_value.__enter__.return_value.evaluate.return_value = True
            read = mock.Mock()
            portal.submit(PORTAL, mock.Mock(side_effect=[True, False]), read)
            read.assert_not_called()

    def test_credentials_stay_off_command_line(self):
        pair = ["offline-test", "dummy-test"]
        with mock.patch.object(system.sys, "platform", "linux"), mock.patch.object(system, "run") as run:
            system.credentials("save", pair)
            self.assertNotIn("dummy-test", repr(run.call_args.args))
            self.assertEqual(json.loads(run.call_args.kwargs["data"]), pair)

    def test_rules(self):
        self.assertFalse(Rules().backups)
        for names in [(CAMPUS,), (HOME, HOME), (" ",), ("a" * 33,)]:
            with self.assertRaises(ValueError):
                Rules(names)
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(app, "PROFILE", Path(temp) / "profile"):
            app.save(Rules((HOME,), 45, True, True))
            self.assertEqual(app.current_rules().backups, (HOME,))
            self.assertFalse({"password", "account", "credential"} & app.read_json(app.PROFILE).keys())
            app.save(app.current_rules(), False)
            self.assertFalse(app.read_json(app.PROFILE)["enabled"])

    @unittest.skipUnless(os.name == "posix", "requires Unix pipes")
    def test_isolated_pipe_transport_without_browser(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "fixture"
            file.write_text("""#!/usr/bin/env python3
import json, os
while True:
    msg = json.loads(os.read(3, 4096).rstrip(bytes([0])))
    os.write(4, json.dumps(dict(id=msg["id"], result=dict(ok=True))).encode()+bytes([0]))
    if msg['method']=='Browser.close':
        break
""")
            file.chmod(0o700)
            with mock.patch.object(portal, "browser_path", return_value=str(file)), portal.browser() as client:
                self.assertTrue(client.call("Request")["ok"])


if __name__ == "__main__":
    unittest.main()
