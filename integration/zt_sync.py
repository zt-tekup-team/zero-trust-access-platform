#!/usr/bin/env python3
"""Compliance sync: posture (Wazuh) -> decision (OPA) -> #compliant (Ziti).  Step 14 / BF-10.

Runs as a service on the Wazuh VM, one cycle every `interval_s` seconds:
  1. reads new osquery posture results from /var/ossec/logs/alerts/alerts.json and keeps the
     last known value per device (first run: rebuilt from the archived alerts);
  2. reads each agent's last keepalive from wazuh-db: posture_age_s = now - last_keepalive
     (a device that stops reporting becomes stale, then non-compliant: continuous verification);
  3. asks OPA (on the ziti VM) for a decision per device in mapping.yml;
  4. adds or removes the Ziti role attribute `compliant` on that device's identity, with its own
     least-privilege Ziti identity `zt-sync` (identity.read, identity.update);
  5. writes one JSON line per CHANGE to /var/ossec/logs/zt-sync.json (Wazuh rules 100230-100232).

The automatic response engine (zt_response.py) removes #compliant within seconds of a critical
alert; this service is what gives it back once the device is healthy again. Fail-closed: if OPA
cannot be reached, no attribute is ADDED (existing ones are left as they are and an error logged).
"""

import argparse
import glob
import gzip
import json
import os
import socket
import struct
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zt_response import ZitiClient  # noqa: E402  (same cert-authenticated client)

DEFAULT_CONFIG = "/etc/zt-response/sync.json"
ENGINE = "zt-sync"
POSTURE_QUERIES = ("posture_firewall", "posture_updates", "posture_encryption")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# --------------------------------------------------------------------------- posture state

def apply_alert(state, alert):
    """Update state[agent] from one Wazuh alert if it is an osquery posture result."""
    osq = ((alert.get("data") or {}).get("osquery")) or {}
    name, action = osq.get("name"), osq.get("action")
    agent = (alert.get("agent") or {}).get("name")
    if name not in POSTURE_QUERIES or not agent or action not in ("added", "removed"):
        return False
    cols = osq.get("columns") or {}
    dev = state.setdefault(agent, {"firewall": None, "autoupdate": None, "drives": {}, "updated": None})
    if name == "posture_firewall" and action == "added":
        dev["firewall"] = cols.get("firewall")
    elif name == "posture_updates" and action == "added":
        dev["autoupdate"] = cols.get("autoupdate")
    elif name == "posture_encryption":
        drive = cols.get("drive_letter") or cols.get("device") or "?"
        if action == "added":
            dev["drives"][drive] = str(cols.get("protection_status"))
        elif dev["drives"].get(drive) == str(cols.get("protection_status")):
            dev["drives"].pop(drive, None)
    dev["updated"] = alert.get("timestamp")
    return True


def posture_for(dev):
    """Normalised posture object for OPA (None if nothing known)."""
    if not dev:
        return None
    p = {}
    if dev.get("firewall") is not None:
        p["firewall"] = dev["firewall"]
    if dev.get("autoupdate") is not None:
        p["autoupdate"] = dev["autoupdate"]
    if dev.get("drives"):
        p["unencrypted_drives"] = sum(1 for s in dev["drives"].values() if s != "1")
    return p or None


def archive_files(alerts_dir):
    """Archived alert files (.json and .json.gz), oldest first."""
    files = glob.glob(os.path.join(alerts_dir, "[0-9][0-9][0-9][0-9]", "*", "ossec-alerts-*.json*"))
    files = [f for f in files if f.endswith((".json", ".json.gz"))]

    def key(f):
        parts = f.replace("\\", "/").split("/")
        year, mon = parts[-3], parts[-2]
        day = parts[-1].split("-")[-1].split(".")[0]
        return (int(year), MONTHS.index(mon) if mon in MONTHS else 0, int(day))
    return sorted(files, key=key)


def iter_lines(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            yield line


def ingest_line(state, line):
    if '"posture_' not in line:  # cheap pre-filter
        return False
    try:
        return apply_alert(state, json.loads(line))
    except ValueError:
        return False


def bootstrap(state, alerts_dir):
    n = 0
    for f in archive_files(alerts_dir):
        for line in iter_lines(f):
            n += ingest_line(state, line)
    return n


def tail_alerts(state, cursor, path):
    """Read alerts.json from the saved offset; handles rotation (new inode or truncation)."""
    st = os.stat(path)
    if cursor.get("inode") != st.st_ino or cursor.get("offset", 0) > st.st_size:
        cursor.update(inode=st.st_ino, offset=0)
    n = 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        f.seek(cursor["offset"])
        while True:
            line = f.readline()
            if not line or not line.endswith("\n"):  # stop at a partial last line
                break
            cursor["offset"] = f.tell()
            n += ingest_line(state, line)
    return n


# --------------------------------------------------------------------------- liveness

def wdb_query(sock_path, query):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(5)
    try:
        s.connect(sock_path)
        msg = query.encode()
        s.sendall(struct.pack("<I", len(msg)) + msg)
        size = struct.unpack("<I", s.recv(4))[0]
        data = b""
        while len(data) < size:
            chunk = s.recv(size - len(data))
            if not chunk:
                break
            data += chunk
    finally:
        s.close()
    text = data.decode()
    if not text.startswith("ok "):
        raise RuntimeError("wazuh-db: " + text[:80])
    return json.loads(text[3:])


def keepalives(sock_path):
    rows = wdb_query(sock_path, "global sql SELECT name,last_keepalive FROM agent")
    return {r["name"]: r.get("last_keepalive") for r in rows}


# --------------------------------------------------------------------------- opa / ziti

def opa_decide(url, opa_input, timeout=10):
    req = urllib.request.Request(url, data=json.dumps({"input": opa_input}).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        res = json.loads(r.read().decode()).get("result")
    if not isinstance(res, dict) or "compliant" not in res:
        raise RuntimeError("OPA returned no decision")
    return res


def set_compliant(client, identity_name, attribute, want):
    """Ensure `attribute` is present (want=True) or absent on the identity. Returns change or None."""
    import urllib.parse
    st, resp = client._call("GET", "/identities?filter=" + urllib.parse.quote(f'name="{identity_name}"'))
    if st != 200:
        raise RuntimeError(f"identity {identity_name} lookup returned {st}")
    if not resp.get("data"):
        raise RuntimeError(f"identity {identity_name} not found in Ziti")
    ident = resp["data"][0]
    attrs = ident.get("roleAttributes") or []
    has = attribute in attrs
    if has == want:
        return None
    new = attrs + [attribute] if want else [a for a in attrs if a != attribute]
    st, _ = client._call("PATCH", f"/identities/{ident['id']}", body={"roleAttributes": new})
    if st != 200:
        raise RuntimeError(f"patch {identity_name} returned {st}")
    return "added" if want else "removed"


# --------------------------------------------------------------------------- cycle

def evaluate(mapping, state, alive, now, decide):
    """Pure part of a cycle: OPA decision per device. Returns list of (agent, device, decision|error)."""
    out = []
    for agent, dev in (mapping.get("devices") or {}).items():
        ka = alive.get(agent)
        age = int(now - ka) if isinstance(ka, (int, float)) and ka > 0 else None
        # Unknown values are left OUT, never null: the same JSON fields reach the Wazuh indexer
        # (OPA decision log, zt-sync log), where `posture` is mapped as an object and a null
        # string is rejected (mapper_parsing_exception, the alert is lost). OPA treats a
        # missing posture exactly like null: "no posture data", fail-closed.
        opa_input = {"agent": agent, "posture": posture_for(state.get(agent)), "posture_age_s": age}
        opa_input = {k: v for k, v in opa_input.items() if v is not None}
        try:
            out.append((agent, dev, decide(opa_input), opa_input))
        except Exception as e:  # OPA down: fail closed for additions
            out.append((agent, dev, {"error": f"{type(e).__name__}: {e}"}, opa_input))
    return out


DEFAULT_HOLD_FILE = "/var/lib/zt-sync/holds.json"


def active_holds(path, now):
    """Revocation holds written by the response engine: {ziti_identity: {"until": epoch, "rule": id}}.
    While a hold is active the sync never gives #compliant back, even if posture is healthy:
    after S1 (stolen password) the DEVICE is fine but the USER must not get access back at once."""
    data = load_json(path, {}) if path else {}
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items()
            if isinstance(v, dict) and isinstance(v.get("until"), (int, float)) and v["until"] > now}


def cycle(cfg, mapping, state, cursor, client_factory, decide=None, now=None, log=None):
    now = now or time.time()
    tail_alerts(state, cursor, cfg["alerts_file"])
    alive = keepalives(cfg["wdb_socket"])
    decide = decide or (lambda inp: opa_decide(cfg["opa_url"], inp))
    results = evaluate(mapping, state, alive, now, decide)
    holds = active_holds(cfg.get("hold_file", DEFAULT_HOLD_FILE), now)

    events = []
    client = None
    last_err = cursor.setdefault("last_error", {})

    def error(ev, agent, msg):
        # log an error only when it changes, not every cycle (no alert flood)
        if last_err.get(agent) != msg:
            last_err[agent] = msg
            ev.update(event="error", error=msg)
            events.append(ev)

    try:
        for agent, dev, dec, opa_input in results:
            ev = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                  "engine": ENGINE, "agent": agent, "target_user": dev.get("user"),
                  "ziti_identity": dev.get("ziti_identity")}
            ev.update({k: opa_input[k] for k in ("posture", "posture_age_s") if k in opa_input})
            if "error" in dec:
                error(ev, agent, "opa: " + dec["error"].split(":")[0])
                continue
            want = bool(dec["compliant"])
            hold = holds.get(dev.get("ziti_identity"))
            if want and hold:
                want = False
                until = datetime.fromtimestamp(hold["until"], timezone.utc).isoformat(timespec="seconds")
                dec = dict(dec, compliant=False,
                           reasons=list(dec.get("reasons", [])) + [f"revocation hold until {until} (rule {hold.get('rule')})"])
            prev = cursor.setdefault("last", {}).get(agent)
            try:
                if client is None:
                    client = client_factory()
                change = set_compliant(client, dev["ziti_identity"], cfg.get("attribute", "compliant"), want)
            except Exception as e:
                error(ev, agent, "ziti: " + str(e))
                continue
            last_err.pop(agent, None)
            cursor["last"][agent] = want
            if change or prev is None or prev != want or (hold and cursor.setdefault("held", {}).get(agent) != hold.get("until")):
                if hold:
                    cursor.setdefault("held", {})[agent] = hold.get("until")
                ev.update(event="compliant" if want else "non_compliant", change=change or "none",
                          reasons=dec.get("reasons", []), warnings=dec.get("warnings", []),
                          exemptions=dec.get("exemptions_applied", []))
                events.append(ev)
    finally:
        if client is not None and hasattr(client, "close"):
            client.close()
    if log:
        for ev in events:
            log(ev)
    return events


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return default


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f)
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="posture -> OPA -> Ziti #compliant")
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--once", action="store_true", help="run one cycle and exit")
    args = ap.parse_args(argv)
    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)

    saved = load_json(cfg["state_file"], None)
    if saved is None:
        state, cursor = {}, {}
        n = bootstrap(state, os.path.dirname(cfg["alerts_file"]))
        st = os.stat(cfg["alerts_file"])
        cursor.update(inode=st.st_ino, offset=st.st_size)  # archives already include today's file
        print(f"bootstrap: {n} posture results from archives", flush=True)
    else:
        state, cursor = saved["state"], saved["cursor"]

    def log(ev):
        with open(cfg["log_file"], "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, separators=(",", ":")) + "\n")

    def factory():
        z = cfg["ziti"]
        c = ZitiClient(z["mgmt_url"], z["identity_file"], cfg.get("http_timeout_s", 10))
        c.login()
        return c

    while True:
        with open(cfg["mapping_file"], encoding="utf-8") as f:
            mapping = yaml.safe_load(f) or {}
        try:
            cycle(cfg, mapping, state, cursor, factory, log=log)
        except Exception as e:
            log({"timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                 "engine": ENGINE, "event": "error", "error": f"cycle: {type(e).__name__}: {e}"})
        save_json(cfg["state_file"], {"state": state, "cursor": cursor})
        if args.once:
            return 0
        time.sleep(cfg.get("interval_s", 30))


if __name__ == "__main__":
    sys.exit(main())
