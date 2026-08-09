#!/bin/sh
# GENERATED FILE — do not hand-edit.
# Produced by topology/render.py from configs/variant/active.yml (sha256 e8042eca64e9baf743727a48c820f03029d8af1ca0951e5df5f7169dcd53f167)
# Rendered at 2026-08-09T14:41:48Z UTC. Re-run `make render` after changing the variant file.
set -eu
apk add --no-cache nftables iproute2 iproute2-tc tcpdump socat
ip address add 10.61.254.2/30 dev eth1
ip address add 10.61.40.1/24 dev eth2
ip address add 10.61.20.1/26 dev eth3
ip address add 10.61.30.1/25 dev eth4
ip address add 10.61.50.1/27 dev eth5
ip address add 10.61.10.1/27 dev eth6
ip address add 10.61.70.1/24 dev eth7
ip address add 10.61.60.1/28 dev eth8
ip address add 203.0.113.1/30 dev eth10
ip link set eth9 promisc on
# Mirror every zone-facing and uplink interface's ingress traffic to the
# sensor. This explicitly includes DMZ (eth8) so that the
# dmz<->servers path stays observable — this is the path exercised by
# baseline fault #3 and the D-set private fault; see faults/README.md.
for interface in eth1 eth2 eth3 eth4 eth5 eth6 eth7 eth8 eth10; do
  tc qdisc add dev "$interface" clsact
  tc filter add dev "$interface" ingress matchall action mirred egress mirror dev eth9
done
sysctl -w net.ipv4.ip_forward=1
# reverse-path filtering assists (but does not replace) the explicit
# anti-spoof rules in nftables.conf — belt and suspenders for NET-28.
sysctl -w net.ipv4.conf.eth1.rp_filter=1 || true
sysctl -w net.ipv4.conf.eth2.rp_filter=1 || true
sysctl -w net.ipv4.conf.eth3.rp_filter=1 || true
sysctl -w net.ipv4.conf.eth4.rp_filter=1 || true
sysctl -w net.ipv4.conf.eth5.rp_filter=1 || true
sysctl -w net.ipv4.conf.eth6.rp_filter=1 || true
sysctl -w net.ipv4.conf.eth7.rp_filter=1 || true
sysctl -w net.ipv4.conf.eth8.rp_filter=1 || true
sysctl -w net.ipv4.conf.eth10.rp_filter=1 || true
nft -f /etc/nftables.conf
