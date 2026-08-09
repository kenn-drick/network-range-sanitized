#!/bin/sh
# Runs inside the `servers` zone container. Minimal, dependency-light stand-ins
# for the internal services so that reachability tests exercise a real
# listening socket rather than a closed port (a closed port and a
# firewall-dropped port are NOT the same test — this makes the distinction
# meaningful: NET-* "deny" cases must be blocked at the gateway, not merely
# absent on the server).
set -eu
apk add --no-cache socat bind-tools dnsmasq >/dev/null 2>&1 || true

# central DNS/NTP resolver (udp/53, udp/123). --no-resolv/--address answer
# every query directly instead of forwarding upstream, so the resolver gives
# a real deterministic response regardless of whether this lab has actual
# internet access — otherwise probes like NET-29 (established return
# traffic, ridden on a DNS query) fail on resolution, not on the firewall.
dnsmasq --no-daemon --no-resolv --port=53 --bind-interfaces \
  --listen-address=0.0.0.0 --address=/#/198.51.100.1 --address=/#/100::1 \
  --log-queries --log-facility=/var/log/dnsmasq.log &
socat -T60 UDP4-LISTEN:123,fork,reuseaddr SYSTEM:'echo ntp-stub' &

# payroll app (tcp/443) and payroll db (tcp/5432) — finance only
socat -T60 TCP4-LISTEN:443,fork,reuseaddr SYSTEM:'echo payroll-app-stub' &
socat -T60 TCP4-LISTEN:5432,fork,reuseaddr SYSTEM:'echo payroll-db-stub' &

# code service (tcp/8443) — engineering only
socat -T60 TCP4-LISTEN:8443,fork,reuseaddr SYSTEM:'echo code-service-stub' &

# dmz app-to-db assigned port (tcp/6432) — dmz only
socat -T60 TCP4-LISTEN:6432,fork,reuseaddr SYSTEM:'echo dmz-assigned-db-stub' &

