#!/usr/bin/env python3
"""Repairs fault 3 by restoring dmz's interface to the tc mirror list."""
from pathlib import Path

RENDER_PY = Path(__file__).resolve().parents[2] / "topology" / "render.py"

INJECTED = (
    "mirrored = [\"eth1\"] + [ifc for name, ifc in zone_ifaces if name != \"dmz\"] "
    "+ [inet_eth]  # FAULT-3-dmz-excluded-from-mirror"
)
RESTORED = 'mirrored = ["eth1"] + [ifc for _, ifc in zone_ifaces] + [inet_eth]'


def main():
    text = RENDER_PY.read_text()
    if INJECTED not in text:
        print("fault 3 not currently injected — nothing to repair")
        return
    text = text.replace(INJECTED, RESTORED, 1)
    RENDER_PY.write_text(text)
    print("fault 3 repaired in topology/render.py — run `make render` next")


if __name__ == "__main__":
    main()
