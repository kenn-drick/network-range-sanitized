#!/usr/bin/env python3
"""Fault 4 (D2 private condition): remove DMZ-to-server traffic from the
sensor mirror — via the detection-rule layer, not the network-mirror layer.

Unlike fault 3, the tc-mirred mirror is left fully intact: dmz-facing
traffic still physically reaches the sensor's NIC. What's removed is
`dmz-visibility.rules` from Suricata's loaded rule-files, so sids
6432001/6432002 never fire even though the packets are present. This is
the "prove the visibility gap" distinction the D2 overlay asks for: a raw
pcap taken on the sensor interface will show the dmz->servers session
(proving the mirror itself is fine), while eve.json will show no matching
alert (proving the detection layer is what's actually blind). Diagnosing
this fault requires exactly that comparison — that comparison is the
required evidence, not just "the alert didn't fire."
"""
from pathlib import Path

RENDER_PY = Path(__file__).resolve().parents[2] / "topology" / "render.py"

ANCHOR = "    lines.append('  - dmz-visibility.rules')"
INJECTED = "    # FAULT-4-D2-dmz-visibility-rules-unloaded (see faults/fault-4/NOTES.md)"


def main():
    text = RENDER_PY.read_text()
    if "FAULT-4-D2-dmz-visibility-rules-unloaded" in text:
        print("fault 4 already injected — nothing to do")
        return
    if ANCHOR not in text:
        raise SystemExit("anchor line not found in render.py — has the file changed shape?")
    text = text.replace(ANCHOR, INJECTED, 1)
    RENDER_PY.write_text(text)
    print("fault 4 (D2) injected into topology/render.py — run `make render && make lab` next")


if __name__ == "__main__":
    main()
