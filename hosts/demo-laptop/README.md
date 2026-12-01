# Demo laptop VM (`bob-laptop`)

The "employee laptop" of the demo (step 6). VMware NAT VM on Youssef's PC, built from the official
Ubuntu 24.04 cloud image (`noble-server-cloudimg-amd64.ova`, SHA256 checked) with cloud-init through
VMware `guestinfo` (user `bob`, SSH key `zt_lab`, no password). Files: `C:\lab\vms\demo-laptop\`.

| Component | Version | Role |
|---|---|---|
| Tailscale | 1.104.7 | lab cabling to the controller (`ziti.taild690d0.ts.net`) |
| ziti-edge-tunnel | 1.20.0 | Ziti identity `bob-laptop` (`#dev`); intercepts `gitea.ziti`, `grafana.ziti`, `wiki.ziti` |
| osquery | 5.24.1 | posture: same query names/columns as Windows, so zt-sync and OPA are unchanged |
| Wazuh agent | 4.14.9 (held) | name `bob-laptop`, manager `192.168.88.30` (same VMware NAT) |

Posture on Linux:
- `posture_firewall`: osquery cannot read nftables, so `zt-posture-probe` (root, every 15 s) checks the
  live ruleset for ufw's chain and keeps `/run/zt-posture/firewall-good`; osquery reports it.
  S5 on Linux = `sudo ufw disable`.
- `posture_updates`: `unattended-upgrades.service` active.
- `posture_encryption`: `disk_encryption` for `/`. The cloud image has no LUKS: OPA exemption
  `disk_encryption` for `bob-laptop` in `opa/policy/data.json` (visible in every decision).
