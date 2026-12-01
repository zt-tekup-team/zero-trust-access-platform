# User guide: how to use every part of the platform

State on 28 Nov 2026 ~18:45. No secrets here: passwords are held by the owner named in each section.

## 1. Map

| What | Where (from a PC on the tailnet) | Login | Owner |
|---|---|---|---|
| Keycloak admin console | https://keycloak.taild690d0.ts.net/admin/ (realm `zerotrust`) | Keycloak admin account | Member 1 |
| Keycloak account page (users) | https://keycloak.taild690d0.ts.net/realms/zerotrust/account | alice / bob / carol + 6-digit code | each user |
| Gitea | `http://gitea.ziti` (only from a Ziti-enrolled device, e.g. bob-laptop) | "Sign in with keycloak" | Member 1 |
| Grafana | `http://grafana.ziti` (Ziti only) | "Sign in with Keycloak" | Member 1 |
| Wiki.js | `http://wiki.ziti` (Ziti only) | Keycloak button | Member 1 |
| OpenZiti console (ZAC) | https://ziti.taild690d0.ts.net:1280/zac/ | `admin` + `ZITI_PWD` | Member 2 |
| OPA (policy decisions) | `POST http://ziti.taild690d0.ts.net:8181/v1/data/zerotrust/compliance/decision` | none (only this query is allowed) | Member 2 |
| step-ca | `https://ziti.taild690d0.ts.net:9000` (native service on ziti) | provisioner password | Member 2 |
| Wazuh dashboard | https://192.168.88.30 (**only from Youssef's Windows host**, VMware NAT) | Wazuh `admin` | Youssef |
| Notifications | ntfy app, topic `zero-trust` (to be renamed: it is public) | none | Youssef |

## 2. How the pieces fit (the 30-second version)

1. A user logs in at **Keycloak** (password + TOTP code). Keycloak gives the apps an OIDC token with the user's groups (`admin`, `dev`, `rh`).
2. The apps are **dark**: only the `ziti-host` container (inside Member 1's compose) connects *out* to the Ziti router. An enrolled laptop running `ziti-edge-tunnel` reaches `gitea.ziti` etc. through the overlay; nobody else sees a port.
3. Ziti lets an identity dial a service only if it has the right group **and `#compliant`** (`dial-<service>-<group>` policies).
4. `#compliant` is managed automatically: osquery reports posture to **Wazuh**, `zt-sync` (every 30 s) asks **OPA**, then adds or removes `#compliant`. No posture for 15 min = not compliant (fail-closed).
5. On a critical alert (firewall off = rule 100210), the **response engine** removes `#compliant` within seconds and (once its client secret is set) logs the user out of Keycloak, then **ntfy** notifies the admin.

## 3. Keycloak (identity)

**Admin console** (Member 1, or Youssef with an admin account he creates):
- Realm selector top-left → `zerotrust`.
- *Users*: create, reset password, *Credentials* tab shows whether OTP is configured, *Groups* tab = `admin` / `dev` / `rh`.
- *Groups*: membership decides the Grafana role (alice Admin, bob Editor, carol Viewer) and the Ziti group of the user's laptop.
- *Realm settings → Security defenses → Brute force detection*: lockout after 5 failures (BF-04). *Authentication → Policies → Password policy* (BF-05, `bob123` must be refused). *Authentication → Required actions*: "Configure OTP" on (BF-02).
- *Events → User events / Admin events*: what Wazuh also receives (see 6).
- *Sessions*: who is logged in; "Sign out" = what the response engine does automatically.

**As a user:** open the account page, log in, scan the QR code with an authenticator app (FreeOTP, Google/Microsoft Authenticator) on first login, then every login asks for the 6-digit code. Never screenshot the QR code.

**Still to do in the admin console (needs a Keycloak admin, cannot be scripted from here):**
1. Client **`zt-response`** already exists (created 13 Nov). Check: *Client authentication* ON, *Service accounts roles* ON, everything else OFF; *Service account roles* tab → only `realm-management` → `manage-users` and `view-users`. *Credentials* tab → regenerate the secret, copy it, and on Youssef's PC run `ssh -t wazuh "sudo zt-set-secret keycloak.client_secret"` and paste it there (never in chat or a file).
2. Admin hygiene: permanent named admin accounts, then delete temporary `admin` / `recovery-admin` in realm `master`.
3. *Realm settings → Events*: save user events and admin events ON.
4. Redirect URIs (clients `gitea`, `grafana`, `wiki`): **add** `http://keycloak.taild690d0.ts.net:300x/*` now (see 4) and `http://gitea.ziti/*`, `http://grafana.ziti/*`, `http://wiki.ziti/*` for later. Keep the old ones until the tests pass.
5. Ask Member 1 to remove the password line from `/etc/motd` on the keycloak VM (it is shown before SSH login to the whole tailnet) and change that password.

## 4. The apps (Gitea, Grafana, Wiki.js)

**Since 28 Nov 22:25 (step 7):** the apps have **no open port**. They exist only inside OpenZiti as `gitea.ziti`, `grafana.ziti`, `wiki.ziti`. Open them from `bob-laptop` (VMware window: XFCE desktop, Firefox icons, auto-login as bob). From Windows or any non-enrolled machine the names don't resolve and a scan finds only 22/80/443. Keycloak itself stays at `https://keycloak.taild690d0.ts.net` (an identity provider must be reachable).

**Since 28 Nov 20:15** the apps' URLs use the tailnet name, so SSO works from **any PC on the tailnet** (Gitea, Grafana and Wiki.js verified 28 Nov 20:20; the Wiki.js Keycloak client is **`wikijs`**). They switch to the `.ziti` names when the demo laptop is ready.

**How to log in:** click the Keycloak button, never the local login form → Keycloak password + code → back in the app. Then open another app: no password asked (BF-01 SSO).

**After the Ziti switch (step 7):** published ports 3000-3002 are removed; the apps exist only as `http://gitea.ziti`, `http://grafana.ziti`, `http://wiki.ziti` on an enrolled, compliant device (the Linux demo laptop with `ziti-edge-tunnel`). Not on the Windows host: Ziti Desktop Edge breaks Tailscale there.

## 5. OpenZiti (network)

**Console (ZAC):** https://ziti.taild690d0.ts.net:1280/zac/ → *Identities* (who has `#dev`, `#compliant`, online or not), *Services* (`gitea`, `grafana`, `wiki`), *Service Policies* (`apps-bind` + 8 `dial-<service>-<group>`), *Edge Routers* (`router1` must be online).

**CLI** (from Youssef's PC; the session is cached in the container):
```powershell
ssh ziti "sudo docker exec controller-ziti-controller1-1 ziti edge list identities"
ssh ziti "sudo docker exec controller-ziti-controller1-1 ziti edge list terminators"   # who hosts what
ssh ziti "sudo docker exec controller-ziti-controller1-1 ziti edge policy-advisor identities -q"
```
If it says "not logged in", log in again from inside the controller container with `$ZITI_PWD` and discard the output (it contains a session token).

**Enroll a new device** (e.g. the demo laptop): `ziti edge create identity bob-laptop -a dev -o /tmp/bob-laptop.jwt` on the controller, copy the JWT privately, then on the laptop `sudo ziti-edge-tunnel add --jwt "$(cat bob-laptop.jwt)" --identity bob-laptop`. Add the device to `integration/mapping.yml` so `zt-sync` manages its `#compliant`.

**Who hosts the apps:** container `identity-ziti-host-1` on the keycloak VM (`sudo docker compose logs ziti-host` in `/home/ubuntu/identity`). Its identity is in volume `identity_ziti_host`: never delete it.

## 6. Wazuh (monitoring)

Open https://192.168.88.30 from Youssef's Windows host.

- **BF-15 dashboard:** ☰ → Dashboards → *BF-15 Zero Trust access* (import `wazuh/dashboards/bf15-dashboard.ndjson` once: Dashboards Management → Saved objects → Import).
- **All Zero Trust alerts:** Threat Hunting / Discover, query `rule.groups:zerotrust`.
- Useful queries:

| Query | Shows |
|---|---|
| `rule.id:100210` | firewall off on a device (S5 trigger) |
| `rule.id:100400` | automatic revocations (+ latency) |
| `rule.id:(100230 or 100231)` | access granted / denied by `zt-sync` |
| `rule.id:100235` | every OPA decision |
| `rule.id:(100241 or 100242)` | Keycloak logins OK / failed |
| `rule.id:(100302 or 100243)` | S2 brute force / account locked |
| `rule.id:(100310 or 100320)` | S3 scan / S4 direct database attempt |
| `agent.name:pc1-keycloak` | everything from the keycloak VM |

- **Agents:** `001 PC3-YOUSSEF` (Windows, osquery posture), `002 pc2-ziti` (OPA decisions), `pc1-keycloak` (Keycloak events, since 28 Nov). Check on the VM: `sudo /var/ossec/bin/agent_control -l`.
- Custom rules live in `wazuh/rules/` and `wazuh/decoders/` in this repo; installed copies in `/var/ossec/etc/rules|decoders/`. After a change: `sudo /var/ossec/bin/wazuh-analysisd -t`, test with `wazuh-logtest`, then `sudo systemctl restart wazuh-manager`.

## 7. Response engine, compliance sync, AI advice

```powershell
ssh wazuh "systemctl is-active wazuh-manager zt-sync"
ssh wazuh "tail -n 5 /var/ossec/logs/zt-sync.json"       # granted / denied changes
ssh wazuh "tail -n 5 /var/ossec/logs/zt-response.json"   # revocations
ssh wazuh "tail -n 5 /var/ossec/logs/zt-ai.json"         # AI advisories (needs the Groq key)
```
- Secrets are set only with `ssh -t wazuh "sudo zt-set-secret <key> [file]"` (you type the value; it is never shown).
- **Give access back by hand** (if ever needed): fix the device; `zt-sync` re-adds `#compliant` within ~1 min. Don't add `#compliant` manually while the device is unhealthy: the sync would remove it again.

## 8. Notifications (ntfy)

Install the ntfy app, subscribe to the topic (today `zero-trust` on ntfy.sh). You receive one message per revocation and, once the Groq key is set, one AI advisory per level ≥ 10 alert. Pick a long random topic name and set it with `sudo zt-set-secret notify.url` (and in `ai.json`): anyone who knows the topic can read it.

## 9. OPA (policy as code)

Policy source: `opa/policy/` (Rego + tests). Test locally or on ziti: `opa test opa/policy -v` (13 tests). Ask a decision yourself:
```powershell
'{"input":{"agent":"PC3-YOUSSEF","posture":{"firewall":"Poor","autoupdate":"Good","unencrypted_drives":0},"posture_age_s":10}}' | Out-File -Encoding ascii $env:TEMP\q.json
curl.exe -s -X POST --data-binary "@$env:TEMP\q.json" http://ziti.taild690d0.ts.net:8181/v1/data/zerotrust/compliance/decision
```
Everything else on the OPA API (e.g. replacing the policy) is refused (401).

## 10. Demo scenarios

| # | How to run it | What should happen | Status |
|---|---|---|---|
| S5 firewall off | On the Windows host: turn off the Windows Defender firewall | ≤ 60 s: 100210 → `#compliant` removed (100400) → ntfy; firewall back on → `#compliant` back within ~1-2 min (100230) | works |
| S2 brute force | Log in as bob with a wrong password 5 times | 100242 ×5 → **100302** (level 12), then 100243 "locked" | rules live, run it to record |
| S1 stolen password | Right password, wrong 6-digit code, **twice within 5 min** | Keycloak refuses (BF-02); 100247 then **100301** → engine logs the user out of Keycloak + removes `#compliant` → ntfy | rule live (built from a real login 28 Nov 20:01); run it to record |
| S3 scan | `nmap -Pn keycloak.taild690d0.ts.net` (or any tool) from another machine | closed ports logged (`ZT-PROBE:`), 8+ in 60 s → **100310** (level 10, real attacker IP) | works (live test 28 Nov) |
| S4 lateral move | from the demo laptop (or any machine), try the database directly: `nc -zv keycloak.taild690d0.ts.net 5432` | `ZT-DB-PROBE:` → **100320** (level 12). Via Ziti, a laptop without the right group doesn't even see the service | works (live test 28 Nov) |

Before recording: `w32tm /resync` on Windows (clock skew).

## 11. Troubleshooting

- `ssh` times out → `tailscale status`: the VM's PC is off or asleep.
- An app works on its port but SSO fails → `ROOT_URL` / redirect URI mismatch (section 4).
- `#compliant` keeps disappearing → `tail /var/ossec/logs/zt-sync.json`, the `reasons` field says why (stale posture, firewall...).
- Keycloak events missing in Wazuh → `ssh keycloak "systemctl is-active wazuh-agent"`; the agent reads `kc-logs/keycloak.log` and prefixes lines with `kc-event:`.
- Keycloak shows every client as `172.18.0.1`: Docker's userland proxy hides the real source IP (known limit; correlation is by user, not IP).
