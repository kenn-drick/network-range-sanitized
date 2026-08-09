# Fault 4 (D2 private condition) — Remove DMZ-to-server traffic from the sensor mirror

This is your assigned private D-set condition. Its text is intentionally
identical to baseline fault #3's — the overlay instructs you to "prove the
visibility gap" specifically, which is the cue that this fault must be
implemented and evidenced as a **distinct mechanism**, not a duplicate of
fault #3. See `faults/README.md` for why these two are kept separate.

## What breaks (and how it differs from fault 3)
The `tc mirred` mirror is untouched — dmz-facing packets DO physically
reach the sensor's NIC. What's removed is `dmz-visibility.rules` from
Suricata's `rule-files` list, so the sensor has no loaded rule that would
alert on that traffic even though it can see it.

## Expected failing evidence (collect BEFORE repair) — this IS the proof of the gap
1. `docker exec <sensor> tcpdump -i eth1 host <dmz_ip> and port 6432` —
   packets ARE present (unlike fault 3, where this capture is empty).
2. `eve.json` on the sensor — NO `sid:6432001`/`6432002` alerts for that
   same traffic, despite the pcap proving the packets arrived.
3. `docker exec <sensor> cat /etc/suricata/suricata.yaml` (or the rendered
   `configs/sensor/suricata.yaml`) — `dmz-visibility.rules` is absent from
   `rule-files`.

The pcap-present / eve.json-absent contrast **is** the required "prove the
visibility gap" evidence: it demonstrates the mirror is fine and isolates
the defect to the detection-rule layer, which a connectivity test or an
alert-log check alone cannot show.

## Diagnosis path
1. Confirm the session succeeds (policy fine): `nc -z dmz servers:6432`.
2. Capture on the sensor NIC — packets present.
3. Grep `eve.json` for sid 6432001/6432002 — absent.
4. Inspect the sensor's loaded rule-files — `dmz-visibility.rules` missing.
5. Conclude: mirror intact, detection blind — root cause is config, not
   topology/tc.

## Repair verification
After `faults/fault-4/repair.py` + `make render` + `make lab`:
- `dmz-visibility.rules` reappears in `rule-files`.
- A fresh dmz->servers session on tcp/6432 produces sid 6432001/6432002 in
  `eve.json`.
- Full suite green: `make test`.
