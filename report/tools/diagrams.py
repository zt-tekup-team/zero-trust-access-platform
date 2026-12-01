"""Architecture and flow diagrams for the report and the slides (SVG -> PNG with headless Edge).

Logos: report/diagrams/icons/*.png (official project logos, used to name the tools).
Usage: python report/tools/diagrams.py   (writes report/diagrams/*.svg and *.png)
"""
import base64
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "diagrams")
ICONS = os.path.join(OUT, "icons")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

INK = "#1b2733"
MUTED = "#5b6b7a"
LINE = "#c9d3dd"
TEAL = "#0f7c80"      # Ziti / data plane
BLUE = "#2563a8"      # identity
ORANGE = "#c26a12"    # monitoring / response
GREEN = "#2f7d32"     # policy / PKI
RED = "#b3261e"
PURPLE = "#6b3fa0"   # AI (advisory)
FONT = "Segoe UI, Arial, sans-serif"
_cache = {}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def icon(name, x, y, size):
    if name not in _cache:
        with open(os.path.join(ICONS, name + ".png"), "rb") as f:
            _cache[name] = base64.b64encode(f.read()).decode()
    return (f'<image x="{x}" y="{y}" width="{size}" height="{size}" preserveAspectRatio="xMidYMid meet" '
            f'href="data:image/png;base64,{_cache[name]}"/>')


def box(x, y, w, h, title, sub="", fill="#ffffff", stroke=LINE, size=17, ic=None, isz=None, center=False):
    """Rounded box; with icons the text is left-aligned next to them."""
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>'
    lines = [title] + (sub.split("\n") if sub else [])
    total = 22 + 18 * (len(lines) - 1)
    ty = y + h / 2 - total / 2 + 16
    if ic and not center:
        icons = ic if isinstance(ic, (list, tuple)) else [ic]
        isz = isz or min(44, h - 22)
        for k, n in enumerate(icons):
            out += icon(n, x + 14 + k * (isz + 6), y + h / 2 - isz / 2, isz)
        tx, anchor = x + 14 + len(icons) * (isz + 6) + 8, "start"
    else:
        tx, anchor = x + w / 2, "middle"
    out += f'<text x="{tx}" y="{ty}" text-anchor="{anchor}" font-size="{size}" font-weight="700" fill="{INK}">{esc(title)}</text>'
    for i, l in enumerate(lines[1:]):
        out += f'<text x="{tx}" y="{ty + 21 + 18 * i}" text-anchor="{anchor}" font-size="13.5" fill="{MUTED}">{esc(l)}</text>'
    return out


def group(x, y, w, h, label, sub, color):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{color}" fill-opacity="0.05" '
            f'stroke="{color}" stroke-width="1.8" stroke-dasharray="7 5"/>'
            f'<text x="{x + 18}" y="{y + 28}" font-size="18" font-weight="700" fill="{color}">{esc(label)}</text>'
            f'<text x="{x + w - 18}" y="{y + 28}" text-anchor="end" font-size="13.5" fill="{MUTED}">{esc(sub)}</text>')


def path(d, color, width=2.6, dash=None):
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{da} '
            f'marker-end="url(#a{color[1:]})" stroke-linejoin="round"/>')


def badge(x, y, n, color):
    return (f'<circle cx="{x}" cy="{y}" r="13" fill="{color}" stroke="#fff" stroke-width="2"/>'
            f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-size="14" font-weight="700" fill="#fff">{n}</text>')


def svg(w, h, body):
    markers = "".join(
        f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in (TEAL, BLUE, ORANGE, GREEN, RED, MUTED, PURPLE))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}"><defs>{markers}</defs><rect width="{w}" height="{h}" fill="#ffffff"/>{body}</svg>')


def architecture():
    b = []
    b.append(f'<text x="30" y="46" font-size="27" font-weight="700" fill="{INK}">Zero Trust Access Platform: deployed architecture</text>')
    b.append(f'<text x="30" y="72" font-size="15" fill="{MUTED}">Three home PCs linked by a Tailscale mesh used only as lab cabling. OpenZiti is the security boundary: no application has an open port.</text>')
    b.append(group(30, 135, 490, 700, "Monitoring PC (Youssef)", "Part 3", ORANGE))
    b.append(group(555, 135, 490, 700, "Identity PC (Jesser)", "Part 1", BLUE))
    b.append(group(1080, 135, 490, 700, "Network PC (Yassine)", "Part 2", GREEN))
    # monitoring PC
    b.append(box(50, 180, 450, 165, "bob-laptop VM (employee device)",
                 "Ubuntu 24.04 desktop, Firefox\nziti-edge-tunnel: identity bob-laptop (#dev)\nosquery posture + Wazuh agent", fill="#fff7ee", stroke=ORANGE, ic=["ubuntu", "openziti"], isz=40))
    b.append(box(50, 370, 450, 235, "wazuh VM (SIEM + response)",
                 "Wazuh 4.14 manager, indexer, dashboard\n27 custom rules (S1 to S5)\nzt-response engine (active response)\nzt-sync: posture -> OPA -> #compliant\nai_enrich: alert -> Groq -> advice", fill="#fff7ee", stroke=ORANGE, ic=["wazuh", "python"], isz=44))
    b.append(f'<rect x="50" y="628" width="215" height="92" rx="10" fill="#f4eefb" stroke="{PURPLE}" stroke-width="1.8" stroke-dasharray="6 4"/>')
    b.append(f'<text x="157" y="652" text-anchor="middle" font-size="15.5" font-weight="700" fill="{PURPLE}">Groq API (internet)</text>')
    b.append(f'<text x="157" y="673" text-anchor="middle" font-size="12.5" fill="{MUTED}">LLM gpt-oss-120b</text>')
    b.append(f'<text x="157" y="691" text-anchor="middle" font-size="12.5" fill="{MUTED}">summary, cause, actions</text>')
    b.append(f'<text x="157" y="709" text-anchor="middle" font-size="12.5" font-style="italic" fill="{PURPLE}">advisory only</text>')
    b.append(box(285, 628, 215, 92, "Admin phone", "ntfy: revocations\n+ AI advisories", stroke=ORANGE, size=15.5, ic="ntfy", isz=34))
    b.append(box(50, 742, 450, 70, "Windows 11 host", "osquery + Wazuh agent (second device)", stroke=ORANGE, ic=["windows", "osquery"], isz=38))
    # identity PC
    b.append(box(575, 180, 450, 75, "Keycloak 26 (HTTPS 443)", "realm zerotrust: OIDC SSO, TOTP MFA, groups", fill="#eef4fb", stroke=BLUE, ic="keycloak"))
    b.append(box(575, 275, 215, 70, "router2 :3022", "edge router (mTLS)", fill="#e9f6f6", stroke=TEAL, ic="openziti", isz=38, size=16))
    b.append(box(810, 275, 215, 70, "ziti-host", "pc1-apps (bind)", fill="#e9f6f6", stroke=TEAL, ic="openziti", isz=38, size=16))
    b.append(f'<rect x="575" y="365" width="450" height="200" rx="12" fill="#f7f9fb" stroke="{LINE}"/>')
    b.append(icon("docker", 588, 371, 20))
    b.append(f'<text x="614" y="386" font-size="13.5" fill="{MUTED}">Docker network, no published app ports</text>')
    for i, (n, s, ic) in enumerate((("Gitea", "code", "gitea"), ("Grafana", "metrics", "grafana"), ("Wiki.js", "docs", "wikijs"))):
        b.append(box(590 + i * 145, 398, 130, 62, n, s, stroke=BLUE, size=15, ic=ic, isz=30))
    b.append(box(590, 480, 205, 70, "keycloak-db", "Postgres, mTLS only", stroke=GREEN, size=15, ic="postgresql", isz=36))
    b.append(box(805, 480, 205, 70, "wiki-db", "Postgres, mTLS only", stroke=GREEN, size=15, ic="postgresql", isz=36))
    b.append(box(575, 585, 450, 60, "Wazuh agent", "Keycloak events + scan / DB probe log", fill="#fff7ee", stroke=ORANGE, size=15, ic="wazuh", isz=34))
    # network PC
    b.append(box(1100, 180, 450, 85, "OpenZiti controller v2.0.8", "identities, services, Dial/Bind policies", fill="#e9f6f6", stroke=TEAL, ic="openziti", isz=50))
    b.append(box(1100, 285, 450, 65, "router1 :3022", "edge router (public)", fill="#e9f6f6", stroke=TEAL, ic="openziti", isz=40))
    b.append(box(1100, 370, 450, 70, "step-ca", "private CA for the database certificates", fill="#eff7ef", stroke=GREEN, ic="stepca", isz=42))
    b.append(box(1100, 460, 450, 70, "Open Policy Agent", "Rego compliance policy, 13 tests, decision log", fill="#eff7ef", stroke=GREEN, ic="opa", isz=46))
    b.append(box(1100, 550, 450, 60, "Wazuh agent", "Ziti events + OPA decisions", fill="#fff7ee", stroke=ORANGE, size=15, ic="wazuh", isz=34))
    # tailnet
    b.append(f'<rect x="30" y="860" width="1540" height="46" rx="12" fill="#f1f3f5" stroke="{LINE}"/>')
    b.append(icon("tailscale", 470, 869, 28))
    b.append(f'<text x="510" y="889" font-size="15" fill="{MUTED}">Tailscale WireGuard mesh between the PCs (underlay only; it grants no access to the apps)</text>')
    # flows
    b.append(path("M500,300 L573,310", TEAL, 3.4))
    b.append(badge(546, 322, 1, TEAL))
    b.append(path("M790,310 L808,310", TEAL, 3.0))
    b.append(path("M917,345 L917,396", TEAL, 3.0))
    b.append(badge(940, 372, 2, TEAL))
    b.append(path("M500,205 L573,215", BLUE, 2.6, "7 5"))
    b.append(badge(536, 192, 3, BLUE))
    b.append(path("M275,180 L275,112 L1325,112 L1325,178", TEAL, 2.2, "3 5"))
    b.append(path("M1025,300 L1062,300 L1062,222 L1098,222", TEAL, 2.2, "3 5"))
    b.append(badge(800, 112, 4, TEAL))
    b.append(path("M1100,580 L1066,580 L1066,822 L536,822 L536,512 L502,512", ORANGE, 2.4))
    b.append(path("M575,615 L548,615 L548,540 L502,540", ORANGE, 2.4))
    b.append(path("M275,345 L275,368", ORANGE, 2.4))
    b.append(path("M275,742 L275,607", ORANGE, 2.4))
    b.append(badge(800, 822, 5, ORANGE))
    b.append(path("M50,420 L40,420 L40,96 L1586,96 L1586,495 L1552,495", GREEN, 2.4))
    b.append(path("M1586,222 L1552,222", GREEN, 2.4))
    b.append(badge(1100, 96, 6, GREEN))
    b.append(path("M500,470 L512,470 L512,250 L573,250", RED, 2.4))
    b.append(path("M400,605 L400,626", RED, 2.4))
    b.append(badge(424, 616, 7, RED))
    b.append(path("M140,605 L140,626", PURPLE, 2.4, "5 4"))
    b.append(path("M175,628 L175,607", PURPLE, 2.4, "5 4"))
    b.append(badge(110, 616, 9, PURPLE))
    b.append(badge(512, 400, 7, RED))
    b.append(path("M1100,405 L1050,405 L1050,515 L1012,515", GREEN, 2.4, "6 4"))
    b.append(badge(1050, 460, 8, GREEN))
    items = [(1, TEAL, "App traffic: Ziti mTLS overlay, bob-laptop -> router2"), (2, TEAL, "router2 -> ziti-host -> app, on the identity PC"),
             (3, BLUE, "Login: OIDC redirect to Keycloak, password + TOTP"), (4, TEAL, "Control plane: Ziti identity and policy checks"),
             (5, ORANGE, "Logs and posture to Wazuh (4 agents)"), (6, GREEN, "zt-sync: OPA decision, then add/remove #compliant"),
             (7, RED, "Response: Keycloak logout, Ziti revoke, ntfy"), (8, GREEN, "step-ca certificates for app <-> DB mTLS"),
             (9, PURPLE, "AI advisory: alert (as data) to Groq, advice back, sent to the phone; never in the revocation path")]
    for i, (n, c, t) in enumerate(items):
        x = 50 + (i % 4) * 385
        y = 940 + (i // 4) * 34
        b.append(badge(x, y, n, c))
        b.append(f'<text x="{x + 22}" y="{y + 5}" font-size="14" fill="{INK}">{esc(t)}</text>')
    return svg(1600, 1040, "".join(b))


def response_loop():
    b = []
    b.append(f'<text x="30" y="46" font-size="27" font-weight="700" fill="{INK}">Detection and automatic response loop</text>')
    b.append(f'<text x="30" y="72" font-size="15" fill="{MUTED}">Every signal ends in Wazuh; critical rules trigger the response engine; the engine logs back to Wazuh, so every revocation is itself an alert.</text>')
    srcs = [("Keycloak events", "login, wrong OTP, lockout", BLUE, "keycloak"), ("osquery posture", "firewall, updates, encryption", ORANGE, "osquery"),
            ("Network probe log", "closed ports, DB port 5432", ORANGE, "ubuntu"), ("Ziti + OPA logs", "sessions, decisions", GREEN, ["openziti", "opa"])]
    for i, (t, s, c, ic) in enumerate(srcs):
        b.append(box(30, 115 + i * 95, 270, 75, t, s, stroke=c, size=16, ic=ic, isz=34))
        b.append(path(f"M300,{152 + i * 95} L340,{152 + i * 95} L340,295 L372,295", MUTED, 2))
    b.append(box(375, 210, 300, 170, "Wazuh manager", "decoders + custom rules\ncorrelation: frequency,\nsame user, time window\nS1 100301  S2 100302\nS3 100310  S4 100320\nS5 100210", fill="#fff7ee", stroke=ORANGE, ic="wazuh", isz=46))
    b.append(path("M675,295 L735,295", RED, 3))
    b.append(f'<text x="705" y="282" text-anchor="middle" font-size="13" fill="{RED}">level 12</text>')
    b.append(box(738, 225, 262, 140, "zt-response", "Wazuh active response\nmapping: agent/user\n-> Ziti identities\nleast-privilege\ncredentials", fill="#fdeeee", stroke=RED, ic="python", isz=40))
    outs = [("Keycloak admin API", "end bob's SSO session (all apps)", BLUE, "keycloak"),
            ("Ziti management API", "remove #compliant: no path to any app", TEAL, "openziti"),
            ("Revocation hold (S1)", "15 min: sync may not re-grant", RED, "python"),
            ("ntfy push", "admin phone notified", ORANGE, "ntfy")]
    for i, (t, s, c, ic) in enumerate(outs):
        y = 105 + i * 92
        b.append(box(1065, y, 335, 72, t, s, stroke=c, size=16, ic=ic, isz=34))
        b.append(path(f"M1000,295 L1030,295 L1030,{y + 36} L1063,{y + 36}", RED, 2))
    b.append(path("M868,365 L868,470 L560,470 L560,382", ORANGE, 2.2, "6 4"))
    b.append(f'<text x="714" y="462" text-anchor="middle" font-size="13.5" fill="{ORANGE}">engine log -> alert 100400 "access revoked"</text>')
    b.append(box(1420, 175, 160, 230, "Measured", "S1: 6.7 s\nS5: 5.9 to 14.2 s\n(alert -> revoked)\n\nend to end S5:\nabout 30 s\ntarget: < 60 s", fill="#f1f8f1", stroke=GREEN, size=17))
    b.append(path("M450,380 L450,536 L1063,536", PURPLE, 2.2, "6 4"))
    b.append(f'<text x="700" y="527" text-anchor="middle" font-size="13.5" fill="{PURPLE}">every alert of level 10+ (Wazuh integration), in parallel</text>')
    b.append(f'<rect x="1065" y="500" width="335" height="72" rx="10" fill="#f4eefb" stroke="{PURPLE}" stroke-width="1.8"/>')
    b.append(f'<text x="1082" y="528" font-size="16" font-weight="700" fill="{PURPLE}">AI advisor: Groq LLM</text>')
    b.append(f'<text x="1082" y="550" font-size="13.5" fill="{MUTED}">summary + likely cause + actions -> ntfy</text>')
    b.append(f'<text x="1082" y="566" font-size="12" font-style="italic" fill="{PURPLE}">advisory only: never decides a revocation</text>')
    b.append(f'<rect x="30" y="600" width="1550" height="150" rx="14" fill="#eff7ef" fill-opacity="0.5" stroke="{GREEN}" stroke-dasharray="7 5"/>')
    b.append(f'<text x="50" y="630" font-size="18" font-weight="700" fill="{GREEN}">Continuous compliance (every 30 s, independent of alerts)</text>')
    steps = [("latest posture", "per device, from Wazuh", "wazuh"), ("OPA decision", "compliant? reasons", "opa"), ("hold active?", "from the engine", "python"),
             ("Ziti attribute", "#compliant added/removed", "openziti"), ("alert 100230/231", "granted / denied", "wazuh")]
    for i, (t, s, ic) in enumerate(steps):
        x = 60 + i * 305
        b.append(box(x, 650, 255, 78, t, s, stroke=GREEN, size=16, ic=ic, isz=34))
        if i:
            b.append(path(f"M{x - 50},689 L{x - 2},689", GREEN, 2.4))
    return svg(1600, 780, "".join(b))


def access_checks():
    b = []
    b.append(f'<text x="30" y="46" font-size="27" font-weight="700" fill="{INK}">One request, three independent checks</text>')
    b.append(f'<text x="30" y="72" font-size="15" fill="{MUTED}">bob opens http://gitea.ziti on bob-laptop. All three must pass; any one failing cuts access.</text>')
    b.append(box(30, 140, 190, 120, "bob", "group dev\non bob-laptop", fill="#f7f9fb", size=20, ic="firefox", isz=40))
    cards = [("1. Who are you?", "Keycloak (identity)", "password + TOTP code\ngroup -> app role\nlockout after 5 failures", BLUE, "#eef4fb", ["keycloak"]),
             ("2. Which device?", "OpenZiti (network)", "X.509 identity bob-laptop\nDial policy dial-gitea-dev\nAllOf(#dev, #compliant)", TEAL, "#e9f6f6", ["openziti"]),
             ("3. Is it healthy?", "osquery + Wazuh + OPA", "firewall on, updates on\ndisk encryption\nre-checked every 30 s", GREEN, "#eff7ef", ["osquery", "wazuh", "opa"])]
    for i, (t, who, s, c, f, ics) in enumerate(cards):
        x = 290 + i * 340
        b.append(f'<rect x="{x}" y="110" width="300" height="180" rx="14" fill="{f}" stroke="{c}" stroke-width="2"/>')
        for k, n in enumerate(ics):
            b.append(icon(n, x + 300 - 16 - 36 * (len(ics) - k), 244, 32))
        b.append(f'<text x="{x + 20}" y="146" font-size="20" font-weight="700" fill="{c}">{esc(t)}</text>')
        b.append(f'<text x="{x + 20}" y="172" font-size="14.5" font-weight="600" fill="{INK}">{esc(who)}</text>')
        for j, l in enumerate(s.split("\n")):
            b.append(f'<text x="{x + 20}" y="{204 + j * 24}" font-size="14.5" fill="{MUTED}">{esc(l)}</text>')
        b.append(path(f"M{x - 48},200 L{x - 4},200", MUTED, 2.6))
    b.append(path("M1310,200 L1352,200", MUTED, 2.6))
    b.append(box(1356, 140, 214, 120, "Gitea", "through the\nZiti overlay only", stroke=BLUE, size=20, ic="gitea", isz=40))
    b.append(f'<text x="800" y="335" text-anchor="middle" font-size="15" fill="{INK}">No step trusts the network: being "inside" the tailnet gives an attacker no app port, no name to resolve and no session.</text>')
    return svg(1600, 360, "".join(b))


def nist_model():
    b = []
    b.append(f'<text x="30" y="46" font-size="27" font-weight="700" fill="{INK}">Zero Trust logical components (NIST SP 800-207) as implemented</text>')
    b.append(f'<text x="30" y="72" font-size="15" fill="{MUTED}">The decision point is split from the enforcement point; data sources keep feeding the decision for the whole session.</text>')
    # control plane
    b.append(f'<rect x="420" y="100" width="760" height="190" rx="14" fill="#f3f6fa" stroke="{BLUE}" stroke-dasharray="7 5" stroke-width="1.6"/>')
    b.append(f'<text x="440" y="128" font-size="16" font-weight="700" fill="{BLUE}">Policy Decision Point (control plane)</text>')
    b.append(box(445, 145, 340, 120, "Policy Engine (PE)", "OPA: is the device compliant?\nWazuh rules: is this a risk event?", stroke=BLUE, size=17, ic=["opa", "wazuh"], isz=34))
    b.append(box(815, 145, 340, 120, "Policy Administrator (PA)", "zt-sync and zt-response:\nadd/remove #compliant, logout", stroke=BLUE, size=17, ic="python", isz=36))
    b.append(path("M785,205 L813,205", BLUE, 2.4))
    # data plane
    b.append(box(40, 360, 300, 110, "Subject", "bob on bob-laptop\n(Ziti identity, #dev)", fill="#f7f9fb", size=18, ic="firefox", isz=40))
    b.append(box(560, 350, 480, 130, "Policy Enforcement Points", "Keycloak login (identity)\nZiti tunneler, edge routers, ziti-host\n(network: Dial policies)", stroke=TEAL, size=18, ic=["keycloak", "openziti"], isz=38))
    b.append(box(1250, 360, 320, 110, "Resources", "Gitea, Grafana, Wiki.js\nand their databases", stroke=ORANGE, size=18, ic=["gitea", "grafana", "wikijs"], isz=28))
    b.append(path("M340,415 L556,415", TEAL, 2.8))
    b.append(path("M1040,415 L1246,415", TEAL, 2.8))
    b.append(f'<text x="448" y="404" text-anchor="middle" font-size="14" fill="{TEAL}">untrusted zone</text>')
    b.append(f'<text x="1148" y="404" text-anchor="middle" font-size="14" fill="{TEAL}">implicit trust zone</text>')
    b.append(path("M985,265 L985,346", RED, 2.4, "6 4"))
    b.append(f'<text x="995" y="315" font-size="14" fill="{RED}">grant / revoke</text>')
    b.append(path("M615,348 L615,269", BLUE, 2.4, "6 4"))
    b.append(f'<text x="605" y="315" text-anchor="end" font-size="14" fill="{BLUE}">session request</text>')
    # data sources
    srcs = [("ID management", "Keycloak events", "keycloak"), ("Device state", "osquery posture", "osquery"),
            ("SIEM", "Wazuh correlation", "wazuh"), ("PKI", "step-ca certificates", "stepca"), ("Activity logs", "Ziti and OPA logs", "openziti")]
    for i, (t, sub, ic) in enumerate(srcs):
        x = 40 + i * 308
        b.append(box(x, 540, 288, 80, t, sub, stroke=GREEN, size=16, ic=ic, isz=34))
    b.append(path("M40,520 L1532,520", GREEN, 2, "4 4"))
    b.append(f'<text x="800" y="510" text-anchor="middle" font-size="14" fill="{GREEN}">data sources feed the Policy Engine continuously (posture every 60 s, compliance every 30 s, events in real time)</text>')
    b.append(path("M300,520 L300,300 L443,300 L443,267", GREEN, 2.2))
    return svg(1600, 650, "".join(b))


def perimeter_vs_zt():
    b = []
    b.append(f'<text x="30" y="46" font-size="27" font-weight="700" fill="{INK}">From perimeter trust to Zero Trust</text>')
    # left panel
    b.append(f'<rect x="30" y="80" width="740" height="420" rx="14" fill="#fdf3f2" stroke="{RED}" stroke-width="1.6"/>')
    b.append(f'<text x="50" y="112" font-size="19" font-weight="700" fill="{RED}">Existing model: perimeter security</text>')
    b.append(f'<rect x="230" y="140" width="510" height="330" rx="12" fill="#ffffff" stroke="{MUTED}" stroke-width="5"/>')
    b.append(f'<text x="485" y="168" text-anchor="middle" font-size="15" fill="{MUTED}">internal network = trusted zone</text>')
    b.append(box(60, 250, 140, 90, "Attacker", "phished password\nor infected laptop", fill="#fff", stroke=RED, size=16, center=True))
    b.append(path("M200,295 L262,295", RED, 3))
    b.append(f'<text x="214" y="282" text-anchor="middle" font-size="12.5" fill="{RED}">VPN</text>')
    for i, (n, ic) in enumerate((("Gitea :3000", "gitea"), ("Grafana :3001", "grafana"), ("Wiki.js :3002", "wikijs"))):
        b.append(box(262 + i * 160, 200, 152, 64, n, "", stroke=ORANGE, size=13.5, ic=ic, isz=24))
    b.append(box(360, 370, 300, 64, "Databases :5432", "", stroke=ORANGE, size=15, ic="postgresql", isz=30))
    b.append(path("M265,300 L350,270", RED, 2.2, "5 4"))
    b.append(path("M265,300 L500,270", RED, 2.2, "5 4"))
    b.append(path("M265,300 L650,270", RED, 2.2, "5 4"))
    b.append(path("M265,300 L420,366", RED, 2.2, "5 4"))
    b.append(f'<text x="485" y="320" text-anchor="middle" font-size="14.5" fill="{RED}">once inside: every port reachable, no re-check</text>')
    # right panel
    b.append(f'<rect x="830" y="80" width="740" height="420" rx="14" fill="#eff7ef" stroke="{GREEN}" stroke-width="1.6"/>')
    b.append(f'<text x="850" y="112" font-size="19" font-weight="700" fill="{GREEN}">Proposed model: Zero Trust</text>')
    b.append(box(860, 250, 150, 90, "User + device", "enrolled identity", fill="#fff", stroke=TEAL, size=16, center=True))
    checks = [("Who?", "Keycloak + MFA", "keycloak"), ("Which device?", "Ziti certificate", "openziti"), ("Healthy?", "osquery + OPA", "osquery")]
    for i, (t, sub, ic) in enumerate(checks):
        b.append(box(1060, 140 + i * 110, 230, 84, t, sub, stroke=BLUE, size=16, ic=ic, isz=32))
        b.append(path(f"M1010,295 L1056,{182 + i * 110}", TEAL, 2.2))
        b.append(path(f"M1290,{182 + i * 110} L1356,295", TEAL, 2.2))
    b.append(box(1360, 240, 190, 110, "One app only", "dark service:\nno open port", stroke=ORANGE, size=16, ic="gitea", isz=30))
    b.append(f'<text x="1200" y="482" text-anchor="middle" font-size="14.5" fill="{GREEN}">checked per request, re-checked every 30 s, revoked automatically</text>')
    return svg(1600, 520, "".join(b))


def render(name, content, w, h):
    open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8").write(content)
    hp = os.path.join(OUT, "_tmp.html")
    open(hp, "w", encoding="utf-8").write(f"<!doctype html><meta charset='utf-8'><style>body{{margin:0}}</style>{content}")
    png = os.path.join(OUT, name + ".png")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    f"--window-size={w},{h}", f"--screenshot={png}", "file:///" + hp.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    os.remove(hp)
    print(png)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    render("architecture", architecture(), 1600, 1040)
    render("response-loop", response_loop(), 1600, 780)
    render("access-checks", access_checks(), 1600, 360)
    render("nist-model", nist_model(), 1600, 650)
    render("perimeter-vs-zt", perimeter_vs_zt(), 1600, 520)
