#!/bin/sh
# Zero Trust project, scenarios S3 (scan, rule 100310) and S4 (lateral move to a DB, rule 100320).
# Installed as /usr/local/sbin/zt-probe-log on the keycloak VM, run by zt-probe-log.service.
#
# LOG-ONLY: these rules never accept or drop anything, so they cannot lock anyone out.
# They live in the mangle table (PREROUTING), which sees every packet before Tailscale's
# `ts-input -i tailscale0 -j ACCEPT` and before Docker's chains: ufw would see nothing from the
# tailnet, this does. Only NEW TCP connections to the host itself, from the tailnet or the LAN.
#   ZT-DB-PROBE:  a database port (never published: any attempt is suspicious)        -> S4
#   ZT-PROBE:     any port that is not a published service (22, 80, 443, 3000-3002,
#                 8001-8003 = tailscale serve HTTPS for the apps)                        -> S3
# Kernel messages reach Wazuh through journald (agent pc1-keycloak).
#
# Usage: zt-probe-log start | stop
set -eu
CHAIN=ZT-PROBE
IFACES="tailscale0 enp0s8"
DB_PORTS="5432,3306,1433,27017,6379"
OPEN_PORTS="22,80,443,3022"   # step 7: apps only via Ziti (3022 = router2 edge listener, mTLS)

ipt() { iptables -w -t mangle "$@"; }

stop() {
  for i in $IFACES; do
    while ipt -C PREROUTING -i "$i" -j $CHAIN 2>/dev/null; do ipt -D PREROUTING -i "$i" -j $CHAIN; done
  done
  ipt -F $CHAIN 2>/dev/null || true
  ipt -X $CHAIN 2>/dev/null || true
}

start() {
  stop
  ipt -N $CHAIN
  ipt -A $CHAIN -m addrtype ! --dst-type LOCAL -j RETURN
  ipt -A $CHAIN -p tcp --syn -m conntrack --ctstate NEW -m multiport --dports "$DB_PORTS" \
      -m limit --limit 30/min --limit-burst 30 -j LOG --log-prefix "ZT-DB-PROBE: " --log-level 4
  ipt -A $CHAIN -p tcp --syn -m conntrack --ctstate NEW -m multiport ! --dports "$OPEN_PORTS,$DB_PORTS" \
      -m limit --limit 60/min --limit-burst 60 -j LOG --log-prefix "ZT-PROBE: " --log-level 4
  ipt -A $CHAIN -j RETURN
  for i in $IFACES; do ipt -I PREROUTING 1 -i "$i" -j $CHAIN; done
}

case "${1:-}" in
  start) start ;;
  stop) stop ;;
  *) echo "usage: $0 start|stop" >&2; exit 2 ;;
esac
