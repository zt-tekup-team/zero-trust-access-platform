"""Build the evidence pack from raw command captures.

  evidence/raw/*.txt   sections "=====<NAME>" captured over SSH from the lab machines
  -> evidence/<part>/<NAME>.txt   sanitized text (for the report appendix)
  -> evidence/<part>/<NAME>.png   terminal-style card rendered by headless Edge (slides, report)

Sanitizing (project rule: no secret in any evidence file): JWT/bearer tokens, private keys, secrets and e-mail
addresses are masked before anything is written. Run:  python evidence/tools/make_evidence.py
"""
import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

TITLES = {
    "BF-01_sso-redirects": "BF-01 SSO: every app delegates login to Keycloak (OIDC)",
    "BF-06_ziti-services": "BF-06 Dark services: apps published only inside the Ziti overlay",
    "BF-06_ports-before-step7": "BF-06 Keycloak VM listening ports (before step 7 removes 3000-3002)",
    "BF-06_dark-services-scan": "BF-06 Dark services: scan from a non-enrolled machine finds no app",
    "BF-07_ziti-identities": "BF-07 Every device and service has a cryptographic Ziti identity",
    "BF-08_db-mtls": "BF-08 mTLS between the apps and their databases",
    "BF-08_db-certificates": "BF-08 Database certificates issued by the lab step-ca",
    "BF-08_step-ca": "BF-08 step-ca: the lab certificate authority",
    "BF-09_ziti-service-policies": "BF-09 Micro-segmentation: Dial needs #group AND #compliant",
    "BF-10_opa-tests": "BF-10 Policy as code: OPA unit tests",
    "BF-10_opa-decisions": "BF-10 OPA compliance decisions (fail-closed, logged)",
    "BF-11_posture-windows": "BF-11 Device posture: Windows host (osquery)",
    "BF-11_posture-linux": "BF-11 Device posture: demo laptop bob-laptop (osquery)",
    "BF-12_wazuh-agents": "BF-12 Wazuh agents: one per machine",
    "BF-12_custom-rules": "BF-12 Zero Trust detection ruleset in Wazuh",
    "BF-12_correlated-alerts": "BF-12 Identity, access and posture alerts in one place",
    "BF-13_revocations": "BF-13 Automatic revocation by the response engine",
    "BF-14_ntfy-notifications": "BF-14 Admin notifications (ntfy push)",
    "BF-15_access-decisions": "BF-15 Access granted / denied / revoked (data behind the dashboard)",
    "S1_stolen-password": "S1 Stolen password: right password, wrong OTP",
    "S2_brute-force": "S2 Brute force against Keycloak (live replay)",
    "S3_scan": "S3 Port scan against the Keycloak VM",
    "S4_db-probe": "S4 Lateral movement: direct database access attempt",
    "S5_firewall-off": "S5 Firewall disabled -> access revoked",
    "S5_live-replay": "S5 live replay on the demo laptop: < 30 s to revoke, 17 s to restore",
    "S5_overlay-access-cut": "S5 through the overlay: firewall off -> gitea.ziti unreachable -> back by itself",
    "S1_live": "S1 live: right password + wrong OTP -> bob revoked everywhere in 6.7 s",
    "BF-14_ai-advisory": "AI enrichment live: Groq advisory for the S1 alert (0.79 s, advisory only)",
    "S2_live-replay": "S2 live replay: 6 wrong passwords against the Keycloak login form",
}


def part_of(name):
    if name.startswith("S"):
        return "scenarios"
    n = int(name[3:5])
    return "part1-identity" if n <= 5 else "part2-network" if n <= 10 else "part3-monitoring"


# --------------------------------------------------------------------------- sanitizing
SANITIZERS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "[private key removed]"),
    (re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), "[token removed]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]{16,}"), r"\1[token removed]"),
    (re.compile(r"(?i)((client_secret|password|api_key|secret|token)\"?\s*[:=]\s*\"?)[^\s\",}]{6,}"), r"\1[removed]"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[e-mail hidden]"),
]


def sanitize(text):
    for rx, rep in SANITIZERS:
        text = rx.sub(rep, text)
    return text.replace("\\$", "$")


# --------------------------------------------------------------------------- alerts
def fmt_alert(a):
    r, d = a["rule"], a.get("data") or {}
    ts = a["timestamp"][:19].replace("T", " ")
    head = f"{ts}  [{r['id']} lvl {r['level']:>2}] {a['agent']['name']:<13} {r['description']}"
    keys = ["srcip", "dstip", "dstport", "dstuser", "kc_type", "kc_client", "kc_error", "target_user",
            "ziti_identity", "event", "change", "reasons", "latency_s", "scope", "hold_until"]
    det = []
    for k in keys:
        v = d.get(k)
        if v not in (None, "", []):
            det.append(f"{k}={v if not isinstance(v, (list, dict)) else json.dumps(v)}")
    if isinstance(d.get("osquery"), dict):
        det.append("osquery " + d["osquery"].get("name", "") + " " + json.dumps(d["osquery"].get("columns")))
    if isinstance(d.get("actions"), dict):
        act = d["actions"]
        z = "; ".join(f"{x.get('identity')}: {x.get('result')}" for x in act.get("ziti") or [])
        det.append(f"keycloak_logout={act.get('keycloak_logout')} | ziti: {z} | notify={act.get('notify')}")
    if isinstance(d.get("result"), dict):
        det.append(f"compliant={d['result'].get('compliant')} reasons={d['result'].get('reasons')}")
    return head + ("\n      " + "  ".join(det) if det else "")


def alerts_section(alerts, ids, intro, cause=None):
    rows = [a for a in alerts if a["rule"]["id"] in ids
            and (cause is None or a["rule"]["id"] != "100400" or (a.get("data") or {}).get("rule_id") == cause)]
    rows.sort(key=lambda a: a["timestamp"])
    out = [intro, ""] + [fmt_alert(a) for a in rows]
    if not rows:
        out.append("(no alert of these rules in the retained logs yet)")
    return "\n".join(out)


# --------------------------------------------------------------------------- rendering
CSS = """
body{margin:0;background:#0f141a;font-family:'Segoe UI',system-ui,sans-serif}
.card{margin:22px;border-radius:12px;background:#161b22;border:1px solid #2d333b;overflow:hidden;
      box-shadow:0 8px 30px rgba(0,0,0,.45)}
.bar{display:flex;align-items:center;gap:8px;padding:11px 16px;background:#1f2630;border-bottom:1px solid #2d333b}
.dot{width:12px;height:12px;border-radius:50%}.r{background:#ff5f56}.y{background:#ffbd2e}.g{background:#27c93f}
.title{color:#e6edf3;font-weight:600;font-size:16px;margin-left:10px}
.host{margin-left:auto;color:#7d8590;font-size:12.5px}
pre{margin:0;padding:16px 20px 18px;color:#c9d1d9;font:13.5px/1.5 'Cascadia Mono',Consolas,monospace;white-space:pre-wrap;word-break:break-word}
.cmd{color:#7ee787}.cmt{color:#8b949e}.ok{color:#56d364;font-weight:600}.bad{color:#ff7b72;font-weight:600}
.hi{color:#ffa657}.foot{padding:8px 16px;color:#7d8590;font-size:12px;border-top:1px solid #2d333b}
"""


def colorize(line):
    e = html.escape(line)
    if line.startswith("$ "):
        return f'<span class="cmd">{e}</span>'
    if line.startswith("#") or line.startswith("("):
        return f'<span class="cmt">{e}</span>'
    e = re.sub(r"\b(PASS|ok|OK|True|active|Active|compliant=True|\"compliant\": true|TLSv1\.3|Running)\b",
               r'<span class="ok">\1</span>', e)
    e = re.sub(r"\b(FAIL|FATAL|refused|rejects|reject|False|compliant=False|\"compliant\": false|denied|Poor|NOT compliant)\b",
               r'<span class="bad">\1</span>', e)
    e = re.sub(r"\[(1\d{5}) lvl", r'[<span class="hi">\1</span> lvl', e)
    return e


def render(name, text, host, out_dir):
    title = TITLES.get(name, name)
    body = "\n".join(colorize(l) for l in text.splitlines())
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M UTC%z")
    page = (f"<!doctype html><meta charset='utf-8'><style>{CSS}</style><div class='card'><div class='bar'>"
            f"<span class='dot r'></span><span class='dot y'></span><span class='dot g'></span>"
            f"<span class='title'>{html.escape(title)}</span><span class='host'>{html.escape(host)}</span></div>"
            f"<pre>{body}</pre><div class='foot'>Zero Trust Access Platform - TEK-UP - captured {stamp} - "
            f"real output, secrets masked</div></div>")
    hp = os.path.join(out_dir, name + ".html")
    with open(hp, "w", encoding="utf-8") as f:
        f.write(page)
    lines = sum(max(1, len(l) // 150 + 1) for l in text.splitlines())
    height = 150 + int(lines * 20.5)
    png = os.path.join(out_dir, name + ".png")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1.5",
                    f"--window-size=1400,{height}", f"--screenshot={png}", "file:///" + hp.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    os.remove(hp)
    return png


# --------------------------------------------------------------------------- main
def sections(path):
    cur, buf, out = None, [], {}
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if line.startswith("====="):
                if cur:
                    out[cur] = buf
                cur, buf = line[5:].strip(), []
            elif cur:
                buf.append(line)
    if cur:
        out[cur] = buf
    return out


HOSTS = {"ziti": "ziti VM (Member 2)", "wazuh": "wazuh VM (Youssef)", "keycloak": "keycloak VM (Member 1)",
         "posture": "Windows host + bob-laptop", "ntfy": "ntfy.sh", "s2-replay": "wazuh VM -> keycloak",
         "opa-test": "ziti VM (Member 2)", "s5-replay": "bob-laptop -> wazuh -> ziti/keycloak", "s5-overlay": "bob-laptop (Ziti tunnel)", "bf06-scan": "wazuh VM (not enrolled) -> keycloak VM", "s1-live": "bob-laptop -> keycloak -> wazuh -> ziti", "ai-live": "wazuh VM -> Groq API -> ntfy"}


def main():
    made = []
    alerts, engine, sync = [], [], []
    texts = {}
    for fn in sorted(os.listdir(RAW)):
        if not fn.endswith(".txt"):
            continue
        base = fn[:-4]
        host = HOSTS.get(base, base)
        secs = sections(os.path.join(RAW, fn))
        if not secs:  # whole file is one capture
            name = {"opa-test": "BF-10_opa-tests", "s2-replay": "S2_live-replay", "s5-replay": "S5_live-replay", "s5-overlay": "S5_overlay-access-cut", "bf06-scan": "BF-06_dark-services-scan", "s1-live": "S1_live", "ai-live": "BF-14_ai-advisory"}.get(base)
            if name:
                with open(os.path.join(RAW, fn), encoding="utf-8-sig") as f:
                    texts[name] = (f.read().rstrip(), host)
            continue
        for name, lines in secs.items():
            if name == "ALERTS":
                alerts += [json.loads(l)["a"] for l in lines if l.startswith("{")]
            elif name == "ENGINE":
                engine += [json.loads(l) for l in lines if l.startswith("{")]
            elif name == "SYNC":
                sync += [json.loads(l) for l in lines if l.startswith("{")]
            elif not (name == "BF-10_opa-tests" and "BF-10_opa-tests" in texts):
                texts[name] = ("\n".join(lines).rstrip(), host)

    wz = "wazuh VM (Youssef)"
    if alerts:
        A = lambda ids, intro, cause=None: alerts_section(alerts, ids, intro, cause)
        texts["S2_brute-force"] = (A({"100242", "100302"}, "# Wazuh alerts: each failed login (100242) and the frequency rule (100302: 5 in 2 min, same user)"), wz)
        texts["S3_scan"] = (A({"100311", "100310"}, "# keycloak VM kernel log (log-only iptables chain ZT-PROBE) -> Wazuh: probes (100311) -> scan (100310: 8 ports in 60 s, same source)"), wz)
        texts["S4_db-probe"] = (A({"100320"}, "# A tailnet host tried to reach a database port (5432) on the keycloak VM directly -> 100320"), wz)
        texts["S5_firewall-off"] = (A({"100210", "100400"}, "# osquery reports firewall not Good (100210, level 12) -> active response -> engine revokes (100400)", "100210"), wz)
        texts["S1_stolen-password"] = (A({"100247", "100301", "100400"}, "# Right password + wrong OTP (100247) twice in 5 min for the same Keycloak user id -> 100301 -> engine (100400)", "100301"), wz)
        texts["BF-15_access-decisions"] = (A({"100230", "100231", "100400"}, "# zt-sync (posture -> OPA -> Ziti #compliant): granted 100230, denied 100231; engine revocations 100400"), wz)
        texts["BF-12_correlated-alerts"] = (A({"100241", "100242", "100235", "100230", "100231", "100210", "100310", "100400"},
                                              "# One SIEM, three sources: Keycloak (identity), Ziti/OPA (access), osquery (posture)"), wz)
    if engine:
        out = ["$ grep '\"event\":\"revocation\"' /var/ossec/logs/zt-response.json   (response engine log)", ""]
        for e in engine:
            act = e.get("actions", {})
            out.append(f"{e['timestamp'][:19]}  rule {e['rule_id']}  user={e.get('target_user')}  scope={e.get('scope')}  "
                       f"latency_s={e.get('latency_s')}")
            out.append(f"      {e.get('rule_description')}")
            out.append(f"      keycloak_logout: {act.get('keycloak_logout')}")
            for z in act.get("ziti") or []:
                out.append(f"      ziti {z.get('identity')}: {z.get('result')}")
            out.append(f"      notify: {act.get('notify')}" + (f"   hold_until: {e['hold_until']}" if e.get("hold_until") else ""))
        texts["BF-13_revocations"] = ("\n".join(out), wz)

    svc = dict(re.findall(r"service (\S+)\s+id=(\S+)", texts.get("BF-06_ziti-services", ("", ""))[0]))
    for name, (text, host) in sorted(texts.items()):
        for sname, sid in svc.items():
            text = text.replace("@" + sid, "@" + sname)
        text = sanitize(text)
        d = os.path.join(ROOT, part_of(name))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(text + "\n")
        made.append(render(name, text, host, d))
    for p in made:
        print(os.path.relpath(p, ROOT))


if __name__ == "__main__":
    sys.exit(main())
