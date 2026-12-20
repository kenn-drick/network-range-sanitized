# Fault Recovery Log

For each of the 4 conditions: inject -> observe real failure -> diagnose
from real evidence -> commit smallest fix -> rerun to green. Every row below
needs a real artifact locator (git commit hash, pcap frame/filter, nft
counter value, or eve.json event ID) — do not fill this in from expectation,
fill it in from what the real run actually produced.

## Fault 1 — Remove established-return handling on the finance path

| Step | UTC time | Evidence artifact | Locator | What it shows |
|---|---|---|---|---|
| Inject commit | 2026-08-09T14:42:41Z | git commit | `506c9e7` | fault(1): inject established-return removal on finance path |
| Observed failure | 2026-08-09T14:42:41Z | test-results.xml (red) | NET-04, NET-16 | finance->servers payroll app (443) and payroll db (5432) both failed: observed allow=False |
| Diagnosis | 2026-08-09T14:42:41Z | pcaps/collected-20260809T144224Z-fault-1-red/nftables.json | rule comment `FAULT-1-finance-established-return-removed`, handle 20, counter packets 9 bytes 540 | a more-specific servers(eth5)->finance(eth3) drop on ct state established,related sat ahead of the generic accept rule, intercepting all finance-bound return traffic |
| Repair commit | 2026-08-09T14:43:54Z | git commit | `4c628a7` | fault(1): repair — established-return handling restored in topology/render.py |
| Correction note | — | — | — | 4c628a7's own bundled retest was invalid — `make render` rewrites nftables.conf on disk but does not hot-reload the already-running gateway's live ruleset, so that retest ran against the still-faulted live rules. Caught and corrected below. |
| Green retest | 2026-08-09T14:47:52Z | test-results.xml (green) + pcaps/collected-20260809T144741Z-fault-1-green-confirmed | commit `6a674c6`; live ruleset reload (nft -f /etc/nftables.conf) confirmed via grep -c "FAULT-1" = 0 | full suite green: 28 passed, 3 skipped |

Notes: the repair commit and the valid green-retest evidence are
intentionally two different commits (`4c628a7` then `6a674c6`) — the first
retest bundled with the repair was stale due to nftables not hot-reloading
from a re-render; the correction commit re-verifies against the live
ruleset rather than silently overwriting the invalid evidence.


## Fault 2 — Broaden management ingress beyond its declared source

| Step | UTC time | Evidence artifact | Locator | What it shows |
|---|---|---|---|---|
| Tooling fix | 2026-08-09T18:19:05Z | git commit | `972b4a1` | inject.py/repair.py ANCHOR strings were stale against post-counter-tagging comment text, causing `make fault-inject N=2` to fail silently while the pipeline kept running — this is corrected before any real fault-2 evidence below |
| Inject + red evidence | 2026-08-10T08:26:58Z | git commit + fault-2-red/nftables.json | `3bc1a9a`; rule handle 23, comment `FAULT-2-mgmt-ingress-broadened-to-users`, counter packets=1 bytes=60 | direct probe `nc -z users->10.61.20.10:22` returned exit 0 (permitted); live nft ruleset shows the broadened rule with a real packet hit from that probe; NET-22 correctly stays green throughout (fault only detectable via direct probe, per NOTES.md) |
| Repair commit | 2026-08-10T08:29:40Z | git commit | `f1ba94b` | fault(2): repair — management-only source restored in topology/render.py; nc probe re-run returns exit 1 (denied) |
| Correction note | — | — | — | f1ba94b's own bundled commit message inaccurately claimed "make test 28p/3s" — the actual post-repair full suite showed 2 failed (NET-03, NET-25), both `subprocess.TimeoutExpired` at the same 8s-wrapper/3s-nc pattern already seen on NET-21 before fault-2 was even injected. Isolated retest of NET-03/NET-25 alone passed cleanly (2 passed in 6.79s). Caught and corrected below rather than left standing. |
| Correction commit | 2026-08-10T08:38:40Z | git commit | `3867c71` | documents the inaccuracy in f1ba94b and records the isolated-retest evidence showing NET-03/NET-25 pass individually |
| Green retest | 2026-08-10T08:40:32Z | test-results.xml (green) | commit `df7a901` | full suite genuinely green: 28 passed, 3 skipped, 0 failed |

Notes: an earlier attempt at this fault (commits `79763f6`/`29379c5`, merged
as `a981404`, still visible on the orphaned `fault-2-inject` branch) is
**invalid** — `make fault-inject N=2` was silently failing due to the stale
anchor strings noted above, so that cycle's "green" result describes a
fault that was never actually live (confirmed via `nc` exit code 1 and zero
`FAULT-2` matches in the live ruleset at the time). That branch is left
untouched for transparency rather than deleted or rewritten; `972b4a1`
onward on `master` is the authoritative real cycle for Fault 2. Unlike
Fault 1, the inject and its red-state evidence landed in a single commit
(`3bc1a9a`) rather than separate inject/evidence commits — noted here so
the structure isn't mistaken for a missing artifact. A second, unrelated
false-positive was also caught and corrected mid-cycle (see Correction
note/commit above) — post-redeploy container timing flake, not a fault-2
regression, independently confirmed via the nc probe as the ground truth.

## Fault 3 (baseline) — Remove DMZ-to-server traffic from the sensor mirror

| Step | UTC time | Evidence artifact | Locator | What it shows |
|---|---|---|---|---|
| Inject + red evidence | 2026-08-10T14:43:41Z | git commit + fault-3-red/*.pcap | `2d95dc7`; gateway:eth8 dmz-sourced frames = 5 (ARP req, SYN, ACK, FIN, RST, filter `src host 10.61.60.10`), sensor:eth1 same filter = 0 | bootstrap.sh mirror loop confirmed missing eth8 (`topology/render.py:221`, rendered: `eth1 eth2 eth3 eth4 eth5 eth6 eth7 eth10`); dmz's own originated traffic never reaches the sensor NIC, while server-side replies (ingressing via eth5, unaffected) still do — asymmetric gap matches the mechanism exactly; NET-11 correctly stays green throughout (policy untouched, pure observability fault) |
| Repair + green evidence | 2026-08-10T14:52:02Z | git commit + fault-3-green/*.pcap + eve-alerts-6432.json | `de1d220`; gateway:eth8 = 5, sensor:eth1 = 5 (symmetric, same filter); eve.json signature_id 6432001/6432002, 33 total alert events, e.g. flow_id 995143226251880 at 2026-08-10T14:48:27Z, `10.61.60.10:34611 -> 10.61.50.10:6432` | mirror loop restored (eth8 back in bootstrap.sh); fresh dmz->servers session produces matching frames on both gateway and sensor AND fires both required sids; make test 28 passed, 3 skipped, 0 failed |
| Merge commit | 2026-08-10T14:52:14Z | git commit | `cd08237` | fault-3-inject branch merged into master |

Notes: this fault does NOT fail a NET-xx connectivity test (policy is
untouched) — NET-11 stayed green in both the red and green states, as
expected; the evidence is entirely sensor-side. Unlike Fault 1, inject and
its red-state evidence landed in a single commit (`2d95dc7`) rather than
separate commits, and likewise repair + green-state evidence landed as one
commit (`de1d220`) — same pattern as Fault 2, noted here so it isn't
mistaken for a missing artifact. A transient false alarm occurred mid-cycle:
an initial eve.json check used the wrong JSON key (`"sid":`) when Suricata
actually nests it as `alert.signature_id`, producing a false 0-count that
looked like a real detection gap. This was caught and corrected before any
evidence was committed — no invalid evidence was ever captured for this
fault, unlike the false-positive incidents in Faults 1 and 2.

## Fault 4 (D2 private condition) — Remove DMZ-to-server traffic from the sensor mirror (detection-layer mechanism)

| Step | UTC time | Evidence artifact | Locator | What it shows |
|---|---|---|---|---|
| Inject | 2026-08-10T20:23:23Z | git commit + topology/render.py diff | `a2108e8` | `dmz-visibility.rules` replaced with `FAULT-4-D2-dmz-visibility-rules-unloaded` marker at render.py:407; rendered suricata.yaml 24->23 lines; tc-mirred mirror left fully untouched (contrast with fault 3) |
| Red evidence | 2026-08-10T20:23:16Z | git commit + fault-4-red/fault4-sensor-red.pcap + eve-baseline-preexisting.txt | `2959f04`; sensor:eth1 pcap = 7 frames (full TCP session, src_port 33629), scoped `"src_port":33629` grep on eve.json = 0 matches (exit 1) | mirror intact (packets present) but detection blind (no alert for this specific flow) — the pcap-present/eve.json-absent contrast this fault requires; live sensor config (not just rendered file) confirmed `dmz-visibility.rules` absent from `rule-files`; NET-11/full matrix stayed green (28p/3s) throughout, policy untouched |
| Repair + green evidence | 2026-08-10T20:53:55Z | git commit + fault-4-green/fault4-sensor-green.pcap + eve-alerts-38915.json | `723a3ed`; sensor:eth1 pcap = 7 frames (src_port 38915), scoped `"src_port":38915` grep on eve.json = 3 alert events (flow_id 877842660473217), both sids 6432001 and 6432002 present | mirror still intact; detection restored — fresh dmz->servers session now fires both required sids, confirmed scoped to this exact flow, not aggregate eve.json history; live sensor config confirmed `dmz-visibility.rules` reloaded into `rule-files`; make test 28 passed, 3 skipped, 0 failed |

Notes: this fault does NOT fail a NET-xx connectivity test (policy is
untouched, same as fault 3) — NET-11 and the full matrix stayed green
throughout. The required "prove the visibility gap" contrast against
fault 3 is confirmed: fault 3 showed pcap-ABSENT on the sensor (mirror
broken, policy fine); fault 4 shows pcap-PRESENT but eve.json-ABSENT for
the matching flow (mirror fine, detection-rule layer blind) — mechanism
correctly isolated to `configs/sensor/suricata.yaml`'s `rule-files` list,
not `bootstrap.sh`'s mirror loop. This entire cycle was committed directly
to `master` (no `fault-4-inject` branch was created), same pattern as
fault 2 — confirmed via `git branch -v`, no merge step needed.

Two ordering notes, both benign and documented here so they aren't
mistaken for errors: (1) the inject commit (`a2108e8`) landed chronologically
*after* its own red-state evidence commit (`2959f04`) — the working-tree
diff to `render.py`/`suricata.yaml` was caught still-unstaged after the
evidence commit and committed immediately after; the evidence itself is
still valid since the fault was live in the running containers at
capture time, just not yet reflected in git. (2) The eve.json check
required scoping to each probe's specific `src_port` rather than a bare
sid grep, because `eve.json` accumulates alerts across the project's
entire history of redeploys — an unscoped grep for sids 6432001/6432002
returns dozens of historical matches from fault 3 and earlier fault-4 test
runs, which would look like a false green/red regardless of the fault's
actual state. Both red and green evidence above were independently
confirmed against the exact flow_id/src_port from that session's own pcap,
not the aggregate count.
