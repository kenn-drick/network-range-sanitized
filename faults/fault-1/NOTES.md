# Fault 1 — Remove established-return handling on the finance path

## What breaks
`servers -> finance` reply traffic for any session finance opened (payroll
app tcp/443, payroll db tcp/5432) gets dropped by the injected rule even
though the general `ct state established,related accept` rule would
otherwise allow it — because the injected rule is more specific and sits
earlier in the `forward` chain.

## Expected failing evidence (collect BEFORE repair)
- `docker exec <gateway> nft -j list ruleset` — the `NF_SEGMENT_DENY`
  counter on the rule commented `FAULT-1-finance-established-return-removed`
  will increment on every finance<->servers session attempt.
- A `tcpdump`/pcap taken on the gateway's finance-facing interface showing
  the initial SYN succeed but the response failing to return (or the
  finance-side client observing a connection timeout after the initial
  handshake).
- `python3 -m pytest tests/test_control_matrix.py -k "NET-04 or NET-16"`
  (finance<->servers payroll app / payroll db cases) — should FAIL.

## Diagnosis path
1. Confirm the SYN reaches servers (nftables `NF_CONN_ALLOW` counter for
   finance->servers increments normally).
2. Confirm the reply never reaches finance (new `NF_SEGMENT_DENY` counter
   increments on the fault rule specifically, not the generic drop).
3. `nft -j list ruleset` rule order shows the fault rule ordered before the
   general established-accept rule — this ordering is the root cause.

## Repair verification
After `faults/fault-1/repair.py` + `make render` + `make lab`:
- Fault rule comment is gone from `nftables.conf`.
- `pytest tests/test_control_matrix.py -k "NET-04 or NET-16"` passes.
- Full suite green: `make test`.
