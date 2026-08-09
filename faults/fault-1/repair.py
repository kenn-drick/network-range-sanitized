#!/usr/bin/env python3
"""Repairs fault 1 by removing the injected drop line."""
from pathlib import Path

RENDER_PY = Path(__file__).resolve().parents[2] / "topology" / "render.py"

INJECTED_LINE = (
    '    lines.append(f\'    iifname "{ifc["servers"]}" oifname "{ifc["finance"]}" '
    'ct state established,related counter log prefix "NF_SEGMENT_DENY " drop '
    'comment "FAULT-1-finance-established-return-removed"\')\n'
)


def main():
    text = RENDER_PY.read_text()
    if INJECTED_LINE not in text:
        print("fault 1 not currently injected — nothing to repair")
        return
    text = text.replace(INJECTED_LINE, "", 1)
    RENDER_PY.write_text(text)
    print("fault 1 repaired in topology/render.py — run `make render` next")


if __name__ == "__main__":
    main()
