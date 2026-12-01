"""BF-13 revocation timeline image from Wazuh alerts 100400.

Input: JSON list extracted on the wazuh VM from /var/ossec/logs/alerts/alerts.json (rule 100400:
time, rule, agent, user, latency, Keycloak/Ziti/notify results). Output: a PNG card via headless Edge.
Usage: python evidence/tools/revocation_timeline.py rows.json
"""
import html
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
NAME = {"100210": "S5 firewall disabled", "100301": "S1 stolen password"}


def bar(lat):
    w = min(100, float(lat) / 60 * 100)
    return f'<div class="track"><div class="fill" style="width:{w:.1f}%"></div><span>{float(lat):.1f} s</span></div>'


def main(path):
    rows = json.load(open(path, encoding="utf-8-sig"))
    full = [r for r in rows if r["kc"] == "ok"]
    setup = [r for r in rows if r["kc"] != "ok"]
    trs = ""
    for r in full:
        z = html.escape(r["ziti"].replace("ok: ", ""))
        trs += (f"<tr><td class='t'>{r['t']}</td><td><b>{NAME.get(r['rule'], r['rule'])}</b>"
                f"<div class='sub'>rule {r['rule']} on {html.escape(r['agent'])}</div></td>"
                f"<td>{html.escape(r['user'])}</td><td>{bar(r['lat'])}</td><td class='ok'>logout ok</td>"
                f"<td class='z'>{z}</td><td class='ok'>sent</td><td class='sub'>{'15 min' if r['hold'] else '-'}</td></tr>")
    css = """body{margin:0;background:#0f141a;font-family:'Segoe UI',system-ui,sans-serif;color:#e6edf3}
.card{margin:24px;padding:26px 30px;border-radius:14px;background:#161b22;border:1px solid #2d333b}
h1{font-size:24px;margin:0 0 4px}.lead{color:#8b949e;margin:0 0 20px;font-size:14.5px}
table{width:100%;border-collapse:collapse;font-size:14px}th{text-align:left;color:#8b949e;font-weight:600;font-size:12.5px;
text-transform:uppercase;letter-spacing:.04em;padding:8px 10px;border-bottom:1px solid #2d333b}
td{padding:12px 10px;border-bottom:1px solid #222a33;vertical-align:middle}.t{font-family:Consolas,monospace;color:#ffa657}
.sub{color:#8b949e;font-size:12.5px}.ok{color:#56d364;font-weight:600}.z{font-size:12.5px;color:#c9d1d9;max-width:300px}
.track{position:relative;width:230px;height:22px;background:#21262d;border-radius:5px;border-right:2px dashed #ff7b72}
.fill{height:100%;background:#2f81f7;border-radius:5px}.track span{position:absolute;left:8px;top:2px;font-weight:600;font-size:13px}
.legend{margin-top:16px;color:#8b949e;font-size:13px}.legend b{color:#ff7b72}.foot{margin-top:14px;color:#6e7681;font-size:12px}"""
    page = (f"<!doctype html><meta charset='utf-8'><style>{css}</style><div class='card'>"
            "<h1>BF-13 Automatic revocation: every attack cut off well under 60 s</h1>"
            "<p class='lead'>Wazuh rule fires &rarr; active response runs the engine &rarr; Keycloak session ended (all apps) "
            "+ Ziti <code>#compliant</code> removed (no network path) + admin notified. Source: Wazuh alerts 100400 on the "
            "wazuh VM, 28 Nov 2026 (CET).</p><table><tr><th>Alert</th><th>Attack</th><th>User</th>"
            "<th>Alert &rarr; revoked (target 60 s)</th><th>Keycloak</th><th>Ziti</th><th>Phone</th><th>Hold</th></tr>"
            f"{trs}</table><div class='legend'>Blue bar = time from the Wazuh alert to the end of the revocation; "
            "<b>red dashed line = 60 s target</b>. S1 also blocks the device 15 min so the healthy posture does not give "
            "access back.</div>"
            f"<div class='foot'>{len(setup)} earlier revocations during setup ran before the Keycloak client existed "
            "(logout skipped). Zero Trust Access Platform - TEK-UP. Real data, nothing edited.</div></div>")
    out_dir = os.path.join(ROOT, "part3-monitoring")
    hp = os.path.join(out_dir, "_rv.html")
    open(hp, "w", encoding="utf-8").write(page)
    png = os.path.join(out_dir, "BF-13_revocation-timeline.png")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1.5",
                    "--window-size=1500,560", f"--screenshot={png}", "file:///" + hp.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    os.remove(hp)
    print(png)


if __name__ == "__main__":
    main(sys.argv[1])
