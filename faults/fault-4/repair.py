#!/usr/bin/env python3
"""Repairs fault 4 by restoring dmz-visibility.rules to Suricata's rule-files."""
from pathlib import Path

RENDER_PY = Path(__file__).resolve().parents[2] / "topology" / "render.py"

INJECTED = "    # FAULT-4-D2-dmz-visibility-rules-unloaded (see faults/fault-4/NOTES.md)"
RESTORED = "    lines.append('  - dmz-visibility.rules')"


def main():
    text = RENDER_PY.read_text()
    if INJECTED not in text:
        print("fault 4 not currently injected — nothing to repair")
        return
    text = text.replace(INJECTED, RESTORED, 1)
    RENDER_PY.write_text(text)
    print("fault 4 (D2) repaired in topology/render.py — run `make render` next")


if __name__ == "__main__":
    main()
