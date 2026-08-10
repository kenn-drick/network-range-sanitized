# Fault 4 (D2) — red state evidence

Probe: `nc -zv -w 3 10.61.50.10 6432` from dmz (10.61.60.10), src_port 33629,
captured 2026-08-10 ~23:23:16 WAT (~20:23 UTC).

## Mirror is intact (unlike fault 3)
fault4-sensor-red.pcap — captured on sensor:eth1, filter `host 10.61.60.10 and
port 6432`. 7 frames: full TCP handshake + data + teardown (SYN, SYN-ACK, ACK,
FIN, ACK, PSH-ACK, RST). Packets physically reach the sensor NIC.

## Detection is blind (the actual fault)
`docker exec sensor grep '"src_port":33629' eve.json` — zero matches
(confirmed exit 1). No alert for sids 6432001/6432002 fired for this specific
flow, despite the packets being present in the pcap above.

Note: eve.json is a persistent, ever-growing log across the whole project's
redeploys (entries observed from 2026-08-09T07:13 through prior sessions).
A raw grep for sids 6432001/6432002 returns many historical matches from
earlier fault-3 cycles and test runs — that noise is NOT evidence about this
fault. The only valid check is scoping to this session's specific flow
(src_port 33629) or timestamp window, both of which come back empty.

## Root cause confirmed live (not just rendered-to-disk)
`docker exec sensor cat /etc/suricata/suricata.yaml` shows rule-files:
  - spoof-admin.rules
`dmz-visibility.rules` absent from the RUNNING container's actual config,
not just the pre-deploy rendered file (topology/render.py:407 patched,
FAULT-4-D2-dmz-visibility-rules-unloaded marker present).

NET-11 / full control matrix stays green throughout (28p/3s) — this is a
pure detection-layer fault, policy is untouched.
