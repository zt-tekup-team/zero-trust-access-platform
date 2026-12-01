"""Offline tests for zt_response.py. The HTTP layer is faked: nothing leaves the machine.

Run from the repo root:  python -m unittest discover -s integration/tests -v
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import zt_response as zr  # noqa: E402

import yaml  # noqa: E402


def _read(path, loader):
    with open(path, encoding="utf-8") as f:
        return loader(f)

ALERT = _read(os.path.join(HERE, "fixtures", "alert-100210.json"), json.load)
MAPPING = _read(os.path.join(HERE, "..", "mapping.yml"), yaml.safe_load)
CFG = _read(os.path.join(HERE, "..", "config.example.json"), json.load)
NOW = datetime(2026, 11, 27, 22, 17, 42, 705000, tzinfo=timezone.utc)  # alert + 3.5 s


class FakeHTTP:
    """Records calls; answers like Keycloak / ntfy would."""

    def __init__(self, kc_token_status=200):
        self.calls = []
        self.kc_token_status = kc_token_status

    def __call__(self, method, url, **kw):
        self.calls.append((method, url, kw))
        if url.endswith("/openid-connect/token"):
            return (self.kc_token_status, {"access_token": "t"} if self.kc_token_status == 200 else "denied")
        if "/admin/realms/zerotrust/users?" in url:
            return 200, [{"id": "u-123", "username": "bob"}]
        if url.endswith("/users/u-123/logout"):
            return 204, None
        if method == "GET" and url.endswith("/admin/realms/zerotrust/users/u-123"):
            return 200, {"id": "u-123", "username": "bob"}
        if "ntfy" in url:
            return 200, {"id": "x"}
        return 404, "unexpected"


class FakeZiti:
    def __init__(self, attrs):
        self.attrs = attrs
        self.patched = None

    def __call__(self, cfg, devices, timeout):
        out = []
        for d in devices:
            attr = cfg["ziti"]["remove_attribute"]
            if attr in self.attrs:
                self.patched = [a for a in self.attrs if a != attr]
                out.append({"identity": d["ziti_identity"], "result": f"ok: removed #{attr}"})
            else:
                out.append({"identity": d["ziti_identity"], "result": f"ok: #{attr} already absent"})
        return out


class TestInput(unittest.TestCase):
    def test_execd_envelope(self):
        env = json.dumps({"version": 1, "command": "add", "origin": {"module": "wazuh-execd"},
                          "parameters": {"extra_args": [], "alert": ALERT, "program": "x"}})
        cmd, alert = zr.load_alert(env)
        self.assertEqual(cmd, "add")
        self.assertEqual(alert["rule"]["id"], "100210")

    def test_bare_alert(self):
        cmd, alert = zr.load_alert(json.dumps(ALERT))
        self.assertEqual((cmd, alert["agent"]["name"]), ("add", "PC3-YOUSSEF"))

    def test_time_parsing(self):
        t = zr.parse_wazuh_time("2026-11-27T23:17:39.205+0100")
        self.assertEqual(t.astimezone(timezone.utc).hour, 22)
        self.assertIsNone(zr.parse_wazuh_time("garbage"))


class TestPlanning(unittest.TestCase):
    def test_device_alert_targets_only_that_device(self):
        t = zr.plan_targets(ALERT, MAPPING)
        self.assertEqual(t["user"], "bob")
        self.assertEqual(t["devices"], [{"agent": "PC3-YOUSSEF", "ziti_identity": "youssef-laptop"}])

    def test_identity_alert_targets_all_devices_of_user(self):
        alert = {"agent": {"name": "pc1-keycloak"}, "data": {"details": {"username": "bob"}}}
        t = zr.plan_targets(alert, MAPPING)
        self.assertEqual(t["reason"], "user")
        self.assertEqual(sorted(d["ziti_identity"] for d in t["devices"]), ["bob-laptop", "youssef-laptop"])

    def test_unmapped(self):
        self.assertIsNone(zr.plan_targets({"agent": {"name": "nobody"}}, MAPPING))


class TestRun(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(json.dumps(CFG))
        self.cfg["notify"]["url"] = "https://ntfy.example/zt-test"
        self.cfg["keycloak"]["client_secret"] = "test-secret"
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg["hold_file"] = os.path.join(self.tmp.name, "holds.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_placeholders_are_skipped_not_called(self):
        cfg = json.loads(json.dumps(CFG))  # still CHANGE_ME everywhere
        fake, zfake = FakeHTTP(), FakeZiti(["compliant"])
        with mock.patch.object(zr, "http_json", fake), mock.patch.object(zr, "ziti_revoke", zfake):
            ev = zr.run(ALERT, cfg, MAPPING, now=NOW)
        self.assertTrue(ev["actions"]["keycloak_logout"].startswith("skipped"))
        self.assertTrue(ev["actions"]["notify"].startswith("skipped"))
        self.assertEqual(fake.calls, [])
        self.assertEqual(ev["actions"]["ziti"][0]["result"], "ok: removed #compliant")

    def test_dry_run_makes_no_calls(self):
        with mock.patch.object(zr, "http_json") as h, mock.patch.object(zr, "ziti_revoke") as z:
            ev = zr.run(ALERT, self.cfg, MAPPING, dry_run=True, now=NOW)
        h.assert_not_called()
        z.assert_not_called()
        self.assertEqual(ev["actions"]["keycloak_logout"], "would log out bob")
        self.assertAlmostEqual(ev["latency_s"], 3.5, places=3)

    def test_full_revocation(self):
        fake, zfake = FakeHTTP(), FakeZiti(["dev", "compliant"])
        with mock.patch.object(zr, "http_json", fake), mock.patch.object(zr, "ziti_revoke", zfake):
            ev = zr.run(ALERT, self.cfg, MAPPING, now=NOW)
        self.assertEqual(ev["actions"]["keycloak_logout"], "ok")
        self.assertEqual(ev["actions"]["ziti"][0]["result"], "ok: removed #compliant")
        self.assertEqual(zfake.patched, ["dev"])  # other attributes kept
        self.assertEqual(ev["actions"]["notify"], "ok")
        methods = [c[0] + " " + c[1].split("/")[-1] for c in fake.calls]
        self.assertIn("POST logout", methods)
        self.assertNotIn("CHANGE_ME", ev["actions"]["notify"])

    def test_keycloak_failure_does_not_block_ziti(self):
        fake, zfake = FakeHTTP(kc_token_status=401), FakeZiti(["compliant"])
        with mock.patch.object(zr, "http_json", fake), mock.patch.object(zr, "ziti_revoke", zfake):
            ev = zr.run(ALERT, self.cfg, MAPPING, now=NOW)
        self.assertTrue(ev["actions"]["keycloak_logout"].startswith("error: token request returned 401"))
        self.assertEqual(ev["actions"]["ziti"][0]["result"], "ok: removed #compliant")

    def test_unmapped_alert_is_logged_not_acted_on(self):
        with mock.patch.object(zr, "http_json") as h:
            ev = zr.run({"agent": {"name": "nobody"}, "rule": {"id": "100210"}}, self.cfg, MAPPING)
        h.assert_not_called()
        self.assertEqual(ev["event"], "unmapped")

    def test_log_line_is_one_json_object(self):
        ev = zr.run(ALERT, self.cfg, MAPPING, dry_run=True, now=NOW)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "zt.json")
            zr.write_log(p, ev)
            zr.write_log(p, ev)
            with open(p, encoding="utf-8") as f:
                lines = f.read().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])["engine"], "zt-response")

    S1 = {"agent": {"name": "pc1-keycloak"}, "rule": {"id": "100301"},
          "timestamp": "2026-11-27T23:17:39.205+0100", "data": {"kc_user_id": "u-123"}}

    def test_s1_user_id_is_resolved_then_user_revoked(self):
        # wrong-OTP events carry only the Keycloak user id: resolve it, then revoke all of bob's devices
        fake, zfake = FakeHTTP(), FakeZiti(["dev", "compliant"])
        with mock.patch.object(zr, "http_json", fake), mock.patch.object(zr, "ziti_revoke", zfake):
            ev = zr.run(self.S1, self.cfg, MAPPING, now=NOW)
        self.assertEqual((ev["event"], ev["target_user"], ev["scope"]), ("revocation", "bob", "user"))
        self.assertEqual(ev["kc_user_id"], "u-123")
        self.assertEqual(ev["actions"]["keycloak_logout"], "ok")
        self.assertEqual(sorted(d["identity"] for d in ev["actions"]["ziti"]), ["bob-laptop", "youssef-laptop"])
        # hold written so zt-sync does not give #compliant back while the posture is healthy
        with open(self.cfg["hold_file"], encoding="utf-8") as f:
            holds = json.load(f)
        self.assertEqual(sorted(holds), ["bob-laptop", "youssef-laptop"])
        self.assertEqual(holds["bob-laptop"]["rule"], "100301")
        self.assertIn("hold_until", ev)
        tokens = [c for c in fake.calls if c[1].endswith("/openid-connect/token")]
        self.assertEqual(len(tokens), 1)  # lookup and logout share one admin token

    def test_device_revocation_writes_no_hold(self):
        fake, zfake = FakeHTTP(), FakeZiti(["compliant"])
        with mock.patch.object(zr, "http_json", fake), mock.patch.object(zr, "ziti_revoke", zfake):
            ev = zr.run(ALERT, self.cfg, MAPPING, now=NOW)
        self.assertFalse(os.path.exists(self.cfg["hold_file"]))
        self.assertNotIn("hold_until", ev)

    def test_s1_unknown_user_id_is_unmapped(self):
        fake = FakeHTTP()
        alert = dict(self.S1, data={"kc_user_id": "u-999"})
        with mock.patch.object(zr, "http_json", fake), mock.patch.object(zr, "ziti_revoke") as z:
            ev = zr.run(alert, self.cfg, MAPPING, now=NOW)
        self.assertEqual(ev["event"], "unmapped")
        z.assert_not_called()

    def test_s1_dry_run_makes_no_calls(self):
        with mock.patch.object(zr, "http_json") as h:
            ev = zr.run(self.S1, self.cfg, MAPPING, dry_run=True, now=NOW)
        h.assert_not_called()
        self.assertEqual(ev["event"], "unmapped")  # no lookup without network

    def test_secrets_never_in_event(self):
        self.cfg["keycloak"]["client_secret"] = "s3cr3t-value"
        fake, zfake = FakeHTTP(kc_token_status=401), FakeZiti(["compliant"])
        with mock.patch.object(zr, "http_json", fake), mock.patch.object(zr, "ziti_revoke", zfake):
            ev = zr.run(ALERT, self.cfg, MAPPING, now=NOW)
        self.assertNotIn("s3cr3t-value", json.dumps(ev))


class TestZitiClient(unittest.TestCase):
    """remove_attribute must only ever remove, never add."""

    def _client(self, attrs):
        c = zr.ZitiClient.__new__(zr.ZitiClient)
        c.base, c.timeout, c.ctx, c.session = "https://z/edge/management/v1", 5, None, "s"
        c.sent = []

        def call(method, path, body=None):
            c.sent.append((method, path, body))
            if method == "GET":
                return 200, {"data": [{"id": "i-1", "name": "bob-laptop", "roleAttributes": attrs}]}
            return 200, {}
        c._call = call
        return c

    def test_patch_removes_only_compliant(self):
        c = self._client(["dev", "compliant"])
        self.assertEqual(c.remove_attribute("bob-laptop", "compliant"), "ok: removed #compliant")
        self.assertEqual(c.sent[-1], ("PATCH", "/identities/i-1", {"roleAttributes": ["dev"]}))

    def test_absent_attribute_means_no_patch(self):
        c = self._client(["dev"])
        self.assertEqual(c.remove_attribute("bob-laptop", "compliant"), "ok: #compliant already absent")
        self.assertEqual([m for m, _, _ in c.sent], ["GET"])

    def test_pem_prefix(self):
        self.assertEqual(zr._pem("pem:-----BEGIN X"), "-----BEGIN X")


if __name__ == "__main__":
    unittest.main()
