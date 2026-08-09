#!/usr/bin/env python3
"""Repairs fault 2 by restoring the management-only admin-SSH rule."""
from pathlib import Path

RENDER_PY = Path(__file__).resolve().parents[2] / "topology" / "render.py"

INJECTED = (
    '    lines.append(f\'    iifname {{ "{ifc["management"]}", "{ifc["users"]}" }} oifname "{ifc["finance"]}" '
    'tcp dport 22 counter log prefix "NF_ADMIN_LOGIN " accept comment '
    '"FAULT-2-mgmt-ingress-broadened-to-users"\')'
)

RESTORED = (
    '    lines.append(f\'    iifname "{ifc["management"]}" oifname "{ifc["finance"]}" '
    'tcp dport 22 counter log prefix "NF_ADMIN_LOGIN " accept comment "NF_ADMIN_LOGIN-mgmt-to-finance-admin-ssh"\')'
)


def main():
    text = RENDER_PY.read_text()
    if INJECTED not in text:
        print("fault 2 not currently injected — nothing to repair")
        return
    text = text.replace(INJECTED, RESTORED, 1)
    RENDER_PY.write_text(text)
    print("fault 2 repaired in topology/render.py — run `make render` next")


if __name__ == "__main__":
    main()
