# Least privilege for the response engine's Ziti identity

Design question: *does OpenZiti offer anything narrower than admin for updating identity attributes?*

**Answer: yes, since OpenZiti v2.0. Our controller runs v2.0.8.** Checked on 27 Nov 2026 against our own controller: CLI help, plus the management API spec served at `https://<controller>:1280/edge/management/v1/specs/edge-management/spec`.

## What exists

- An identity has a `permissions` field (create, update and patch in the management API), next to the old all-or-nothing `isAdmin`.
- The CLI exposes it: `ziti edge create identity <name> --permissions a,b` and `ziti edge update identity <name> --permissions a,b`.
- There are three levels:
  - **global:** `admin`, `admin_readonly`;
  - **entity:** e.g. `identity`, meaning every action on identities;
  - **action:** `<entity>.<read|create|update|delete>`, e.g. `identity.read`, `identity.update`.
- The enum in our spec covers `auth-policy`, `ca`, `config`, `config-type`, `edge-router-policy`, `enrollment`, `identity`, `service`, … Several permissions on one identity add up.
- According to the v2.0 release notes, a non-admin identity can't grant permissions, create admins, or modify admin identities, so it can't escalate itself.
- The model is marked **beta** in v2.0.

## What the engine gets

```
ziti edge create identity zt-response --permissions identity.read,identity.update
```

- `identity.read`: find `bob-laptop` and read its current `roleAttributes`.
- `identity.update`: `PATCH /edge/management/v1/identities/{id}` with the attribute list minus `compliant`.
- Nothing else: no services, policies, enrollments or CAs, and no `admin`.
- It authenticates with its enrolled client certificate (`POST /edge/management/v1/authenticate?method=cert`). There's no password to store, and the private key never leaves the Wazuh VM.

## Remaining risk (say this honestly at the demo)

`identity.update` can't be limited to "remove one attribute". It covers **every field of every non-admin identity**. If the key were stolen, an attacker could:
- **add** attributes, e.g. put `#admin` or `#compliant` on a rogue identity, which would grant Dial access;
- **remove** attributes from everyone, which is a denial of service.

Mitigations:
1. The identity file sits in `/etc/zt-response/`, root-only (0600), on the Wazuh VM only.
2. The engine only ever removes `compliant`; it never adds attributes.
3. Later: collect Ziti controller events in Wazuh and alert on any identity update not made by `zt-response`.
4. This is still far smaller than handing the engine the admin password (`ZITI_PWD`), which is what it would need without v2.0 permissions.

## Verified by test (28 Nov 2026, ~00:05)

Identity `zt-response` (id `KSUAP5ACA`, `isAdmin=false`, permissions `identity.read,identity.update`). Enrolled on the Wazuh VM: key generated there, CA fingerprint checked against the one seen on the controller; certificate valid until 27 Nov 2027. Test run from the Wazuh VM with the engine's own `ZitiClient`; both writes resent the current values, so nothing changed:

| # | Call | Expected | Result |
|---|---|---|---|
| 1 | `POST /authenticate?method=cert` | session | ✔ 1.17 s |
| 2 | `GET /identities?filter=name="youssef-laptop"` | 200 | ✔ 200 |
| 3 | `PATCH /identities/{youssef-laptop}` (current `roleAttributes`) | 200 | ✔ 200 |
| 4 | `GET /services` | refused | ✔ 401 |
| 5 | `PATCH /identities/{Default Admin}` | refused | ✔ 401 |
| 6 | engine `remove_attribute("youssef-laptop", "compliant")` | no patch | ✔ "already absent" |

Conclusion: `identity.update` alone is enough to change `roleAttributes`, other entity types are refused, and admin identities are protected.

## Sources

- Our controller: `ziti edge create identity --help`; spec definition `permissions`.
- [Announcing OpenZiti v2.0](https://blog.openziti.io/announcing-openziti-v2-0)
- [OpenZiti v2.0.0 release notes (pre10)](https://newreleases.io/project/github/openziti/ziti/release/v2.0.0-pre10)
