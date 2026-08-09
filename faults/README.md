# Fault Conditions — Injection, Diagnosis, Repair

All four faults are injected by patching `topology/render.py` (the actual
source of truth) and then running `make render && make lab`, never by
hand-editing the generated `nftables.conf` / `bootstrap.sh` / `suricata.yaml`
directly. This keeps the "no manually configured node" rule intact even
during fault injection: the fault is a code change, exactly like the fix.

Each `faults/fault-N/` directory contains:
- `NOTES.md` — what the fault does, which published test it should break,
  what evidence proves it, and how the repair is verified
- `inject.py` — applies the regression to `topology/render.py`
- `repair.py` — reverts it
- `inject.sh` / `repair.sh` — thin wrappers (`python3 inject.py "$@"`) so the
  Makefile targets `make fault-inject N=n` / `make fault-repair N=n` work

## Real-host procedure (per fault)

```bash
git checkout -b fault-N-inject
python3 faults/fault-N/inject.py
make render && make clean && make lab
python3 -m pytest tests/ -k "<the specific NET-xx case this fault breaks>" -v
#   ^ must FAIL here — save this as the "red" evidence (console output +
#     packet/counter/sensor evidence per NOTES.md)
git add -A && git commit -m "fault(N): inject <short description>"

python3 faults/fault-N/repair.py
make render
python3 -m pytest tests/ -v --junitxml=test-results.xml
#   ^ full suite must be green again
git add -A && git commit -m "fault(N): repair <short description>"
git checkout main && git merge --no-ff fault-N-inject
```

Record the fault -> failure -> diagnosis -> fix -> green-retest chain for
every condition in `fault-recovery-log.md`, with a raw artifact locator
(commit hash, pcap frame, nft counter, or eve.json event ID) for each step.

## The four conditions

| # | Condition | Published test it should break | Mechanism |
|---|---|---|---|
| 1 | Remove established-return handling on the finance path | `NET-16`/return-path counterpart of finance<->servers | Inserts a more-specific DROP for `servers->finance` established/related traffic *ahead of* the general `ct state established,related accept` rule |
| 2 | Broaden management ingress beyond its declared source | `NET-22` (admin SSH should be management-only) | Adds `users` alongside `management` as an accepted source for the finance admin-SSH rule |
| 3 (baseline) | Remove DMZ-to-server traffic from the sensor mirror | No `NET-xx` fails (traffic still flows) — this is an **observability** fault, proven via `detections/dmz-visibility.rules` sids 6432001/6432002 going silent while the connection still succeeds | Drops the dmz-facing interface from the `tc mirred` mirror list in `bootstrap.sh` |
| 4 (D2 private) | Same visibility gap, different mechanism, per the assigned overlay's instruction to "prove the visibility gap" specifically | Same as #3 — no `NET-xx` fails, sensor alert sids 6432001/6432002 go silent | Removes `dmz-visibility.rules` from Suricata's `rule-files` list — the mirrored packets **do** reach the sensor NIC (unlike fault #3), but Suricata has no rule loaded to alert on them. Proven by comparing a raw pcap taken on the sensor's `eth1` (packets present) against `eve.json` (no `6432001`/`6432002` alerts) |

Faults #3 and #4 produce the identical symptom (no dmz->servers alerts) from
two different root causes, which is exactly the distinction the D2 overlay
asks for: #3 is "the sensor never got the packets", #4 is "the sensor got
the packets but wasn't told to look for them." Diagnosing which one is live
requires the packet capture step, not just the alert log — that comparison
*is* the proof of the visibility gap.
