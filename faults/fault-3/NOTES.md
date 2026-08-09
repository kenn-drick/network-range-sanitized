# Fault 3 (baseline, published) — Remove DMZ-to-server traffic from the sensor mirror

## What breaks
This is an **observability** fault, not a policy fault: `dmz -> servers`
traffic on tcp/6432 still succeeds (nftables is untouched). What breaks is
that the sensor never receives a copy of it — the dmz-facing interface is
dropped from the `tc mirred` list in `bootstrap.sh`.

## Expected failing evidence (collect BEFORE repair)
- Connection test `dmz -> servers:6432` still succeeds — this is the whole
  point: policy tests (`NET-11`) will still PASS, which is exactly why this
  fault needs sensor-side evidence, not a connectivity test, to prove.
- `docker exec <sensor> tcpdump -i eth1 host <dmz_ip>` — captures **nothing**
  for dmz traffic (compare against a capture on the gateway's dmz-facing
  interface, which *does* show the traffic — the gap is specifically
  between gateway and sensor).
- `eve.json` on the sensor has no `sid:6432001`/`6432002` alerts despite a
  live dmz->servers session existing.

## Diagnosis path
1. Confirm the session succeeds (policy is fine): `nc -z dmz servers:6432`.
2. Confirm no sensor-side detection fires: grep `eve.json` for sid 6432001.
3. Confirm no packets arrive at the sensor NIC at all:
   `tcpdump -i eth1` on the sensor container during the test — silence here
   (as opposed to packets-present-but-unmatched, which is fault 4's
   signature) is what identifies this specifically as a *mirror* gap.
4. Inspect `bootstrap.sh`'s `for interface in ...` loop — the dmz-facing
   interface is absent from the mirror list.

## Repair verification
After `faults/fault-3/repair.py` + `make render` + `make lab`:
- dmz's interface reappears in the `tc mirred` loop.
- A fresh dmz->servers session produces both a sensor-side pcap frame AND
  an eve.json alert (sid 6432001/6432002).
- Full suite green: `make test`.
