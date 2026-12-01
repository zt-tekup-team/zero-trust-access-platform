# Problem journal

Date, problem, cause, fix. Useful for the report ("difficulties met") and the jury questions.

| Date | Problem | Cause | Fix |
|---|---|---|---|
| Nov | Bridged VM lost its network after a Wi-Fi change | bridged mode follows the physical adapter | moved the VMs to VMware NAT |
| Nov | osquery refused its config | sample config with comments | clean JSON config |
| Nov | duplicate osquery results in Wazuh | two osquery wodle blocks | old block disabled |
| Nov | rule never matched | placeholder `if_sid` | real parent rule 24010 |
| Nov | some posture results missing | osquery denylist (slow queries get blocked) | `"denylist": false` |
| Nov | wrong latency numbers | Windows clock ~12 s ahead of the VMs | NTP on VMs; `w32tm /resync` before measuring |
| Nov | Ziti names `*.lab.local` unreachable | local names not resolvable across houses | Tailscale MagicDNS names in the advertised addresses |
| Nov | router heartbeat drops | router not on the controller's Docker network | router attached to `controller_ziti` |
| Nov | Ziti admin password lost | not saved after reset | reset, stored in `.env` only |
| Nov | Windows lost the route to the controller | Ziti Desktop Edge forces the controller route via the default gateway | client moved to a Linux demo VM; never install ZDE on the host |
| Nov | Wazuh VM disk full | vulnerability-detection database (13 GB) | module disabled |
| 27 Nov | temporary Keycloak admins still present | bootstrap admin flow | to delete after named admins exist (Member 1) |
| 28 Nov | Wazuh dropped alerts (`mapper_parsing_exception`) | `posture: null` vs object mapping | sync omits unknown fields; index template prepared |
| 28 Nov | Keycloak decoder broke every JSON log | child decoder under Wazuh's built-in `json` decoder | agent `out_format` prefix + own root decoder |
| 28 Nov | browsers refused the apps (`ERR_SSL_PROTOCOL_ERROR`) | Keycloak HSTS `includeSubDomains` forces HTTPS for the hostname on every port | apps served over HTTPS with `tailscale serve` (8001-8003) |
| 28 Nov | ufw could not log scans | Tailscale's `ts-input` accepts tailnet traffic before ufw | log-only chain in the mangle table (PREROUTING) |
| 28 Nov | access came back 30 s after an S1 revocation | the sync only knows device posture | revocation hold file written by the engine (15 min) |
| 28 Nov | step-ca certificates would expire overnight | 24 h default, VMs switched off, expired certs can't be renewed | 90-day maximum for the DB certificates + daily renewal timer |
| 28 Nov | osquery could not see the Linux firewall | osquery's `iptables` table reads legacy iptables; Ubuntu 24.04 uses nftables | root probe checks the live nft ruleset, osquery reports a marker file |
| 28 Nov | OPA tests failed after a lab exemption | tests read the live `data.json` | tests use fixed fixtures (`with data… as …`) |
| 28 Nov | revocation took 27 s | 2 Keycloak admin tokens (~4.5 s each over the relayed tailnet path) | one token reused for lookup + logout |
