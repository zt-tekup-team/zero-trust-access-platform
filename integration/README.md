# Response engine (`zt_response.py`): BF-13 / BF-14

When a revocation rule fires (100210 firewall off; 100301 stolen password, later), Wazuh's `wazuh-execd` (root, on the manager) runs `zt_response.py` with the alert as JSON on stdin. The engine then:

1. maps `agent.name` → Keycloak user and the device's Ziti identity (`mapping.yml`);
2. logs the user out of Keycloak (client `zt-response`, `client_credentials`, roles `manage-users` and `view-users` only);
3. removes `#compliant` from the Ziti identity (Ziti identity `zt-response`, permissions `identity.read,identity.update`, client-certificate login; see `docs/ziti-least-privilege.md`);
4. sends a webhook (ntfy, Discord, Slack or raw JSON);
5. appends one JSON line to `/var/ossec/logs/zt-response.json` with `latency_s` = alert → revocation.

Steps 2 and 3 are independent: one failing doesn't stop the other. The AI enrichment (`ai_enrich.py`) is **not** in this path.

**Until Member 2 requires `#compliant` in the Dial policies (section 7, step 14), removing it has no effect on access.** Only the Keycloak logout bites until then. And a Keycloak logout alone doesn't stop the user from logging in again: the Ziti side is what keeps them out.

## Tests (offline, nothing leaves the machine)

```
python -m unittest discover -s integration/tests -v
python integration/zt_response.py --dry-run --alert integration/tests/fixtures/alert-100210.json --config <a config whose mapping_file points to integration/mapping.yml>
```

## Install on the Wazuh VM (NOT done yet: needs Youssef's sudo password)

Prerequisites:
- [ ] Keycloak client `zt-response` exists, with a service account and only the roles `manage-users` and `view-users` (step 2, Member 1).
- [x] Ziti identity `zt-response` created with `--permissions identity.read,identity.update`, enrolled **on the Wazuh VM** (28 Nov; done with `openssl` + `curl`, no ziti CLI) → `~wazuh/zt-response/zt-response.ziti.json`, tested 6/6. At install: `sudo install -o root -g root -m 600 ~wazuh/zt-response/zt-response.ziti.json /etc/zt-response/`, then delete the home copy.
- [ ] A notification topic or webhook chosen (e.g. a private, hard-to-guess ntfy.sh topic, free).

```bash
sudo install -d -o root -g root -m 700 /etc/zt-response
sudo install -o root -g root -m 600 mapping.yml /etc/zt-response/mapping.yml
sudo install -o root -g root -m 600 config.example.json /etc/zt-response/config.json   # then fill in the secret, as root
sudo install -o root -g wazuh -m 750 zt_response.py /var/ossec/active-response/bin/zt_response.py
```

`/var/ossec/etc/ossec.conf` (manager):

```xml
<command>
  <name>zt-response</name>
  <executable>zt_response.py</executable>
  <timeout_allowed>no</timeout_allowed>
</command>

<active-response>
  <command>zt-response</command>
  <location>server</location>
  <rules_id>100210</rules_id>   <!-- add 100301 once the rule exists -->
</active-response>

<localfile>
  <log_format>json</log_format>
  <location>/var/ossec/logs/zt-response.json</location>
</localfile>
```

Then run `sudo /var/ossec/bin/wazuh-analysisd -t` and `sudo systemctl restart wazuh-manager`. Execd's own errors go to `/var/ossec/logs/active-responses.log`.

To check on the first real run:
- the execd JSON envelope is read correctly (stateless script, no `check_keys` handshake);
- the `latency_s` field;
- that removing a role attribute in Ziti really ends an already-open connection (test with `curl` running against `gitea.ziti`).
