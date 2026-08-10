# Fault 4 (D2) — green state evidence (post-repair)

Probe: `nc -zv -w 3 10.61.50.10 6432` from dmz (10.61.60.10), src_port 38915,
captured 2026-08-10 23:53:55 WAT (2026-08-10T20:53:55Z UTC).

## Mirror (still intact, as in red state)
fault4-sensor-green.pcap — sensor:eth1, filter `host 10.61.60.10 and port
6432`. 7 frames: full TCP session (SYN, SYN-ACK, ACK, FIN, ACK, PSH-ACK, RST).

## Detection restored (the actual repair)
`docker exec sensor grep '"src_port":38915' eve.json` — 3 matching alert
events, flow_id 877842660473217, sids 6432001 (session, x2) and 6432002
(SYN), both required signatures firing for this specific flow. Confirmed
scoped to this session's exact src_port, not aggregate eve.json noise.

## Config confirmed restored (live container)
`docker exec sensor cat /etc/suricata/suricata.yaml` rule-files:
  - dmz-visibility.rules
  - spoof-admin.rules
Both rules loaded on the running sensor, not just the rendered file.

make test: 28 passed, 3 skipped, 0 failed.
