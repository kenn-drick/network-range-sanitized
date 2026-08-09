#!/usr/bin/env python3
"""Fault 2: broaden management ingress beyond its declared source.

Widens the finance admin-SSH rule's source-interface set to also accept
`users`, so a zone other than management can open an "admin" SSH session —
a direct violation of "management may initiate admin sessions; no other
zone may."
"""
from pathlib import Path

RENDER_PY = Path(__file__).resolve().parents[2] / "topology" / "render.py"

ANCHOR = (
    '    lines.append(f\'    iifname "{ifc["management"]}" oifname "{ifc["finance"]}" '
    'tcp dport 22 counter log prefix "NF_ADMIN_LOGIN " accept comment "NF_ADMIN_LOGIN-mgmt-to-finance-admin-ssh"\')'
)

INJECTED = (
    '    lines.append(f\'    iifname {{ "{ifc["management"]}", "{ifc["users"]}" }} oifname "{ifc["finance"]}" '
    'tcp dport 22 counter log prefix "NF_ADMIN_LOGIN " accept comment '
    '"FAULT-2-mgmt-ingress-broadened-to-users"\')'
)


def main():
    text = RENDER_PY.read_text()
    if "FAULT-2-mgmt-ingress-broadened-to-users" in text:
        print("fault 2 already injected — nothing to do")
        return
    if ANCHOR not in text:
        raise SystemExit("anchor line not found in render.py — has the file changed shape?")
    text = text.replace(ANCHOR, INJECTED, 1)
    RENDER_PY.write_text(text)
    print("fault 2 injected into topology/render.py — run `make render && make lab` next")


if __name__ == "__main__":
    main()
