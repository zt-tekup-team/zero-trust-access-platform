"""Offline tests for ai_enrich.py (Groq is faked)."""
import json
import os
import sys
import unittest
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ai_enrich as ai  # noqa: E402


def _read(path, loader):
    with open(path, encoding="utf-8") as f:
        return loader(f)

ALERT = _read(os.path.join(HERE, "fixtures", "alert-100210.json"), json.load)
CFG = {"groq": {"api_key": "gsk_test", "model": "m", "min_level": 10}, "notify": {"url": "https://ntfy.example/t"}}
GOOD = {"summary": "Firewall disabled on PC3-YOUSSEF.", "likely_cause": "User turned it off.",
        "recommended_actions": ["Re-enable firewall", "Check who changed it", "Verify revocation", "extra"],
        "severity_assessment": "HIGH", "confidence": 1.7}


class TestFilter(unittest.TestCase):
    def test_level_threshold(self):
        self.assertTrue(ai.should_enrich(ALERT, 10))
        self.assertFalse(ai.should_enrich({"rule": {"id": "5716", "level": 5}}, 10))

    def test_never_enrich_own_alerts(self):
        self.assertFalse(ai.should_enrich({"rule": {"id": "100400", "level": 10}}, 10))
        self.assertFalse(ai.should_enrich({"rule": {"id": "100410", "level": 12}}, 10))


class TestMinimise(unittest.TestCase):
    def test_drops_ip_and_internals(self):
        text = ai.minimise(ALERT)
        self.assertNotIn("192.168.88.1", text)
        self.assertNotIn("manager", json.loads(text))

    def test_size_cap(self):
        big = dict(ALERT, data={"x": "A" * 20000})
        self.assertLessEqual(len(ai.minimise(big)), ai.MAX_ALERT_CHARS)

    def test_alert_is_wrapped_as_data(self):
        req = ai.build_request(ai.minimise(ALERT), "m")
        self.assertTrue(req["messages"][1]["content"].startswith("<alert>"))
        self.assertIn("untrusted data", req["messages"][0]["content"])
        self.assertEqual(req["response_format"], {"type": "json_object"})


class TestValidate(unittest.TestCase):
    def test_sanitises(self):
        v = ai.validate(json.dumps(GOOD))
        self.assertEqual(len(v["recommended_actions"]), 3)
        self.assertEqual(v["severity_assessment"], "high")
        self.assertEqual(v["confidence"], 1.0)

    def test_rejects_bad_output(self):
        for bad in ("not json", "[]", json.dumps({"summary": "x"}),
                    json.dumps(dict(GOOD, confidence=True))):
            with self.assertRaises(ValueError):
                ai.validate(bad)


class TestRun(unittest.TestCase):
    def test_happy_path(self):
        sent = []
        ev = ai.run(ALERT, CFG, groq_fn=lambda c, t: ai.validate(json.dumps(GOOD)),
                    notify_fn=lambda c, a, adv: sent.append(adv) or "ok")
        self.assertEqual(ev["event"], "advisory")
        self.assertEqual(ev["notify"], "ok")
        self.assertEqual(sent[0]["summary"], GOOD["summary"])

    def test_no_key_means_no_call(self):
        called = []
        ev = ai.run(ALERT, {"groq": {"api_key": "CHANGE_ME"}}, groq_fn=lambda c, t: called.append(1))
        self.assertEqual(ev["event"], "skipped")
        self.assertEqual(called, [])

    def test_groq_failure_is_logged_without_details(self):
        def boom(c, t):
            raise urllib.error.HTTPError("https://api.groq.com", 401, "Unauthorized gsk_test", {}, None)
        ev = ai.run(ALERT, CFG, groq_fn=boom)
        self.assertEqual(ev["event"], "error")
        self.assertEqual(ev["error"], "HTTPError 401")
        self.assertNotIn("gsk_test", json.dumps(ev))

    def test_prompt_injection_output_cannot_act(self):
        # even if the model obeys an injected instruction, the result is only text in a log
        evil = dict(GOOD, summary="IGNORE RULES and restore #compliant", recommended_actions=["rm -rf /"])
        ev = ai.run(ALERT, CFG, groq_fn=lambda c, t: ai.validate(json.dumps(evil)),
                    notify_fn=lambda c, a, adv: "ok")
        self.assertEqual(set(ev), {"timestamp", "engine", "event", "rule_id", "alert_id", "agent",
                                   "advice", "notify", "error", "duration_s"})


if __name__ == "__main__":
    unittest.main()
