# Fault Recovery Log

For each of the 4 conditions: inject -> observe real failure -> diagnose
from real evidence -> commit smallest fix -> rerun to green. Every row below
needs a real artifact locator (git commit hash, pcap frame/filter, nft
counter value, or eve.json event ID) — do not fill this in from expectation,
fill it in from what the real run actually produced.

## Fault 1 — Remove established-return handling on the finance path

| Step | UTC time | Evidence artifact | Locator | What it shows |
|---|---|---|---|---|
| Inject commit | 2026-08-09T14:42:41Z | git commit | `f8762e0` | fault(1): inject established-return removal on finance path |
| Observed failure | 2026-08-09T14:42:41Z | test-results.xml (red) | NET-04, NET-16 | finance->servers payroll app (443) and payroll db (5432) both failed: observed allow=False |
| Diagnosis | 2026-08-09T14:42:41Z | pcaps/collected-20260809T144224Z-fault-1-red/nftables.json | rule comment `FAULT-1-finance-established-return-removed`, handle 20, counter packets 9 bytes 540 | a more-specific servers(eth5)->finance(eth3) drop on ct state established,related sat ahead of the generic accept rule, intercepting all finance-bound return traffic |
| Repair commit | 2026-08-09T14:43:54Z | git commit | `a4dcb5e` | fault(1): repair — established-return handling restored in topology/render.py |
| Correction note | — | — | — | a4dcb5e's own bundled retest was invalid — `make render` rewrites nftables.conf on disk but does not hot-reload the already-running gateway's live ruleset, so that retest ran against the still-faulted live rules. Caught and corrected below. |
| Green retest | 2026-08-09T14:47:52Z | test-results.xml (green) + pcaps/collected-20260809T144741Z-fault-1-green-confirmed | commit `0525c75`; live ruleset reload (nft -f /etc/nftables.conf) confirmed via grep -c "FAULT-1" = 0 | full suite green: 28 passed, 3 skipped |

Notes: the repair commit and the valid green-retest evidence are
intentionally two different commits (`a4dcb5e` then `0525c75`) — the first
retest bundled with the repair was stale due to nftables not hot-reloading
from a re-render; the correction commit re-verifies against the live
ruleset rather than silently overwriting the invalid evidence.


## Fault 2 — Broaden management ingress beyond its declared source

| Step | UTC time | Evidence artifact | Locator | What it shows |
|---|---|---|---|---|
| Inject commit | | | git commit hash | |
| Observed failure | | connection test / nft ruleset | | non-management source succeeded |
| Diagnosis | | nft -j list ruleset snapshot | rule iifname set | broadened source set identified |
| Repair commit | | | git commit hash | |
| Green retest | | test-results.xml (green) | | full suite passing again |

Notes:

## Fault 3 (baseline) — Remove DMZ-to-server traffic from the sensor mirror

| Step | UTC time | Evidence artifact | Locator | What it shows |
|---|---|---|---|---|
| Inject commit | | | git commit hash | |
| Observed gap | | sensor pcap (empty) vs gateway pcap (present) | interface/filter | traffic never reached sensor NIC |
| Diagnosis | | bootstrap.sh mirror list | missing interface | dmz iface absent from tc mirred loop |
| Repair commit | | | git commit hash | |
| Green retest | | sensor pcap + eve.json (sid 6432001/6432002 present) | | mirror + detection both restored |

Notes: this fault does NOT fail a NET-xx connectivity test (policy is
untouched) — the evidence is sensor-side, not a pytest result.

## Fault 4 (D2 private condition) — Remove DMZ-to-server traffic from the sensor mirror (detection-layer mechanism)

| Step | UTC time | Evidence artifact | Locator | What it shows |
|---|---|---|---|---|
| Inject commit | | | git commit hash | |
| Observed gap | | sensor pcap (PRESENT) vs eve.json (ABSENT for sid 6432001/6432002) | interface/filter + sid | mirror intact, detection blind — the visibility-gap proof |
| Diagnosis | | rendered configs/sensor/suricata.yaml `rule-files` list | missing entry | dmz-visibility.rules unloaded |
| Repair commit | | | git commit hash | |
| Green retest | | eve.json (sid 6432001/6432002 present again) | | detection restored |

Notes: contrast this row's pcap-present/eve.json-absent pairing against
fault 3's pcap-absent pairing — that contrast is the specific "prove the
visibility gap" evidence the D2 overlay asks for. Do not submit this
section without both pcap and eve.json locators captured at the same
moment in the fault window.
