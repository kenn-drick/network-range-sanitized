#!/bin/sh
# Runs inside the `dmz` zone container: a minimal public web stub on tcp/443
# (reached via the gateway's DNAT rule) and a plain-80 listener that MUST
# stay unreachable from the internet (NET-26 proves the firewall, not the
# absence of a service, is what blocks it).
set -eu
apk add --no-cache socat >/dev/null 2>&1 || true
socat -T60 TCP4-LISTEN:443,fork,reuseaddr SYSTEM:'echo dmz-public-web-stub' &
socat -T60 TCP4-LISTEN:80,fork,reuseaddr SYSTEM:'echo dmz-plain-http-should-be-firewalled' &
