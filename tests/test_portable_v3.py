"""Offline regression cases for the 3.0 desktop and terminal policies."""
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "portable"))
import remote_client as uu
import wut_link as app
from recovery import CAMPUS, Rules, Monitor
from traffic import Meter, byte_counts, format_rate


class TransferTests(unittest.TestCase):
    def test_legacy_upgrade_and_default_profile(self):
        old = dict(backupSsids=["Example"], campusSsid=CAMPUS, autoLogin=True,
                   loginWaitSeconds=75, recover=True)
        obj = Rules.load(old)
        self.assertEqual(obj, Rules(("Example",), 75, True, True))
        data = json.loads((ROOT / "WHUT-default.json").read_text(encoding="utf-8-sig"))
        self.assertEqual(Rules.imported(data), Rules())
        self.assertEqual(data, Rules().share())

    def test_private_by_default_round_trip(self):
        rules = Rules(("Example",), 180, False, True, True, True, True)
        self.assertEqual(rules.share()["backupSsids"], [])
        self.assertEqual(Rules.imported(rules.share(True)), Rules(("Example",), 180, False, False, True, True))
        self.assertEqual(Rules.load(rules.public()), rules)
        for field in ("keepUuRemote", "recover", "password", "username", "enabled", "revision"):
            self.assertNotIn(field, rules.share(True))
            with self.assertRaises(ValueError):
                Rules.imported(dict(rules.share(), **{field: True}))

    def test_invalid_or_foreign_data_rejected(self):
        for extra in [dict(version=True), dict(backupSsids=[CAMPUS]), dict(backupOrder="test"),
                      dict(tryOtherSaved="yes"), dict(loginWaitSeconds=12), dict(campusSsid="Other")]:
            with self.assertRaises(ValueError):
                Rules.imported(dict(Rules().share(), **extra))

    def test_no_credential_or_startup_change_if_uu_missing(self):
        with mock.patch.object(uu, "discover", return_value=None), mock.patch.object(app, "credentials") as creds, \
                mock.patch.object(app, "autostart") as startup:
            with self.assertRaises(ValueError):
                app.apply_profile(Rules(uu=True), "example", "fixture", True)
            creds.assert_not_called()
            startup.assert_not_called()


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.attached = CAMPUS
        self.time = 0
        self.strength = {"Other": 99, "Fallback": 10, "One": 35, "Two": 83}
        self.attempts = []

    def available(self, device):
        return {name: name for name in self.strength}

    def current(self):
        return "wlan0", self.attached

    def connect(self, device, name):
        self.attached = name
        self.attempts.append(name)
        return True

    def advance(self, count):
        for _ in range(count):
            result = self.monitor.tick()
            self.time += 10
        return result

    def policy(self, **kw):
        self.monitor = Monitor(Rules(("One", "Two"), 30, False, True, **kw), self, lambda dev: False,
                               lambda *a: self.fail("Unexpected portal action"), lambda: self.time)

    def test_honors_order_and_scope(self):
        self.policy()
        self.assertEqual(self.advance(1)["scope"], "校园内网")
        row = self.advance(6)
        self.assertEqual((row["ssid"], row["scope"], row["device"], row["work"]), ("One", "外网", "wlan0", True))
        self.advance(6)
        self.assertEqual(self.attempts, ["One", "Two"])

    def test_other_saved_only_after_preferred_and_manual_wifi_protected(self):
        self.policy(signal=True, others=True)
        row = self.advance(13)
        self.assertEqual(self.attempts, ["Two", "One", "Other"])
        self.assertFalse(row["work"])
        self.advance(2)
        self.assertEqual(self.attempts[-1], "Fallback")
        self.attached = "Manual"
        row = self.advance(30)
        self.assertIsNone(row["online"])
        self.assertEqual(len(self.attempts), 4)


class MeterTests(unittest.TestCase):
    def test_units_and_window(self):
        self.assertEqual(format_rate(2**20), ("1.00", "MB/s"))
        self.assertEqual(format_rate(None), ("—", ""))
        meter = Meter(lambda d: (t*1024, t*256), lambda: t)
        for t in range(0, 74, 2):
            meter.sample("wl0", CAMPUS)
        self.assertEqual(list(meter.down), [1024]*30)
        self.assertEqual(list(meter.up), [256]*30)
        for d, s, t in [("wl1", CAMPUS, 74), ("wl1", "Example", 76),
                        ("wl1", "Example", 90), ("wl1", "Example", 1), ("", "", 2)]:
            meter.sample(d, s)
            self.assertFalse(meter.down)
            self.assertFalse(meter.up)

    def test_unavailable_or_unsafe_device(self):
        for value in ("../test", "..", "", "/"):
            with self.assertRaises(ValueError):
                byte_counts(value)
        meter = Meter(mock.Mock(side_effect=OSError))
        meter.sample("wl0", CAMPUS)
        self.assertIsNone(meter.prev)

    def test_mac_adapter(self):
        counter = mock.Mock(bytes_recv=20, bytes_sent=13)
        psutil = mock.Mock()
        psutil.net_io_counters.return_value = {"en0": counter}
        with mock.patch.object(sys, "platform", "darwin"), mock.patch.dict(sys.modules, psutil=psutil):
            self.assertEqual(byte_counts("en0"), (20, 13))


class ClientTests(unittest.TestCase):
    def test_opt_in_pause_recheck_and_limits(self):
        actions = []
        state = "absent"
        policy = uu.ClientPolicy(lambda: now, lambda: state, lambda allowed: actions.append(now) or "starting")
        now = 0
        for enabled, paused, result in [(False, False, "off"), (True, True, "paused"),
                                         (True, False, "confirm"), (True, False, "starting")]:
            self.assertEqual(policy.tick(enabled, paused, lambda: True), result)
        for now, expected in [(10, "confirm"), (20, "cooldown"), (60, "starting"),
                              (70, "confirm"), (120, "starting"), (130, "confirm"),
                              (140, "limited"), (600, "starting")]:
            self.assertEqual(policy.tick(True, False, lambda: True), expected)
        for state in ("running", "missing", "unknown", "headless", "invalid"):
            self.assertEqual(policy.tick(True, False, lambda: True), state)
        self.assertEqual(actions, [0, 60, 120, 600])

    def test_disabled_during_check_and_inspection_error(self):
        launch = mock.Mock()
        policy = uu.ClientPolicy(inspect=mock.Mock(side_effect=["absent", "absent", OSError]), start=launch)
        for expected in ("confirm", "off", "unknown"):
            self.assertEqual(policy.tick(True, False, lambda: False), expected)
        launch.assert_not_called()

    @unittest.skipIf(sys.platform == "win32", "POSIX paths")
    def test_launcher_is_not_a_shell(self):
        sample = "[Desktop Entry]\nType=Application\nName=UU Remote\nExec="
        path = "/opt/uu/uuremote"
        self.assertEqual(uu.desktop_executable(sample + path + " %U"), Path(path))
        for command in ["sh -c " + path, path + " --other", "/opt/other", "uuremote", path + "; echo"]:
            self.assertIsNone(uu.desktop_executable(sample + command))
        self.assertIsNone(uu.desktop_executable(sample.replace("UU Remote", "Other") + path))

    def test_mac_launch_denied_if_unverified(self):
        with mock.patch.object(sys, "platform", "darwin"), mock.patch.object(uu, "discover", return_value=uu.APP), \
                mock.patch.object(uu, "desktop_session", return_value=True), \
                mock.patch.object(uu, "mac_signed", return_value=False), mock.patch.object(uu.subprocess, "run") as run:
            self.assertEqual(uu.launch(lambda: True), "invalid")
            run.assert_not_called()
