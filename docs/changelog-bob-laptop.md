# Change log: `bob-laptop` demo VM (Youssef's PC)

Newest first. Build details: `hosts/demo-laptop/README.md`.

## 2026-11-28

| Time (CET) | Who | Change | Why |
|---|---|---|---|
| 22:05 | Youssef | Desktop for the demo: 2 GB swap file (`/swapfile`, in fstab); `xfce4`, `lightdm` (+ gtk greeter), `open-vm-tools-desktop`, Xorg, `scrot` (no recommends); `snap install firefox` (161). LightDM auto-login as `bob` (`/etc/lightdm/lightdm.conf.d/50-zt-autologin.conf`; bob has no password); default target `graphical`. Desktop icons gitea/grafana/wiki (Ziti) → `http://<app>.ziti/`. Firefox → `gitea.ziti` verified (screenshot `evidence/part2-network/BF-06_bob-laptop-gitea-over-ziti.png`). | Demo video: a real employee laptop with a browser. RAM kept at 2 GB (host has ~1 GB free). |
| 21:49 | Youssef | Tailscale approved by Youssef (`100.117.58.93`). `/opt/openziti/etc/ziti-edge-tunnel.env` (backup `.bak-20261128`): `ZITI_DNS_IP_RANGE='10.250.0.1/16'` (the default `100.64.0.0/10` is Tailscale's own range: the tunnel would have hijacked the route to the controller). Identity dir owned by the service user `ziti` (0770). `systemctl enable --now ziti-edge-tunnel`: enrolled, router1 connected, `gitea.ziti`/`grafana.ziti`/`wiki.ziti` intercepted. | Step 6 done: apps reachable only through the overlay from this laptop. |
| 21:51 | Youssef | Test: `ufw disable` → `gitea.ziti` unreachable after ~36 s; `ufw enable` → back after 62 s. | BF-09/BF-13 evidence through the overlay. |
| 20:55 | Youssef | VM created at `C:\lab\vms\demo-laptop\bob-laptop\` from the official Ubuntu 24.04 cloud OVA (SHA256 verified) with `ovftool`; 2 vCPU, 2 GB, 20 GB, VMware NAT (192.168.88.135). cloud-init via VMware `guestinfo` (user `bob`, `zt_lab` key, no password, sudo). Windows `~/.ssh/config`: `Host bob-laptop` (backup `config.bak-20261128`). | Step 6: demo employee laptop. |
| 20:57 | Youssef | Official apt repos + packages: `tailscale` 1.104.7, `ziti-edge-tunnel` 1.20.0 (OpenZiti `jammy` suite, the one published for 24.04), `osquery` 5.24.1, `wazuh-agent` 4.14.9 (held, manager 192.168.88.30, name `bob-laptop`). | |
| 20:59 | Youssef | `ufw` enabled (OpenSSH allowed). `zt-posture-probe` (+ timer, 15 s), `/etc/osquery/osquery.conf` (posture queries, same names/columns as Windows), Wazuh osquery wodle enabled (`ossec.conf.bak-20261128`). | BF-11 on Linux. |
| 21:01 | Youssef | Ziti enrollment JWT in `/opt/openziti/etc/identities/bob-laptop.jwt` (root 600, 24 h). `tailscale up --hostname=bob-laptop` started: **waiting for Youssef to approve the login link.** | |
