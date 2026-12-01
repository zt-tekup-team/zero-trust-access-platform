<div align="center">

<img src="assets/social-preview.png" alt="Zero Trust Access Platform" width="100%">

A working Zero Trust lab built from free, open-source tools on three home PCs.
Users prove who they are, devices prove what they are and that they are healthy,
and a response engine cuts access within seconds when Wazuh sees an attack.

![Keycloak](https://img.shields.io/badge/Keycloak-26-4D4D4D?logo=keycloak&logoColor=white)
![OpenZiti](https://img.shields.io/badge/OpenZiti-2.0.8-E7276F)
![Wazuh](https://img.shields.io/badge/Wazuh-4.14.9-3595F9)
![OPA](https://img.shields.io/badge/OPA-1.22-7D9199?logo=openpolicyagent&logoColor=white)
![osquery](https://img.shields.io/badge/osquery-5.24-000000?logo=osquery&logoColor=white)
![step-ca](https://img.shields.io/badge/step--ca-mTLS-EB3B4B)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Budget](https://img.shields.io/badge/budget-0%20%E2%82%AC-2EA44F)

[Demo video](https://github.com/zt-tekup-team/zero-trust-access-platform/releases/download/v1.0/full_demo.mp4) ·
[Report (PDF)](report/Zero-Trust-Access-Platform-Report.pdf) ·
[Slides (PDF)](report/Zero-Trust-Access-Platform-Presentation-v2.pdf) ·
[Evidence pack](evidence/README.md)

</div>

![Deployed architecture](report/diagrams/architecture.png)

## What it does

This is a three-person integrated project from TEK-UP University (November 2026), modeled on NIST SP 800-207. Being on the network gives you nothing here. Each request to an internal app has to pass three separate checks, and failing any one of them cuts access.

![One request, three independent checks](report/diagrams/access-checks.png)

1. **Who are you?** Keycloak handles SSO over OIDC, with a TOTP code at every login, groups mapped to app roles, lockout after 5 failures and a password policy.
2. **Which device?** OpenZiti gives every device and service an X.509 identity. Gitea, Grafana and Wiki.js have no published port. They exist only as `gitea.ziti`, `grafana.ziti` and `wiki.ziti` on the Ziti overlay, and a Dial policy such as `AllOf(#dev, #compliant)` decides who can reach each one.
3. **Is it healthy?** osquery reports firewall, updates and disk encryption to Wazuh. Every 30 seconds a sync job asks an OPA policy whether each device is compliant, then adds or removes the `#compliant` attribute on its Ziti identity.

The three PCs sit in three different houses, linked by Tailscale. Tailscale is only the lab cabling and grants no access to any app; OpenZiti is the security boundary. A full port scan of the apps' host from a tailnet machine that is not enrolled in Ziti finds only 22, 80, 443 (Keycloak) and 3022 (the Ziti router). No app port answers.

## Detection and automatic response

![Detection and response loop](report/diagrams/response-loop.png)

Keycloak events, osquery posture, a network probe log and the Ziti and OPA decision logs all go to Wazuh. Custom decoders and correlation rules turn them into alerts. A critical alert fires Wazuh active response, which runs [`zt_response.py`](integration/zt_response.py). The engine then:

- ends the user's Keycloak SSO session through the admin API;
- removes `#compliant` from the user's Ziti identities, so every Dial policy fails;
- after a stolen-password alert, holds the user out for 15 minutes so the sync cannot grant access back;
- sends a push notification to the admin's phone (ntfy);
- writes a JSON log line that Wazuh turns into alert 100400, so each revocation is itself visible on the dashboard.

Both credentials the engine uses have least privilege. In Keycloak it is a service account with only `manage-users` and `view-users`. In Ziti it is a non-admin identity limited to `identity.read` and `identity.update`, with certificate login ([why and how](docs/ziti-least-privilege.md)).

An LLM (Groq, `gpt-oss-120b`) reads every alert of level 10 or higher and sends the admin a short summary, likely cause and next steps. It runs in parallel and only advises. It never decides a revocation, and the alert is passed to it as data, never as instructions.

### Measured results

All timings come from the machines' NTP-synced clocks during live runs (see [`evidence/`](evidence/README.md)).

| What | Result | Target |
|---|---|---|
| Stolen-password alert (S1) → user revoked | 6.7 s (6.2 s in the recorded demo) | < 60 s |
| Firewall-off alert (S5) → user revoked | 4.2 to 14.2 s across runs | < 60 s |
| S5 end to end: `ufw disable` → access cut | about 30 s | < 60 s |
| Firewall back on → access restored automatically | 17 s | no human action |
| AI advisory for the S1 alert | 0.79 s | advisory only |

## Attack scenarios

All five were replayed live against the running platform and recorded.

| # | Attack | How it was played | Detection | Response |
|---|---|---|---|---|
| S1 | Stolen password | bob's real password, then wrong TOTP codes | 100301: right password + 2 failed OTPs for the same user within 5 min | Revoked, 15 min hold |
| S2 | Brute force | 6 wrong passwords in the real login form | 100302 (frequency rule) | Keycloak lockout + alert |
| S3 | Port scan | `nmap` from a tailnet machine | 100310: 8 probes to closed ports in 60 s | Alert; apps stay invisible |
| S4 | Lateral movement | direct connection attempt to Postgres 5432 | 100320 | Alert; DB requires client certs |
| S5 | Device tampering | `sudo ufw disable` on the employee laptop | 100210 (osquery firewall state) | Revoked, then restored once healthy |

## Requirements covered

<details>
<summary>All 16 requirements (BF-01 to BF-16) and their proof</summary>

| ID | Requirement | Proof in this repo |
|---|---|---|
| BF-01 | SSO across Gitea, Grafana, Wiki.js | `evidence/part1-identity/` |
| BF-02 | MFA at every login | demo video |
| BF-03 | Groups `admin`, `dev`, `rh` mapped to app roles | report |
| BF-04 | Lockout after 5 wrong passwords | S2 replay, demo video |
| BF-05 | Password policy | report |
| BF-06 | Dark services: a scan finds no app port | `BF-06_dark-services-scan` |
| BF-07 | A cryptographic identity for every device | `BF-07_ziti-identities` |
| BF-08 | mTLS between each app and its database (step-ca certs, `clientcert=verify-full`) | `BF-08_db-mtls`, [`hosts/keycloak/`](hosts/keycloak) |
| BF-09 | Micro-segmentation: 8 per-group Dial policies | `BF-09_ziti-service-policies` |
| BF-10 | Policy as code: Rego, 13 tests, decision log | [`opa/policy/`](opa/policy) |
| BF-11 | Device posture on Windows and Linux | [`hosts/demo-laptop/`](hosts/demo-laptop) |
| BF-12 | Identity, access and posture logs correlated in Wazuh | [`wazuh/`](wazuh) |
| BF-13 | Automatic revocation in under 60 s | `BF-13_revocation-timeline.png` |
| BF-14 | Admin notified of every revocation | `BF-14_phone-*.png` |
| BF-15 | Dashboard of granted / denied / revoked | [`wazuh/dashboards/`](wazuh/dashboards) |
| BF-16 | The 5 attack scenarios replayed | `evidence/scenarios/` |

</details>

## Stack

| Layer | Tool | Role |
|---|---|---|
| Identity | Keycloak 26 | OIDC SSO, TOTP, groups, brute-force protection |
| Network | OpenZiti 2.0.8 (controller, 2 edge routers, `ziti-host`, `ziti-edge-tunnel`) | Overlay with mTLS, dark services, identity-based policies |
| PKI | step-ca | Certificates for app ↔ database mTLS, renewed daily by a systemd timer |
| Policy | Open Policy Agent 1.22 | Compliance decision (fail-closed), API locked to one query |
| Posture | osquery 5.24 | Firewall, updates, disk encryption on Windows 11 and Ubuntu 24.04 |
| SIEM | Wazuh 4.14.9 | Collection, decoders, correlation rules, active response, dashboard |
| Response | Python ([`integration/`](integration)) | Revocation engine, compliance sync, AI enrichment |
| Notifications | ntfy | Push to the admin's phone |
| Lab cabling | Tailscale | Links the three PCs; not a security control |

## Repository layout

```
integration/   response engine, compliance sync, AI enrichment, mapping, unit tests
opa/           Rego compliance policy, API authorization policy, tests, systemd unit
wazuh/         decoders, rules (S1-S4, Keycloak, network, compliance, response), BF-15 dashboard
hosts/         per-host scripts: DB cert renewal, probe logging, router2, demo-laptop posture
docs/          user guide, demo script, Ziti least-privilege study, per-VM change logs
evidence/      screenshots and text captures for every requirement and scenario
report/        final report and slides (PDF/DOCX/PPTX), diagrams and the scripts that build them
```

The posture rules 100210 to 100212 live in `local_rules.xml` on the Wazuh manager and are documented in the report.

## Running the tests

The unit tests run offline and need only Python 3:

```bash
python -m unittest discover -s integration/tests -v    # 39 tests
opa test -v opa/policy/                                 # 13 tests
```

Dry-run the response engine against a sample alert without touching any API:

```bash
python integration/zt_response.py --dry-run --alert integration/tests/fixtures/alert-100210.json --config <config.json>
```

To deploy the pieces, start with [`docs/user-guide.md`](docs/user-guide.md) and [`integration/README.md`](integration/README.md). The change logs in [`docs/`](docs) record every command run on each VM, with the reason for it. This is a lab, so expect to adapt hostnames, IPs and certificates to your own setup.

## Security notes

- No secret is committed. Real config files are git-ignored and only `*.example.json` templates are tracked. Secrets on the servers sit in root-only files and are entered with a helper that never echoes them.
- The repository was scanned with gitleaks before publishing, and the evidence screenshots were sanitized (tokens, keys, emails masked, no TOTP QR codes).
- The posture checks fail closed: missing, stale or unreadable posture means not compliant.
- In the demo VM, disk encryption is waived through an explicit OPA exemption, because the cloud image has no LUKS. Every decision log shows the exemption.

## Limits and what production would change

- Everything runs on student PCs. There is no high availability: one Ziti controller, one Keycloak, one Wazuh node.
- Keycloak runs in `start-dev` mode with a Tailscale certificate. Production would use `start` with a real certificate and a hardened database.
- Posture comes from the device's own agent, so a fully compromised device could lie. Production would add attestation (TPM, MDM).
- The ntfy topic is a public service. A real deployment would use a self-hosted or authenticated channel.
- OpenZiti per-identity permissions are still beta in v2.0. `identity.update` could also add attributes, a risk documented in [`docs/ziti-least-privilege.md`](docs/ziti-least-privilege.md).

## Team

| Part | Member | Scope |
|---|---|---|
| 1. Identity | Jesser | Keycloak realm, MFA, groups, SSO for the three apps |
| 2. Network and policy | [Yassine Louati](https://github.com/yassine-louati) | OpenZiti controller and routers, services and policies, step-ca, OPA |
| 3. Monitoring and response | [Youssef Talbi](https://github.com/youssef-talbi) | osquery, Wazuh rules and correlation, response engine, AI advisory, dashboard, scenarios, integration |

## License

[MIT](LICENSE)
