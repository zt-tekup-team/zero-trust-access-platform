#!/bin/sh
# Zero Trust BF-11 (Linux): osquery 5.x cannot see the firewall on Ubuntu 24.04 (its `iptables`
# table reads legacy iptables, Ubuntu uses the nftables backend). This root helper checks the LIVE
# ruleset and exposes the result as a marker file that osquery's `file` table reports.
# /run is tmpfs: after a reboot the marker is absent until the first check -> fail-closed.
M=/run/zt-posture
mkdir -p $M
if nft list chain ip filter ufw-user-input >/dev/null 2>&1 || nft list chain inet filter ufw-user-input >/dev/null 2>&1; then
    touch $M/firewall-good
else
    rm -f $M/firewall-good
fi
