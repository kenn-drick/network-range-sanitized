#!/usr/bin/env python3
"""Fault 3 (baseline, published): remove DMZ-to-server traffic from the
sensor mirror.

Excludes the dmz-facing interface from bootstrap.sh's tc-mirred mirror list.
nftables policy is untouched, so dmz->servers connections still succeed —
the fault is purely a visibility gap: the sensor NIC never receives a copy
of that traffic in the first place. Contrast with fault 4 (D2 private),
which leaves the mirror intact but blinds the sensor at the detection-rule
layer instead.
"""
from pathlib import Path

RENDER_PY = Path(__file__).resolve().parents[2] / "topology" / "render.py"

ANCHOR = 'mirrored = ["eth1"] + [ifc for _, ifc in zone_ifaces] + [inet_eth]'
INJECTED = (
    "mirrored = [\"eth1\"] + [ifc for name, ifc in zone_ifaces if name != \"dmz\"] "
    "+ [inet_eth]  # FAULT-3-dmz-excluded-from-mirror"
)


def main():
    text = RENDER_PY.read_text()
    if "FAULT-3-dmz-excluded-from-mirror" in text:
        print("fault 3 already injected — nothing to do")
        return
    if ANCHOR not in text:
        raise SystemExit("anchor line not found in render.py — has the file changed shape?")
    text = text.replace(ANCHOR, INJECTED, 1)
    RENDER_PY.write_text(text)
    print("fault 3 injected into topology/render.py — run `make render && make lab` next")


if __name__ == "__main__":
    main()
