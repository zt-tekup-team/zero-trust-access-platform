# Demo video script (≈ 10 min)

**Story:** *TEK-UP Corp* has 3 internal apps. Employees must reach them from anywhere, but only
the right person, on a healthy device, for the right app. We show the access that is granted,
then we attack the company 5 ways and show the platform detecting and cutting access by itself.

## 1. What we protect and who gets what (say this first, 1 min)

**The assets** (stand-ins for any company app, protected without changing their code):

| App | Business role | Ziti name |
|---|---|---|
| Gitea | source code | `gitea.ziti` |
| Grafana | monitoring dashboards | `grafana.ziti` |
| Wiki.js | internal documentation | `wiki.ziti` |

**The people** (Keycloak realm `zerotrust`, MFA for everyone):

| User | Group | Gitea | Grafana | Wiki.js |
|---|---|---|---|---|
| alice | `admin` | ✅ | ✅ Admin | ✅ |
| bob | `dev` | ✅ | ✅ Editor | ✅ |
| carol | `rh` | ❌ | ✅ Viewer | ✅ |

**The rule:** access = right identity (password + OTP) **AND** an enrolled device (Ziti certificate)
**AND** a healthy device (firewall on, updates, encryption), re-checked every 30 s.
**The attacker:** a machine *inside* the network (the Wazuh VM / any tailnet PC). Being inside gives
nothing: that is the Zero Trust point (no "trusted LAN").

**Screens to have open:** `bob-laptop` desktop (VMware window), Wazuh dashboard *BF-15 Zero Trust access*,
a terminal on the attacker machine, the ntfy app on the phone, a visible clock.

## 2. Access granted (2 min) — BF-01, 02, 03, 07, 09

1. On `bob-laptop`, Firefox → desktop icon **gitea (Ziti)** → `http://gitea.ziti`.
2. "Sign in with Keycloak" → bob's password → **OTP code** from the phone (BF-02). Gitea opens.
3. Click **grafana (Ziti)**: no password asked (SSO, BF-01); bob is *Editor* (BF-03).
4. Say: *"These names don't exist on the internet or the LAN. Only this laptop, which holds a Ziti
   certificate for bob, can even resolve them."*
5. (Optional, micro-segmentation, BF-09) Give the laptop carol's group live:
   `ziti edge update identity bob-laptop --role-attributes rh,compliant` → Gitea disappears,
   Grafana/Wiki stay. Put `dev,compliant` back.

## 3. The attacks (6 min)

| # | Attack (what the attacker does) | What the viewer sees | Rule |
|---|---|---|---|
| — | **Reach the apps without an enrolled device** (Windows / attacker VM): open `gitea.ziti`, scan the server | name does not resolve; scan shows only 22 + 443 (Keycloak), **no app port** (BF-06, after step 7) | — |
| S3 | **Port scan** of the server from the attacker machine: `nmap -Pn -p 1-1000 keycloak.taild690d0.ts.net` | Wazuh alert "port scan" within seconds | 100310 |
| S4 | **Lateral move to a database**: `nc -vz keycloak.taild690d0.ts.net 5432` | connection fails + alert "direct database access attempt". Even from inside Docker, the DB refuses anyone without a step-ca certificate (BF-08) | 100320 |
| S2 | **Brute force**: 5+ wrong passwords in the login form (any username) | each failure logged, then "brute force" alert; for a real user Keycloak locks the account (BF-04) | 100242 → 100302 |
| S1 | **Stolen password**: the attacker knows bob's password but not his phone → right password + wrong OTP, twice | alert "stolen password suspected" → **bob is logged out everywhere and his laptop loses access for 15 min** → ntfy on the phone | 100247 → 100301 → 100400 |
| S5 | **Compromised device**: on `bob-laptop`, `sudo ufw disable` (malware turning the firewall off) | Gitea in Firefox stops loading (~30 s), alert "firewall disabled", Keycloak logout, phone notification. `sudo ufw enable` → access comes back by itself (~1 min) | 100210 → 100400 |

Say for each: *what the attacker tried → what the platform saw → what it did → how fast (< 60 s, BF-13)
→ the admin was notified (BF-14)*.

## 4. The admin view (1 min) — BF-12, 14, 15

- Wazuh dashboard *BF-15 Zero Trust access*: granted / denied / revoked counters and the timeline of what you just did.
- Phone: the ntfy notifications of each revocation.
- One alert opened: identity (Keycloak) + device (osquery) + access (Ziti/OPA) correlated in one place.

## 5. Close (30 s) — BF-10, 16

*"The policies are code (OPA, 13 tests in Git), every decision is logged, and the 5 attack scenarios
are replayable. No app was modified: any internal app can be put behind this platform."*

## Before recording

- [ ] Step 7 done (apps only on `*.ziti`), otherwise skip the "no app port" claim.
- [ ] bob's OTP re-enrolled on your phone (admin console: delete bob's OTP + required action *Configure OTP*).
- [ ] `w32tm /resync` on Windows; show a clock with seconds.
- [ ] Wazuh dashboard time range "Last 1 hour", auto-refresh 30 s.
- [ ] After S1, wait for the 15-min hold to expire (or delete `/var/lib/zt-sync/holds.json` on the Wazuh VM) before S5.
- [ ] Never show a QR code, a password or the Keycloak/Ziti admin passwords on screen.
