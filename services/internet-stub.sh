#!/bin/sh
# Runs inside the `internet` node: represents the outside world for egress
# tests (guest/users/engineering/servers reaching out) and is the source for
# inbound-to-dmz / inbound-to-servers tests. Listens on 443 so outbound
# HTTPS tests have something real to connect to, and on 80/22 so we can
# confirm those inbound paths are rejected by the gateway before ever
# reaching a zone (not just rejected by the destination host).
set -eu
apk add --no-cache socat dnsmasq >/dev/null 2>&1 || true
socat -T60 TCP4-LISTEN:443,fork,reuseaddr SYSTEM:'echo internet-https-stub' &

# Public DNS stub (udp/53) for egress-DNS tests (NET-01, NET-13). Answers
# every query itself instead of forwarding upstream — this node has no real
# internet access inside the lab, so a forwarding resolver would fail
# regardless of the firewall's DNS-egress rule being correct, making the
# test meaningless. --no-resolv/--address answer everything with a fixed
# stub IP, giving a real, deterministic DNS response every time.
dnsmasq --no-daemon --no-resolv --port=53 --bind-interfaces \
  --listen-address=0.0.0.0 --address=/#/198.51.100.1 --address=/#/100::1 \
  --log-queries --log-facility=/var/log/dnsmasq.log &
