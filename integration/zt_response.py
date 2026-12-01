#!/usr/bin/env python3
"""Zero Trust automatic response engine (BF-13, BF-14).

Run by Wazuh active response ON THE MANAGER (<location>server</location>) for the
revocation rules (100210 firewall off, 100301 stolen password). For one alert it:

  1. maps the alert to a user and device(s) with mapping.yml (keyed on agent.name);
  2. Keycloak: client_credentials token (client zt-response) -> find user -> logout;
  3. Ziti: removes the `compliant` role attribute from the device's identity, using a
     least-privilege identity (permissions identity.read,identity.update) that
     authenticates with its client certificate;
  4. sends a webhook notification;
  5. appends ONE JSON line to the log file (collected by Wazuh), including the time
     from alert to revocation (target < 60 s).

Each step is independent: a Keycloak failure does not stop the Ziti step.
Standard library + PyYAML only (both already on the Wazuh VM).

Usage:
  Wazuh active response:   reads the execd JSON message on stdin.
  Manual / test:           zt_response.py --alert alert.json [--dry-run] [--config path]
"""

import argparse
import json
import os
import ssl
import stat
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import yaml

DEFAULT_CONFIG = "/etc/zt-response/config.json"
ENGINE = "zt-response"


# --------------------------------------------------------------------------- input

def load_alert(raw):
    """Accept either the Wazuh execd envelope or a bare alert. Returns (command, alert)."""
    msg = json.loads(raw)
    if isinstance(msg, dict) and "parameters" in msg and "command" in msg:
        return msg.get("command"), msg["parameters"].get("alert", {})
    return "add", msg


def alert_user_hint(alert):
    """Username carried by identity alerts (Keycloak events), if any."""
    data = alert.get("data", {}) or {}
    for path in (("username",), ("details", "username"), ("dstuser",), ("srcuser",)):
        node = data
        for key in path:
            node = node.get(key) if isinstance(node, dict) else None
        if isinstance(node, str) and node:
            return node
    return None


def plan_targets(alert, mapping):
    """Decide who and what to revoke.

    Returns dict(user, devices=[{agent, ziti_identity}], reason) or None if unmapped.
    """
    devices = mapping.get("devices", {}) or {}
    agent = (alert.get("agent") or {}).get("name")

    if agent in devices:  # posture alert from the user's own device
        d = devices[agent]
        return {"user": d["user"],
                "devices": [{"agent": agent, "ziti_identity": d["ziti_identity"]}],
                "reason": "device"}

    user = alert_user_hint(alert)  # identity alert (e.g. from the keycloak agent)
    if user:
        owned = [{"agent": a, "ziti_identity": d["ziti_identity"]}
                 for a, d in devices.items() if d.get("user") == user]
        return {"user": user, "devices": owned, "reason": "user"}

    return None


def parse_wazuh_time(ts):
    """'2026-11-27T23:17:39.205+0100' -> aware datetime (None if unparsable)."""
    try:
        return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S.%f%z")
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- http

def http_json(method, url, *, headers=None, body=None, form=None, ctx=None, timeout=10, retries=1):
    """Small HTTP helper. Returns (status, parsed_json_or_text). Retries once on network
    errors: the first packet to a Tailscale peer can stall while the path is set up."""
    data = None
    hdrs = {"Accept": "application/json"}
    hdrs.update(headers or {})
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        hdrs.setdefault("Content-Type", "application/json")

    last_err = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                text = resp.read().decode() or ""
                try:
                    return resp.status, json.loads(text) if text else None
                except ValueError:
                    return resp.status, text
        except urllib.error.HTTPError as e:  # an HTTP answer: do not retry
            return e.code, e.read().decode(errors="replace")[:300]
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_err = e
            if attempt < retries:
                time.sleep(1)
    raise ConnectionError(f"{method} {url.split('?')[0]}: {last_err}")


# --------------------------------------------------------------------------- keycloak

def configured(value):
    """False for empty values and the CHANGE_ME placeholders of config.example.json."""
    return bool(value) and not str(value).startswith("CHANGE_ME")


def _kc_auth(cfg, timeout):
    """client_credentials token for zt-response -> (admin base URL, auth header)."""
    kc = cfg["keycloak"]
    base = kc["base_url"].rstrip("/")
    realm = kc["realm"]
    st, tok = http_json("POST", f"{base}/realms/{realm}/protocol/openid-connect/token",
                        form={"grant_type": "client_credentials",
                              "client_id": kc["client_id"],
                              "client_secret": kc["client_secret"]},
                        timeout=timeout)
    if st != 200 or not isinstance(tok, dict) or "access_token" not in tok:
        raise RuntimeError(f"token request returned {st}")
    return f"{base}/admin/realms/{realm}", {"Authorization": f"Bearer {tok['access_token']}"}


def keycloak_username(cfg, user_id, timeout, session=None):
    """Keycloak user id -> username (view-users). Some events (wrong OTP code) carry only the id.
    `session` (dict) keeps the admin token so the logout that follows does not request another
    one (a token costs ~4-5 s on the lab Keycloak)."""
    if not configured(cfg["keycloak"].get("client_secret")):
        return None
    if session is None or "auth" not in session:
        admin, auth = _kc_auth(cfg, timeout)
        if session is not None:
            session["auth"] = auth
    else:
        auth = session["auth"]
        admin = f"{cfg['keycloak']['base_url'].rstrip('/')}/admin/realms/{cfg['keycloak']['realm']}"
    st, user = http_json("GET", f"{admin}/users/{urllib.parse.quote(user_id)}", headers=auth, timeout=timeout)
    return user.get("username") if st == 200 and isinstance(user, dict) else None


def alert_user_id(alert):
    """Keycloak user id decoded from a Keycloak event (decoder field kc_user_id)."""
    v = (alert.get("data") or {}).get("kc_user_id")
    return v if isinstance(v, str) and v and v != "null" else None


def keycloak_logout(cfg, user, timeout, session=None):
    kc = cfg["keycloak"]
    if not configured(kc.get("client_secret")):
        return "skipped: keycloak client_secret not configured"
    base, realm = kc["base_url"].rstrip("/"), kc["realm"]
    if session and "auth" in session:
        auth = session["auth"]
    else:
        try:
            _, auth = _kc_auth(cfg, timeout)
        except RuntimeError as e:
            return f"error: {e}"

    q = urllib.parse.urlencode({"username": user, "exact": "true"})
    st, users = http_json("GET", f"{base}/admin/realms/{realm}/users?{q}", headers=auth, timeout=timeout)
    if st != 200 or not isinstance(users, list):
        return f"error: user lookup returned {st}"
    if not users:
        return f"error: user {user!r} not found"

    st, _ = http_json("POST", f"{base}/admin/realms/{realm}/users/{users[0]['id']}/logout",
                      headers=auth, timeout=timeout)
    return "ok" if st == 204 else f"error: logout returned {st}"


# --------------------------------------------------------------------------- ziti

def _pem(value):
    """Ziti identity files store PEM as 'pem:-----BEGIN...' (or 'file://path')."""
    if value.startswith("pem:"):
        return value[4:]
    if value.startswith("file://"):
        with open(value[7:], encoding="utf-8") as f:
            return f.read()
    return value


class ZitiClient:
    """Management API client authenticated by the engine identity's client cert."""

    def __init__(self, mgmt_url, identity_file, timeout):
        self.base = mgmt_url.rstrip("/") + "/edge/management/v1"
        self.timeout = timeout
        with open(identity_file, encoding="utf-8") as f:
            ident = json.load(f)["id"]
        # ssl needs files for the client cert/key: write them to a private temp dir
        self._tmp = tempfile.TemporaryDirectory(prefix="zt-response-")
        os.chmod(self._tmp.name, 0o700)
        paths = {}
        for k in ("cert", "key", "ca"):
            p = os.path.join(self._tmp.name, k + ".pem")
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(_pem(ident[k]))
            paths[k] = p
        self.ctx = ssl.create_default_context(cafile=paths["ca"])
        self.ctx.load_cert_chain(paths["cert"], paths["key"])
        self.session = None

    def close(self):
        self._tmp.cleanup()

    def login(self):
        st, resp = http_json("POST", f"{self.base}/authenticate?method=cert", body={},
                             ctx=self.ctx, timeout=self.timeout)
        if st != 200 or not isinstance(resp, dict):
            raise RuntimeError(f"ziti cert login returned {st}")
        self.session = resp["data"]["token"]

    def _call(self, method, path, body=None):
        return http_json(method, self.base + path, body=body, ctx=self.ctx,
                         headers={"zt-session": self.session}, timeout=self.timeout)

    def remove_attribute(self, identity_name, attribute):
        flt = urllib.parse.quote(f'name="{identity_name}"')
        st, resp = self._call("GET", f"/identities?filter={flt}")
        if st != 200:
            return f"error: lookup returned {st}"
        found = resp.get("data", [])
        if not found:
            return f"error: identity {identity_name!r} not found"
        ident = found[0]
        attrs = ident.get("roleAttributes") or []
        if attribute not in attrs:
            return f"ok: #{attribute} already absent"
        new_attrs = [a for a in attrs if a != attribute]  # only ever REMOVE
        st, _ = self._call("PATCH", f"/identities/{ident['id']}", body={"roleAttributes": new_attrs})
        return f"ok: removed #{attribute}" if st == 200 else f"error: patch returned {st}"


def ziti_revoke(cfg, devices, timeout):
    zc = cfg["ziti"]
    results = []
    client = None
    try:
        client = ZitiClient(zc["mgmt_url"], zc["identity_file"], timeout)
        client.login()
        for d in devices:
            try:
                r = client.remove_attribute(d["ziti_identity"], zc.get("remove_attribute", "compliant"))
            except Exception as e:  # keep going for the other devices
                r = f"error: {e}"
            results.append({"identity": d["ziti_identity"], "result": r})
    except Exception as e:
        results = [{"identity": d["ziti_identity"], "result": f"error: {e}"} for d in devices]
    finally:
        if client:
            client.close()
    return results


# --------------------------------------------------------------------------- notify

def notify(cfg, event, text, timeout):
    n = cfg.get("notify") or {}
    url, fmt = n.get("url"), n.get("format", "json")
    if not configured(url):
        return "skipped: notify url not configured"
    if "://" not in url:  # "ntfy.sh/topic" typed without the scheme
        url = "https://" + url
    if fmt == "ntfy":
        st, _ = http_json("POST", url, body=text.encode(), timeout=timeout,
                          headers={"Content-Type": "text/plain", "Title": "Zero Trust: access revoked",
                                   "Priority": "high", "Tags": "rotating_light"})
    elif fmt == "discord":
        st, _ = http_json("POST", url, body={"content": text}, timeout=timeout)
    elif fmt == "slack":
        st, _ = http_json("POST", url, body={"text": text}, timeout=timeout)
    else:
        st, _ = http_json("POST", url, body=event, timeout=timeout)
    return "ok" if 200 <= st < 300 else f"error: webhook returned {st}"


def summary_text(event):
    devs = ", ".join(d["identity"] + " (" + d["result"] + ")" for d in event["actions"]["ziti"]) or "none"
    lat = f"{event['latency_s']:.1f} s after the alert" if event.get("latency_s") is not None else "latency unknown"
    return (f"Access revoked for {event['target_user']} - rule {event['rule_id']} "
            f"({event['rule_description']}) on {event['agent']}. "
            f"Keycloak logout: {event['actions']['keycloak_logout']}. Ziti: {devs}. {lat}.")


# --------------------------------------------------------------------------- main

def check_private(path):
    """Refuse a config readable by group/others: it holds the Keycloak secret."""
    mode = os.stat(path).st_mode
    if os.name == "posix" and mode & (stat.S_IRWXG | stat.S_IRWXO):
        raise PermissionError(f"{path} must be mode 0600 (is {oct(mode & 0o777)})")


DEFAULT_HOLD_FILE = "/var/lib/zt-sync/holds.json"


def write_holds(path, identities, until, rule):
    """Tell zt-sync not to give #compliant back to these identities before `until` (epoch s).
    Atomic replace; expired holds are pruned. Used for user-level revocations (S1)."""
    try:
        with open(path, encoding="utf-8") as f:
            holds = json.load(f)
        if not isinstance(holds, dict):
            holds = {}
    except (FileNotFoundError, ValueError):
        holds = {}
    now = time.time()
    holds = {k: v for k, v in holds.items() if isinstance(v, dict) and v.get("until", 0) > now}
    for ident in identities:
        holds[ident] = {"until": until, "rule": rule}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(holds, f)
    os.replace(tmp, path)


def write_log(path, event):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, separators=(",", ":")) + "\n")


def run(alert, cfg, mapping, dry_run=False, now=None):
    """Process one alert. Returns the event dict that is logged."""
    timeout = cfg.get("http_timeout_s", 10)
    rule = alert.get("rule") or {}
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "engine": ENGINE,
        "event": "revocation",
        "dry_run": dry_run,
        "rule_id": rule.get("id"),
        "rule_description": rule.get("description"),
        "alert_id": alert.get("id"),
        "alert_time": alert.get("timestamp"),
        "agent": (alert.get("agent") or {}).get("name"),
        "target_user": None,
        "actions": {"keycloak_logout": "skipped", "ziti": [], "notify": "skipped"},
        "latency_s": None,
    }

    # Identity alerts that carry only a Keycloak user id (S1: right password, wrong OTP code):
    # resolve the username first, then the normal mapping applies.
    kc_session = {}
    uid = alert_user_id(alert)
    if uid and not alert_user_hint(alert):
        event["kc_user_id"] = uid
        if not dry_run:
            try:
                name = keycloak_username(cfg, uid, timeout, kc_session)
            except Exception as e:
                name, event["user_lookup"] = None, f"error: {e}"
            if name:
                alert = dict(alert, data=dict(alert.get("data") or {}, username=name))

    target = plan_targets(alert, mapping)
    if not target:
        event["event"] = "unmapped"
        return event
    event["target_user"] = target["user"]
    event["scope"] = target["reason"]

    if dry_run:
        event["actions"]["keycloak_logout"] = f"would log out {target['user']}"
        event["actions"]["ziti"] = [{"identity": d["ziti_identity"],
                                     "result": f"would remove #{cfg['ziti'].get('remove_attribute', 'compliant')}"}
                                    for d in target["devices"]]
    else:
        try:
            event["actions"]["keycloak_logout"] = keycloak_logout(cfg, target["user"], timeout, kc_session)
        except Exception as e:
            event["actions"]["keycloak_logout"] = f"error: {e}"
        event["actions"]["ziti"] = ziti_revoke(cfg, target["devices"], timeout)
        # S1-type (user) revocations: the device posture is fine, so zt-sync would give #compliant
        # back within 30 s. A hold keeps it removed for user_hold_s (default 15 min).
        if target["reason"] == "user" and target["devices"]:
            until = time.time() + cfg.get("user_hold_s", 900)
            try:
                write_holds(cfg.get("hold_file", DEFAULT_HOLD_FILE),
                            [d["ziti_identity"] for d in target["devices"]], until, rule.get("id"))
                event["hold_until"] = datetime.fromtimestamp(until, timezone.utc).isoformat(timespec="seconds")
            except OSError as e:
                event["hold_until"] = f"error: {e}"

    # latency = alert raised -> revocation calls done (before the notification)
    t_alert = parse_wazuh_time(alert.get("timestamp"))
    if t_alert:
        done = now or datetime.now(timezone.utc)
        event["latency_s"] = round((done - t_alert).total_seconds(), 3)

    if not dry_run:
        try:
            event["actions"]["notify"] = notify(cfg, event, summary_text(event), timeout)
        except Exception as e:
            event["actions"]["notify"] = f"error: {e}"
    return event


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--alert", help="read the alert from this file instead of stdin")
    ap.add_argument("--dry-run", action="store_true", help="plan only: no network calls, no log line")
    args = ap.parse_args(argv)

    if args.alert:
        with open(args.alert, encoding="utf-8") as f:
            raw = f.read()
    else:
        raw = sys.stdin.readline()
    command, alert = load_alert(raw)
    if command != "add":  # stateless response: nothing to undo on "delete"
        return 0

    if not args.dry_run:
        check_private(args.config)
    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)
    with open(cfg["mapping_file"], encoding="utf-8") as f:
        mapping = yaml.safe_load(f) or {}

    event = run(alert, cfg, mapping, dry_run=args.dry_run)
    if args.dry_run:
        print(json.dumps(event, indent=2))
    else:
        write_log(cfg["log_file"], event)
    return 0


if __name__ == "__main__":
    sys.exit(main())
