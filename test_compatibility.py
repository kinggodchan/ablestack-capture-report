"""CaptureReport compatibility checks without connecting to a customer site."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from config import load


class MoldEndpointTest(unittest.TestCase):
    def endpoint(self, mold, cube=19090, version=None):
        site = json.loads(Path("vm.example.json").read_text(encoding="utf-8"))
        site.pop("ablestack_version", None)
        if version:
            site["ablestack_version"] = version
        for host in site["hosts"]:
            host["port"] = cube
        site["services"]["mold"] = mold
        with TemporaryDirectory() as folder:
            path = Path(folder) / "demo.json"
            path.write_text(json.dumps(site))
            targets = [t for t in load(path)[3] if t["kind"] == "mold"]
        self.assertEqual(len(targets), 12)
        self.assertTrue(all(t["url"].split("#")[0] == targets[0]["login_url"] for t in targets))
        return targets[0]["login_url"]

    def test_old_europa_config(self):
        old = "http://192.0.2.30:18080/client/"
        expected = "https://192.0.2.30:18443/client/"
        self.assertEqual(self.endpoint({"url": old, "login_url": old}), expected)
        self.assertEqual(self.endpoint({"url": old}, 19100, "Europa"), expected)

    def test_cockpit_port_only(self):
        self.assertEqual(self.endpoint({"ip": "192.0.2.30", "port": 18080}),
                         "https://192.0.2.30:18443/client/")

    def test_old_login_override(self):
        self.assertEqual(self.endpoint({"ip": "192.0.2.30", "port": 18080,
                                        "login_url": "http://192.0.2.30:18080/client/"}),
                         "https://192.0.2.30:18443/client/")

    def test_explicit_europa_always_uses_https_18443(self):
        for mold in ({"ip": "192.0.2.30", "scheme": "http", "port": 8080},
                     {"url": "https://192.0.2.30:9090/client/"},
                     {"url": "http://192.0.2.30/client/", "login_url": "http://192.0.2.30/client/"}):
            with self.subTest(mold=mold):
                self.assertEqual(self.endpoint(mold, 19091, "Europa"), "https://192.0.2.30:18443/client/")
        self.assertEqual(self.endpoint({"url": "http://[2001:db8::1]/custom/"}, version="europa"),
                         "https://[2001:db8::1]:18443/custom/")

    def test_diplo_and_custom_ports(self):
        old = "http://192.0.2.30:18080/client/"
        self.assertEqual(self.endpoint({"url": old}, 9090), old)
        self.assertEqual(self.endpoint({"url": old}, 19090, "Diplo"), old)
        for url in ("https://192.0.2.30:18080/client/", "http://192.0.2.30:8080/client/",
                    "https://192.0.2.30:12345/client/", "http://192.0.2.30:18080/custom/"):
            self.assertEqual(self.endpoint({"url": url}), url)
        self.assertEqual(self.endpoint({"ip": "192.0.2.30", "port": 18080, "scheme": "https"}),
                         "https://192.0.2.30:18080/client/")

    def test_all_europa_examples(self):
        for mode in ("hci", "vm", "standalone"):
            with self.subTest(mode=mode), TemporaryDirectory() as tmp:
                site = json.loads(Path(f"{mode}.example.json").read_text(encoding="utf-8"))
                site["services"]["mold"]["url"] = "http://192.0.2.30:8001/client/"
                path = Path(tmp) / "settings.json"
                path.write_text(json.dumps(site))
                screens = [t for t in load(path)[3] if t["kind"] == "mold"]
                self.assertEqual(len(screens), 12)
                for screen in screens:
                    self.assertEqual(screen["login_url"], "https://192.0.2.30:18443/client/")
                    self.assertEqual(screen["url"].split("#")[0], screen["login_url"])

    def test_reject_other_login_host(self):
        with self.assertRaises(ValueError):
            self.endpoint({"url": "http://192.0.2.30:18080/client/", "login_url": "http://192.0.2.31:18080/"})
