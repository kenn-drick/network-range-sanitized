# pcaps/

Empty in this scaffold. Real packet captures land here as
`collected-<timestamp>-<label>/` directories produced by
`scripts/collect-state.sh` — see README.md's reproduction order for when to
run it (clean baseline, and before/after each of the 4 fault conditions).

Do not commit huge or unrelated captures — each directory should be a
short, targeted capture (a few seconds around a specific test) with its own
`manifest.sha256`, not a continuous dump of the whole test run.
