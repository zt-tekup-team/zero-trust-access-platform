"""Offline tests for zt_sync.py (OPA, Ziti and wazuh-db are faked)."""
import gzip
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import zt_sync as zs  # noqa: E402


def posture_alert(agent, name, action, cols, ts="2026-11-28T00:00:00.000+0100"):
    return {"timestamp": ts, "agent": {"name": agent},
            "data": {"osquery": {"name": name, "action": action, "columns": cols}}}


class FakeClient:
    def __init__(self, attrs):
        self.attrs = {k: list(v) for k, v in attrs.items()}

    def _call(self, method, path, body=None):
        if method == "GET":
            name = path.split("%22")[1]
            return 200, {"data": [{"id": name, "roleAttributes": self.attrs[name]}]}
        self.attrs[path.rsplit("/", 1)[1]] = body["roleAttributes"]
        return 200, {}


MAPPING = {"devices": {"bob-laptop": {"user": "bob", "ziti_identity": "bob-laptop"}}}


class TestState(unittest.TestCase):
    def test_firewall_and_updates(self):
        st = {}
        zs.apply_alert(st, posture_alert("bob-laptop", "posture_firewall", "added", {"firewall": "Good"}))
        zs.apply_alert(st, posture_alert("bob-laptop", "posture_firewall", "removed", {"firewall": "Good"}))
        zs.apply_alert(st, posture_alert("bob-laptop", "posture_firewall", "added", {"firewall": "Poor"}))
        self.assertEqual(zs.posture_for(st["bob-laptop"]), {"firewall": "Poor"})

    def test_drives(self):
        st = {}
        for d, s in (("C:", "1"), ("D:", "0")):
            zs.apply_alert(st, posture_alert("x", "posture_encryption", "added", {"drive_letter": d, "protection_status": s}))
        self.assertEqual(zs.posture_for(st["x"])["unencrypted_drives"], 1)
        zs.apply_alert(st, posture_alert("x", "posture_encryption", "removed", {"drive_letter": "D:", "protection_status": "0"}))
        self.assertEqual(zs.posture_for(st["x"])["unencrypted_drives"], 0)

    def test_ignores_other_alerts(self):
        st = {}
        self.assertFalse(zs.apply_alert(st, {"agent": {"name": "x"}, "rule": {"id": "5716"}}))
        self.assertIsNone(zs.posture_for(st.get("x")))


class TestFiles(unittest.TestCase):
    def test_bootstrap_and_tail(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "2026", "Nov"))
            with gzip.open(os.path.join(d, "2026", "Nov", "ossec-alerts-15.json.gz"), "wt") as f:
                f.write(json.dumps(posture_alert("x", "posture_firewall", "added", {"firewall": "Poor"})) + "\n")
            with open(os.path.join(d, "2026", "Nov", "ossec-alerts-16.json"), "w") as f:
                f.write(json.dumps(posture_alert("x", "posture_firewall", "added", {"firewall": "Good"})) + "\n")
            st = {}
            self.assertEqual(zs.bootstrap(st, d), 2)
            self.assertEqual(st["x"]["firewall"], "Good")  # oldest first, last wins

            live = os.path.join(d, "alerts.json")
            with open(live, "w") as f:
                f.write(json.dumps(posture_alert("x", "posture_firewall", "added", {"firewall": "Error"})) + "\n")
                f.write('{"partial": ')  # incomplete last line must wait
            cur = {}
            zs.tail_alerts(st, cur, live)
            self.assertEqual(st["x"]["firewall"], "Error")
            off = cur["offset"]
            zs.tail_alerts(st, cur, live)
            self.assertEqual(cur["offset"], off)


class TestCycle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alerts = os.path.join(self.tmp.name, "alerts.json")
        open(self.alerts, "w").close()
        self.cfg = {"alerts_file": self.alerts, "wdb_socket": "x", "opa_url": "x", "attribute": "compliant"}
        self.state = {"bob-laptop": {"firewall": "Good", "autoupdate": "Good", "drives": {"/": "1"}, "updated": "t"}}
        self.orig = zs.keepalives
        zs.keepalives = lambda sock: {"bob-laptop": 1000}

    def tearDown(self):
        zs.keepalives = self.orig
        self.tmp.cleanup()

    def run_cycle(self, client, decide):
        return zs.cycle(self.cfg, MAPPING, self.state, self.cursor, lambda: client, decide=decide, now=1030)

    def test_grants_then_revokes_and_logs_only_changes(self):
        self.cursor = {}
        c = FakeClient({"bob-laptop": ["dev"]})
        seen = []
        ok = lambda inp: seen.append(inp) or {"compliant": True, "reasons": []}
        ev = self.run_cycle(c, ok)
        self.assertEqual(seen[0]["posture"], {"firewall": "Good", "autoupdate": "Good", "unencrypted_drives": 0})
        self.assertEqual(seen[0]["posture_age_s"], 30)
        self.assertEqual(c.attrs["bob-laptop"], ["dev", "compliant"])
        self.assertEqual((ev[0]["event"], ev[0]["change"]), ("compliant", "added"))
        self.assertEqual(self.run_cycle(c, ok), [])  # nothing changed -> nothing logged
        bad = lambda inp: {"compliant": False, "reasons": ["firewall is Poor"]}
        ev = self.run_cycle(c, bad)
        self.assertEqual(c.attrs["bob-laptop"], ["dev"])
        self.assertEqual((ev[0]["event"], ev[0]["reasons"]), ("non_compliant", ["firewall is Poor"]))

    def test_opa_down_never_adds(self):
        self.cursor = {}
        c = FakeClient({"bob-laptop": ["dev"]})

        def down(inp):
            raise ConnectionError("refused")
        ev = self.run_cycle(c, down)
        self.assertEqual(c.attrs["bob-laptop"], ["dev"])
        self.assertEqual(ev[0]["event"], "error")
        self.assertEqual(self.run_cycle(c, down), [])  # same error again: not logged again

    def test_revocation_hold_blocks_readd_until_expiry(self):
        self.cursor = {}
        hold_file = os.path.join(self.tmp.name, "holds.json")
        self.cfg["hold_file"] = hold_file
        with open(hold_file, "w", encoding="utf-8") as f:
            json.dump({"bob-laptop": {"until": 1030 + 600, "rule": "100301"}}, f)
        c = FakeClient({"bob-laptop": ["dev"]})
        ok = lambda inp: {"compliant": True, "reasons": []}
        ev = self.run_cycle(c, ok)                       # healthy posture, but held
        self.assertEqual(c.attrs["bob-laptop"], ["dev"])
        self.assertEqual(ev[0]["event"], "non_compliant")
        self.assertTrue(ev[0]["reasons"][0].startswith("revocation hold until"))
        ev = zs.cycle(self.cfg, MAPPING, self.state, self.cursor, lambda: c, decide=ok, now=1030 + 601)
        self.assertEqual(c.attrs["bob-laptop"], ["dev", "compliant"])   # hold expired -> back
        self.assertEqual(ev[0]["change"], "added")

    def test_unknown_values_are_omitted_not_null(self):
        # null in `posture` breaks the Wazuh index mapping (object field): leave the keys out
        zs.keepalives = lambda sock: {}
        self.state = {}
        self.cursor = {}
        seen = []
        ev = self.run_cycle(FakeClient({"bob-laptop": []}), lambda inp: seen.append(inp) or {"compliant": False})
        self.assertNotIn("posture_age_s", seen[0])
        self.assertNotIn("posture", seen[0])
        self.assertNotIn("posture", ev[0])
        self.assertNotIn("posture_age_s", ev[0])


if __name__ == "__main__":
    unittest.main()
