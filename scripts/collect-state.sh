#!/usr/bin/env bash
# scripts/collect-state.sh — captures raw, hashable evidence from a live
# range into a timestamped directory, then hashes everything captured.
#
# Usage: bash scripts/collect-state.sh [output-dir] [label]
#   output-dir defaults to pcaps/collected-<UTC timestamp>
#   label is a free-text tag (e.g. "fault-1-red", "fault-1-green",
#         "clean-baseline") folded into the directory name and captured-at
#         file, so a reviewer can tell WHICH moment in the fault-recovery
#         cycle this snapshot represents.
set -euo pipefail

LABEL="${2:-snapshot}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="${1:-pcaps/collected-${TS}-${LABEL}}"
LAB_NAME="$(grep '^name:' topology.clab.yml | awk '{print $2}')"

mkdir -p "$OUT"
date -u +%FT%TZ > "$OUT/captured-at.txt"
echo "$LABEL" > "$OUT/label.txt"
echo "$LAB_NAME" > "$OUT/lab-name.txt"

containerlab inspect --name "$LAB_NAME" --format json > "$OUT/containerlab-inspect.json" || true
docker exec "clab-${LAB_NAME}-core" vtysh -c 'show ip route json' > "$OUT/routes.json" || true
docker exec "clab-${LAB_NAME}-gateway" nft -j list ruleset > "$OUT/nftables.json"
docker exec "clab-${LAB_NAME}-gateway" ip -j address > "$OUT/gateway-addresses.json"
docker logs "clab-${LAB_NAME}-sensor" > "$OUT/sensor-container.log" 2>&1 || true
docker exec "clab-${LAB_NAME}-sensor" sh -c 'cat /var/log/suricata/eve.json 2>/dev/null || true' > "$OUT/eve.json" || true

# short packet captures on the gateway's zone-facing interfaces and the
# sensor's mirror interface — 5 seconds each, enough to catch a probe run
# immediately preceding this collection.
for node_iface in "gateway:eth1" "gateway:eth8" "sensor:eth1"; do
  node="${node_iface%%:*}"
  iface="${node_iface##*:}"
  docker exec "clab-${LAB_NAME}-${node}" timeout 5 tcpdump -i "$iface" -w "/tmp/${node}-${iface}.pcap" 2>/dev/null || true
  docker cp "clab-${LAB_NAME}-${node}:/tmp/${node}-${iface}.pcap" "$OUT/${node}-${iface}.pcap" 2>/dev/null || true
done

find "$OUT" -type f ! -name manifest.sha256 -print0 | sort -z | xargs -0 shasum -a 256 > "$OUT/manifest.sha256"
echo "collected evidence -> $OUT"
