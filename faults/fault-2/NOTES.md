# Fault 2 — Broaden management ingress beyond its declared source

## What breaks
The finance admin-SSH rule (`NF_ADMIN_LOGIN`) is widened to accept `users`
as a source, alongside `management`. A `users`-zone host can now open an
"admin" SSH session into finance, violating "only management may initiate
administration."

## Expected failing evidence (collect BEFORE repair)
- `nft -j list ruleset` shows the rule commented
  `FAULT-2-mgmt-ingress-broadened-to-users` with `iifname` matching both the
  management and users interfaces.
- A connection attempt from the `users` container to
  `finance:22` succeeds (it must not).
- `python3 -m pytest tests/test_control_matrix.py -k "NET-08 or NET-22"`
  — NET-08 (users -> network devices SSH, deny) is a closer analog if you
  add a users->finance:22 case locally; at minimum NET-22 (management ->
  finance admin SSH, allow) should be re-verified to confirm it's not a
  false positive from the broadened rule.

## Diagnosis path
1. Attempt `users` -> `finance:22` — succeeds (should not).
2. `nft -j list ruleset` — the accept rule's `iifname` set includes an
   interface that does not belong to management.
3. Compare against `configs/variant/active.yml` — no variant change
   justifies this; it's a rule-authoring regression, not an addressing one.

## Repair verification
After `faults/fault-2/repair.py` + `make render` + `make lab`:
- Rule reverts to `iifname "{management}"` only.
- `users` -> `finance:22` fails (times out / RST at the gateway).
- Full suite green: `make test`.
