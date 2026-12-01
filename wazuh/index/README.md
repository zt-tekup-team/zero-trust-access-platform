# Index template: `zt-posture`

**Why:** OpenSearch fixes a field's type from the first document of each daily index
(`wazuh-alerts-4.x-YYYY.MM.DD`). If the first `posture` value of the day was the string `"null"`, the
field became `keyword` and every later alert with a real posture object was rejected by the indexer
(Filebeat: `failed to parse field [data.input.posture] of type [keyword]`). That happened on
27 and 28 Nov 2026 to OPA decisions (100235) and one zt-sync alert (100230).

The source is fixed (`zt_sync.py` no longer sends null), and this template makes it impossible to
come back: `data.posture` and `data.input.posture` are always objects. `order: 1` merges it on top
of Wazuh's own template (`order: 0`), without touching it.

**Install (Youssef, once; curl asks for the indexer `admin` password):**
```powershell
Get-Content -Raw wazuh\index\zt-posture-template.json | ssh wazuh "cat > /tmp/zt-posture-template.json"
ssh -t wazuh "curl -sk -u admin -X PUT https://127.0.0.1:9200/_template/zt-posture -H 'Content-Type: application/json' --data-binary @/tmp/zt-posture-template.json; echo; rm /tmp/zt-posture-template.json"
```
Expected answer: `{"acknowledged":true}`. It applies from the next daily index (01:00 CET).
Check: `curl -sk -u admin https://127.0.0.1:9200/_template/zt-posture`.
