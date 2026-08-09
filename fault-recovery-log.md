# Fault Recovery Log

For each of the 4 conditions: inject -> observe real failure -> diagnose
from real evidence -> commit smallest fix -> rerun to green. Every row below
needs a real artifact locator (git commit hash, pcap frame/filter, nft
counter value, or eve.json event ID) — do not fill this in from expectation,
fill it in from what the real run actually produced.

## Fault 1 — Remove established-return handling on the finance path

| Step | UTC time | Evidence artifact | Locator | What it shows |
|---|---|---|---|---|
| Inject commit | | | git commit hash | |
| Observed failure | | test-results.xml (red) | test id | which NET-xx case failed and how |
| Diagnosis | | nft -j list ruleset snapshot | counter name/value | which rule/ordering caused it |
| Repair commit | | | git commit hash | |
| Green retest | | test-results.xml (green) | | full suite passing again |

Notes:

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
