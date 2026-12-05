"""Run the Home Manager Wi-Fi menu with fake nmcli and rofi commands."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
OPEN_SSID = "  Cafe: guest\\: "
SECURED_SSID = "Office\\: staff:"
ACTIVE_SSID = "Home: private\\"

NMCLI = '''import json, os, sys
args = sys.argv[1:]
with open(os.environ["CALLS"], "a") as log:
    print(json.dumps(args), file=log)
match args:
    case ["-t", "--escape", "no", "-f", "WIFI", "general"]:
        print(os.environ["WIFI_STATE"])
    case ["-t", "--escape", "no", "-f", "DEVICE,TYPE,STATE", "device", "status"]:
        print("eth0:ethernet:connected\\nwlan0:wifi:connected")
    case ["-t", "--escape", "no", "-f", "TYPE,NAME", "connection", "show", "--active"]:
        print("802-3-ethernet:Wired")
        print("802-11-wireless:" + os.environ["ACTIVE_SSID"])
    case ["-t", "--escape", "no", "-f", "IN-USE,SIGNAL,SECURITY,SSID",
          "device", "wifi", "list", "--rescan", "no"]:
        print(" :99:WPA2:")
        print(" :55::" + os.environ["OPEN_SSID"])
        print(" :80:WPA2 WPA3:" + os.environ["SECURED_SSID"])
        print("*:90:WPA2:" + os.environ["ACTIVE_SSID"])
    case ["connection", "show", "id", ssid]:
        sys.exit(ssid != os.environ["ACTIVE_SSID"])
'''

ROFI = '''import os, sys
args = sys.argv[1:]
if "-password" in args:
    assert args == ["-dmenu", "-password", "-p", "Password for " + os.environ["SECURED_SSID"]]
    print("pass phrase")
else:
    assert args == ["-dmenu", "-i", "-matching", "fuzzy", "-no-custom", "-format", "i", "-p", "Wi-Fi"]
    rows = sys.stdin.read().splitlines()
    if os.environ["WIFI_STATE"] == "enabled":
        assert rows == ["󰤨 Connected: " + os.environ["ACTIVE_SSID"], "󰖪 Disable Wi-Fi", "󰑓 Rescan",
                        "󰅖 Disconnect", "1     55%    " + os.environ["OPEN_SSID"],
                        "2     80%    " + os.environ["SECURED_SSID"],
                        "3  ●  90%    " + os.environ["ACTIVE_SSID"]], repr(rows)
    else:
        assert rows == ["󰖩 Enable Wi-Fi"], repr(rows)
    if not os.environ["CHOICE"]:
        sys.exit(1)
    print(rows.index(os.environ["CHOICE"]))
'''


class WifiMenuTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = subprocess.run(
            ["nix-instantiate", "--eval", "--strict", "--json", "--expr",
             '(import ./home/ilya/scripts/network-menus.nix).home.file.".local/bin/wifi-menu".text'],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=10,
        )
        cls.script = json.loads(result.stdout)

    def check_menu(self, choice, expected_actions, state="enabled"):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, program in {"nmcli": NMCLI, "rofi": ROFI, "notify-send": "pass\n"}.items():
                mock = root / name
                mock.write_text(f"#!{sys.executable}\n{program}")
                mock.chmod(0o755)
            log = root / "calls"
            result = subprocess.run(
                ["bash", "-c", self.script], capture_output=True, text=True, timeout=5,
                env=dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}', CALLS=str(log),
                         CHOICE=choice, WIFI_STATE=state, OPEN_SSID=OPEN_SSID,
                         SECURED_SSID=SECURED_SSID, ACTIVE_SSID=ACTIVE_SSID),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            calls = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual([call for call in calls if call[0] != "-t"], expected_actions)

    def test_open_and_secured_networks_keep_literal_ssids(self):
        self.check_menu("1     55%    " + OPEN_SSID, [
            ["connection", "show", "id", OPEN_SSID], ["device", "wifi", "connect", OPEN_SSID],
        ])
        self.check_menu("2     80%    " + SECURED_SSID, [
            ["connection", "show", "id", SECURED_SSID],
            ["device", "wifi", "connect", SECURED_SSID, "password", "pass phrase"],
        ])

    def test_saved_connection_precedes_password_prompt(self):
        self.check_menu("3  ●  90%    " + ACTIVE_SSID, [
            ["connection", "show", "id", ACTIVE_SSID], ["connection", "up", "id", ACTIVE_SSID],
        ])

    def test_controls_and_cancellation(self):
        for choice, expected in (
            ("󰤨 Connected: " + ACTIVE_SSID, []),
            ("󰖪 Disable Wi-Fi", [["radio", "wifi", "off"]]),
            ("󰑓 Rescan", [["device", "wifi", "rescan"]]),
            ("󰅖 Disconnect", [["device", "disconnect", "wlan0"]]),
            ("", []),
        ):
            with self.subTest(choice=choice):
                self.check_menu(choice, expected)
        self.check_menu("󰖩 Enable Wi-Fi", [["radio", "wifi", "on"]], state="disabled")


if __name__ == "__main__":
    unittest.main()
