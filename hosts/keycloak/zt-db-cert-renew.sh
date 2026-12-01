#!/bin/sh
# Zero Trust BF-08: renew the step-ca certificates used for mTLS between the apps and their
# Postgres databases (keycloak <-> keycloak-db, wiki.js <-> wiki-db).
# `step ca renew` authenticates with the CURRENT certificate (mTLS to step-ca), so no password
# or provisioner key lives on this VM. It only renews when less than 30 days are left.
# Installed as /usr/local/sbin/zt-db-cert-renew, run daily by zt-db-cert-renew.timer.
set -u
B=/home/ubuntu/identity/db-certs
CA="--ca-url https://ziti.taild690d0.ts.net:9000 --root $B/root_ca.crt"
export STEPPATH=$B/.step
renewed=""
for c in keycloak-db/server wiki-db/server keycloak/client wiki/client; do
    if step certificate needs-renewal "$B/$c.crt" --expires-in 720h >/dev/null 2>&1; then
        if step ca renew "$B/$c.crt" "$B/$c.key" $CA --force >/dev/null 2>&1; then
            renewed="$renewed $c"; logger -t zt-db-cert-renew "renewed $c"
        else
            logger -p user.err -t zt-db-cert-renew "FAILED to renew $c"
        fi
    fi
done
case "$renewed" in
    *keycloak/client*) openssl pkcs8 -topk8 -nocrypt -outform DER -in $B/keycloak/client.key -out $B/keycloak/client.pk8
                       chown 1000:1000 $B/keycloak/client.pk8; chmod 600 $B/keycloak/client.pk8 ;;
esac
# Postgres re-reads its certificate on SIGHUP; Keycloak (pgjdbc) reads its files on each new
# connection; Wiki.js loads them once at start, so it is restarted.
case "$renewed" in *keycloak-db*) docker kill -s HUP identity-keycloak-db-1 >/dev/null ;; esac
case "$renewed" in *wiki-db*)     docker kill -s HUP identity-wiki-db-1 >/dev/null ;; esac
case "$renewed" in *wiki/client*) docker restart identity-wiki-1 >/dev/null ;; esac
for c in keycloak-db/server wiki-db/server keycloak/client wiki/client; do
    logger -t zt-db-cert-renew "$c valid until $(step certificate inspect $B/$c.crt --format json | python3 -c 'import sys,json; print(json.load(sys.stdin)["validity"]["end"])')"
done
