# Evidence pack

Real captures from the lab (28 Nov 2026), for the slides, the report and the jury demo.
Each `.png` card has a `.txt` twin with the same text (report appendix). Secrets are masked by
`tools/make_evidence.py` (tokens, keys, passwords, e-mails); nothing here contains a secret, JWT or QR code.

Rebuild after new captures:
`python evidence/tools/make_evidence.py` (terminal cards from `raw/`) and
`python evidence/tools/web_shots.py` (browser screenshots, fresh Edge profile, no saved logins).

## What proves what

| Requirement | File(s) | What it shows |
|---|---|---|
| BF-01 SSO | `part1-identity/BF-01_sso-redirects`, `BF-01_gitea-login.png`, `BF-01_gitea-redirects-to-keycloak.png` | Gitea, Grafana, Wiki.js all hand login to the Keycloak realm `zerotrust` (OIDC redirects, curl); browser shots of Gitea → Keycloak login form; HSTS header |
| BF-06 dark services | `part2-network/BF-06_ziti-services`, `BF-06_ports-before-step7` | apps published as `*.ziti` with intercept/host configs, hosted by `pc1-apps`; ports still open until step 7 (honest "before") |
| BF-07 identities | `part2-network/BF-07_ziti-identities`, `BF-07_ziti-admin-console-login.png` | every device/service has an X.509 Ziti identity; engine and sync identities are not admin |
| BF-08 mTLS app ↔ DB | `part2-network/BF-08_db-mtls`, `BF-08_db-certificates`, `BF-08_step-ca` | TLS 1.3 + client cert CN = DB user; plaintext and cert-less connections refused; certs from step-ca |
| BF-09 micro-segmentation | `part2-network/BF-09_ziti-service-policies` | 8 Dial policies `AllOf(#group, #compliant)` |
| BF-10 policy as code | `part2-network/BF-10_opa-tests`, `BF-10_opa-decisions` | 13/13 Rego tests; compliant / firewall off / no data (fail-closed); decision log |
| BF-11 posture | `part3-monitoring/BF-11_posture-windows`, `BF-11_posture-linux` | osquery firewall / updates / encryption on Windows and on the demo laptop |
| BF-12 collection + correlation | `part3-monitoring/BF-12_wazuh-agents`, `BF-12_custom-rules`, `BF-12_correlated-alerts`, `BF-12_wazuh-dashboard-login.png` | 4 agents + manager; the Zero Trust ruleset; identity + access + posture alerts together |
| BF-13 revocation < 60 s | `part3-monitoring/BF-13_revocation-timeline.png` (all revocations, latency bars vs 60 s), `BF-13_revocations`, `scenarios/S5_live-replay` | engine log: Keycloak logout + Ziti `#compliant` removed + notify; **≈30 s end to end** |
| BF-14 notification | `part3-monitoring/BF-14_ntfy-notifications`, `BF-14_ai-advisory` | the push messages the admin phone received; the live Groq advisory for the S1 alert (advisory only) |
| BF-15 dashboard data | `part3-monitoring/BF-15_access-decisions` | granted 100230 / denied 100231 / revoked 100400 (the dashboard itself: screenshot by Youssef, see below) |
| BF-16 scenarios | `scenarios/S1…S5*` | see below |

| Scenario | Status | Evidence |
|---|---|---|
| S1 stolen password | **live** (23:21, bob's real password + wrong codes on bob-laptop → 100301 → revoked in 6.7 s) | `S1_live`, `S1_stolen-password`, `BF-13_revocations` |
| S2 brute force | **live** (6 wrong passwords, 100302 at 21:08:17) | `S2_live-replay`, `S2_brute-force` |
| S3 scan | **live** (nmap from the Wazuh VM, 100310) | `S3_scan` |
| S4 DB probe | **live** (connection to 5432 on the keycloak VM, 100320) | `S4_db-probe` |
| S5 firewall off | **live on the demo laptop**, timed | `S5_live-replay`, `S5_firewall-off` |

## Still to be captured by a human

These need a personal admin login or a phone, so they were captured by hand:
0. **BF-01 browser shots of Grafana and Wiki.js** login pages ("Sign in with Keycloak"): their JavaScript never finished loading in headless Edge over the relayed tailnet path; in a normal browser it takes seconds.
1. **BF-02 MFA**: Keycloak OTP prompt after the right password (bob, with a re-enrolled authenticator on your phone). Never capture the QR code.
2. **BF-03 roles**: Grafana *Administration → Users* showing alice Admin / bob Editor / carol Viewer.
3. **BF-04 lockout** and **BF-05 password policy**: Keycloak admin console (Realm settings → Security defenses → Brute force; Authentication → Policies) + the "Account is temporarily disabled" page; `bob123` refused on password change.
4. **BF-15 dashboard**: Wazuh → Dashboards → "BF-15 Zero Trust access" (Youssef's Wazuh login).
5. **BF-14 phone**: screenshot of the ntfy notification on the phone.
6. **BF-06 / BF-07 after step 7**: `nmap` from a non-enrolled machine finding nothing, and `http://gitea.ziti` working from `bob-laptop` (needs the Tailscale approval of `bob-laptop`).
7. **Videos** S1–S5 with a visible clock (`evidence/scenarios/S<n>_*.mp4`).
