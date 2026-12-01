#!/bin/bash
# Put one secret into /etc/zt-response/config.json without it ever appearing on screen,
# in shell history, in `ps`, or in sudo/auth logs (the value goes through stdin, not argv).
#
# Run it YOURSELF in an interactive terminal on the Wazuh VM:
#   ~/zt-response/set-secret.sh keycloak.client_secret
#   ~/zt-response/set-secret.sh groq.api_key
#   ~/zt-response/set-secret.sh notify.url          (e.g. https://ntfy.sh/<your-private-topic>)
set -euo pipefail
KEY="${1:?usage: set-secret.sh <dotted.key>}"
CONF="${2:-/etc/zt-response/config.json}"
case "$KEY" in *[!a-zA-Z0-9_.]*) echo "bad key name"; exit 1;; esac

read -r -s -p "Value for $KEY (typing is hidden): " VAL; echo
[ -n "$VAL" ] || { echo "empty, nothing saved"; exit 1; }

printf '%s' "$VAL" | sudo python3 -c '
import json, os, sys
key, path = sys.argv[1], sys.argv[2]
val = sys.stdin.read()
with open(path, encoding="utf-8") as f:
    cfg = json.load(f)
node = cfg
parts = key.split(".")
for k in parts[:-1]:
    node = node.setdefault(k, {})
node[parts[-1]] = val
st = os.stat(path)  # keep owner/group/mode (ai.json is root:wazuh 640)
tmp = path + ".tmp"
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump(cfg, f, indent=2)
os.chown(tmp, st.st_uid, st.st_gid)
os.chmod(tmp, st.st_mode & 0o777)
os.replace(tmp, path)
print("saved", key, "(%d characters)" % len(val))
' "$KEY" "$CONF"
unset VAL
