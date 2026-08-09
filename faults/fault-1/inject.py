#!/usr/bin/env python3
"""Fault 1: remove established-return handling on the finance path.

Inserts a specific DROP for servers->finance ct state established/related
traffic IMMEDIATELY BEFORE the general established/related accept rule, so
finance's return traffic (e.g. the reply half of finance<->servers payroll
sessions) is dropped even though the blanket rule would otherwise cover it.
nftables evaluates rules top-to-bottom in a chain, so rule order is what
makes this fault effective — this is deliberate: it demonstrates that fault
injection here is a genuine policy defect, not a cosmetic no-op.
"""
from pathlib import Path

RENDER_PY = Path(__file__).resolve().parents[2] / "topology" / "render.py"

ANCHOR = '    lines.append(\'    ct state established,related counter log prefix "NF_STATE_ESTABLISHED " accept\')'

INJECTED = (
    '    lines.append(f\'    iifname "{ifc["servers"]}" oifname "{ifc["finance"]}" '
    'ct state established,related counter log prefix "NF_SEGMENT_DENY " drop '
    'comment "FAULT-1-finance-established-return-removed"\')\n'
    + ANCHOR
)


def main():
    text = RENDER_PY.read_text()
    if "FAULT-1-finance-established-return-removed" in text:
        print("fault 1 already injected — nothing to do")
        return
    if ANCHOR not in text:
        raise SystemExit("anchor line not found in render.py — has the file changed shape?")
    text = text.replace(ANCHOR, INJECTED, 1)
    RENDER_PY.write_text(text)
    print("fault 1 injected into topology/render.py — run `make render && make lab` next")


if __name__ == "__main__":
    main()
