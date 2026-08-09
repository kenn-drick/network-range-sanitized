#!/usr/bin/env python3
"""
render.py — generates every addressing-dependent artifact from the single
variant file (configs/variant/active.yml).

Usage:
    python3 topology/render.py [--variant PATH] [--out-root PATH]

This script is the "variant file only" mechanism required by the brief:
to move to a hidden addressing variant, replace configs/variant/active.yml
(or pass --variant pointing at a new file with the same schema) and re-run
this script. No other file in the repo needs to change.

Generated (all under --out-root, default = repo root):
    topology.clab.yml
    configs/gateway/nftables.conf
    configs/gateway/bootstrap.sh
    configs/core/frr.conf
    configs/sensor/suricata.yaml

Every generated file carries a header noting it is generated and from which
variant + source hash, so a reviewer never mistakes a generated artifact for
hand-authored code.
"""
import argparse
import hashlib
import ipaddress
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

GENERATED_BANNER = (
    "# GENERATED FILE — do not hand-edit.\n"
    "# Produced by topology/render.py from {variant_path} (sha256 {variant_hash})\n"
    "# Rendered at {ts} UTC. Re-run `make render` after changing the variant file.\n"
)


def load_variant(path: Path) -> dict:
    data = yaml.safe_load(path.read_text())
    oct_ = data["second_octet"]

    def fmt(cidr_tmpl: str) -> str:
        return cidr_tmpl.format(oct=oct_)

    for uplink in data["uplinks"].values():
        uplink["cidr"] = fmt(uplink["cidr"])
    for zone in data["zones"]:
        zone["cidr"] = fmt(zone["cidr"])
    return data


def host(cidr: str, offset: int) -> str:
    net = ipaddress.ip_network(cidr, strict=False)
    return str(net.network_address + offset)


def variant_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def banner(variant_path: Path, comment_prefix: str = "#") -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = GENERATED_BANNER.format(
        variant_path=variant_path, variant_hash=variant_hash(variant_path), ts=ts
    ).splitlines()
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# topology.clab.yml
# ---------------------------------------------------------------------------
def render_topology(v: dict, variant_path: Path) -> str:
    oct_ = v["second_octet"]
    core_uplink = v["uplinks"]["core"]
    inet_uplink = v["uplinks"]["internet"]
    gw_off = v["gateway_host_offset"]
    host_off = v["zone_container_host_offset"]

    lines = [banner(variant_path)]
    lines.append(f"name: netforge-a3-{v['variant_id'].lower()}")
    lines.append("topology:")
    lines.append("  nodes:")
    lines.append("    core:")
    lines.append("      kind: linux")
    lines.append("      image: quay.io/frrouting/frr:10.2.1")
    lines.append("      binds:")
    lines.append("        - configs/core/frr.conf:/etc/frr/frr.conf:ro")
    lines.append("      # network devices node: reachable ONLY by management (SSH/admin path)")
    lines.append("    gateway:")
    lines.append("      kind: linux")
    lines.append("      image: alpine:3.20")
    lines.append("      cmd: sleep infinity")
    lines.append("      binds:")
    lines.append("        - configs/gateway/bootstrap.sh:/bootstrap.sh:ro")
    lines.append("        - configs/gateway/nftables.conf:/etc/nftables.conf:ro")
    lines.append("        - configs/variant/active.yml:/variant/active.yml:ro")
    lines.append('      exec: ["sh /bootstrap.sh"]')
    lines.append("    sensor:")
    lines.append("      kind: linux")
    lines.append("      image: jasonish/suricata:7.0.8")
    lines.append("      cmd: -c /etc/suricata/suricata.yaml --af-packet=eth1 -vv")
    lines.append("      binds:")
    lines.append("        - configs/sensor/suricata.yaml:/etc/suricata/suricata.yaml:ro")
    lines.append("        - detections:/var/lib/suricata/rules:ro")
    lines.append("        - evidence:/var/log/suricata")
    lines.append("      # passive only: no default route, no forwarding capability granted")
    lines.append("    internet:")
    lines.append("      kind: linux")
    lines.append("      image: alpine:3.20")
    lines.append("      cmd: sleep infinity")
    lines.append("      binds:")
    lines.append("        - services/internet-stub.sh:/service.sh:ro")
    lines.append(
        '      exec: ["sh /service.sh", '
        '"ip address add 203.0.113.2/30 dev eth1", '
        '"ip route replace default via 203.0.113.1"]'
    )
    lines.append("      # represents the external world: a public web client/server stub")
    lines.append("      # and a target for outbound-egress tests")

    for zone in v["zones"]:
        name = zone["name"]
        cidr = zone["cidr"]
        gw_ip = host(cidr, gw_off)
        node_ip = host(cidr, host_off)
        prefixlen = ipaddress.ip_network(cidr, strict=False).prefixlen
        svc_bind = ""
        svc_exec = ""
        if name == "servers":
            svc_bind = "\n      binds:\n        - services/servers-stack.sh:/service.sh:ro"
            svc_exec = (
                f'\n      exec: ["ip address add {node_ip}/{prefixlen} dev eth1", '
                f'"sh /service.sh", "ip route replace default via {gw_ip}"]'
            )
        elif name == "dmz":
            svc_bind = "\n      binds:\n        - services/dmz-web.sh:/service.sh:ro"
            svc_exec = (
                f'\n      exec: ["ip address add {node_ip}/{prefixlen} dev eth1", '
                f'"sh /service.sh", "ip route replace default via {gw_ip}"]'
            )
        elif name == "finance":
            svc_bind = "\n      binds:\n        - services/finance-admin-ssh.sh:/service.sh:ro"
            svc_exec = (
                f'\n      exec: ["ip address add {node_ip}/{prefixlen} dev eth1", '
                f'"sh /service.sh", "ip route replace default via {gw_ip}"]'
            )
        else:
            svc_exec = (
                f'\n      exec: ["ip address add {node_ip}/{prefixlen} dev eth1", '
                f'"ip route replace default via {gw_ip}"]'
            )
        lines.append(f"    {name}:")
        lines.append("      kind: linux")
        lines.append("      image: alpine:3.20")
        lines.append("      cmd: sleep infinity")
        lines.append(f"      # zone: {name} | vlan {zone['vlan']} | cidr {cidr} | min_hosts {zone['min_hosts']}")
        lines.append(f"{svc_bind}{svc_exec}")

    lines.append("  links:")
    lines.append('    - endpoints: ["core:eth1", "gateway:eth1"]')
    eth_idx = 2
    zone_eth = {}
    for zone in v["zones"]:
        zone_eth[zone["name"]] = eth_idx
        lines.append(f'    - endpoints: ["gateway:eth{eth_idx}", "{zone["name"]}:eth1"]')
        eth_idx += 1
    sensor_eth = eth_idx
    lines.append(f'    - endpoints: ["gateway:eth{eth_idx}", "sensor:eth1"]')
    eth_idx += 1
    inet_eth = eth_idx
    lines.append(f'    - endpoints: ["gateway:eth{eth_idx}", "internet:eth1"]')

    lines.append("")
    lines.append("# Interface map (consumed by bootstrap.sh / nftables.conf / tests):")
    lines.append(f"# eth1  -> core uplink       {core_uplink['cidr']}")
    for zone in v["zones"]:
        lines.append(f"# eth{zone_eth[zone['name']]}  -> {zone['name']:<12} {zone['cidr']}")
    lines.append(f"# eth{sensor_eth} -> sensor (mirror, no L3)")
    lines.append(f"# eth{inet_eth} -> internet uplink   {inet_uplink['cidr']}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# configs/gateway/bootstrap.sh
# ---------------------------------------------------------------------------
def render_bootstrap(v: dict, variant_path: Path) -> str:
    oct_ = v["second_octet"]
    core = v["uplinks"]["core"]
    inet = v["uplinks"]["internet"]
    gw_off = v["gateway_host_offset"]

    lines = ["#!/bin/sh"]
    lines.append(banner(variant_path).rstrip("\n"))
    lines.append("set -eu")
    lines.append("apk add --no-cache nftables iproute2 iproute2-tc tcpdump socat")
    lines.append(f"ip address add {host(core['cidr'], core['gateway_ip_host'])}/30 dev eth1")

    eth_idx = 2
    zone_ifaces = []
    for zone in v["zones"]:
        gw_ip = host(zone["cidr"], gw_off)
        prefixlen = ipaddress.ip_network(zone["cidr"], strict=False).prefixlen
        lines.append(f"ip address add {gw_ip}/{prefixlen} dev eth{eth_idx}")
        zone_ifaces.append((zone["name"], f"eth{eth_idx}"))
        eth_idx += 1
    sensor_eth = f"eth{eth_idx}"
    eth_idx += 1
    inet_eth = f"eth{eth_idx}"
    lines.append(f"ip address add {host(inet['cidr'], inet['gateway_ip_host'])}/30 dev {inet_eth}")
    lines.append(f"ip link set {sensor_eth} promisc on")

    dmz_ifc_name = dict(zone_ifaces)["dmz"]
    lines.append("# Mirror every zone-facing and uplink interface's ingress traffic to the")
    lines.append(f"# sensor. This explicitly includes DMZ ({dmz_ifc_name}) so that the")
    lines.append("# dmz<->servers path stays observable — this is the path exercised by")
    lines.append("# baseline fault #3 and the D-set private fault; see faults/README.md.")
    mirrored = ["eth1"] + [ifc for _, ifc in zone_ifaces] + [inet_eth]
    lines.append(f'for interface in {" ".join(mirrored)}; do')
    lines.append('  tc qdisc add dev "$interface" clsact')
    lines.append(f'  tc filter add dev "$interface" ingress matchall action mirred egress mirror dev {sensor_eth}')
    lines.append("done")
    lines.append("sysctl -w net.ipv4.ip_forward=1")
    lines.append("# reverse-path filtering assists (but does not replace) the explicit")
    lines.append("# anti-spoof rules in nftables.conf — belt and suspenders for NET-28.")
    for interface in mirrored:
        lines.append(f"sysctl -w net.ipv4.conf.{interface}.rp_filter=1 || true")
    lines.append("nft -f /etc/nftables.conf")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# configs/gateway/nftables.conf
# ---------------------------------------------------------------------------
def render_nftables(v: dict, variant_path: Path) -> str:
    core = v["uplinks"]["core"]
    inet = v["uplinks"]["internet"]

    eth_idx = 2
    ifc = {}
    for zone in v["zones"]:
        ifc[zone["name"]] = f"eth{eth_idx}"
        eth_idx += 1
    sensor_ifc = f"eth{eth_idx}"
    eth_idx += 1
    inet_ifc = f"eth{eth_idx}"
    core_ifc = "eth1"

    cidr = {z["name"]: z["cidr"] for z in v["zones"]}
    server_ip = host(cidr["servers"], v["zone_container_host_offset"])
    dmz_ip = host(cidr["dmz"], v["zone_container_host_offset"])
    all_east_west = [core_ifc] + [ifc[z] for z in ifc]

    lines = [banner(variant_path)]
    lines.append("flush ruleset")
    lines.append("")
    lines.append("table inet segmentation {")
    lines.append("  # -------------------------------------------------------------------")
    lines.append("  # Anti-spoof: an interface may only carry packets whose source address")
    lines.append("  # actually belongs to that interface's own zone CIDR. Any zone-facing")
    lines.append("  # interface claiming a source address from another zone is a forged")
    lines.append("  # packet (e.g. NET-28: guest claiming to be inside management's subnet)")
    lines.append("  # and is dropped + logged distinctly from an ordinary policy deny.")
    lines.append("  chain spoof_guard {")
    lines.append("    type filter hook forward priority -10; policy accept;")
    for zone in v["zones"]:
        z_ifc = ifc[zone["name"]]
        others = ", ".join(f'{cidr[o["name"]]}' for o in v["zones"] if o["name"] != zone["name"])
        lines.append(
            f'    iifname "{z_ifc}" ip saddr {{ {others} }} counter log prefix "NF_SPOOF_DENY " drop'
            f'  comment "NF_SPOOF_DENY-{zone["name"]}-iface-cannot-claim-another-zone-source"'
        )
    lines.append("  }")
    lines.append("")
    lines.append("  chain forward {")
    lines.append("    type filter hook forward priority 0; policy drop;")
    lines.append("")
    lines.append("    # stateful return traffic for anything this policy already permitted")
    lines.append(f'    iifname "{ifc["servers"]}" oifname "{ifc["finance"]}" ct state established,related counter log prefix "NF_SEGMENT_DENY " drop comment "FAULT-1-finance-established-return-removed"')
    lines.append('    ct state established,related counter log prefix "NF_STATE_ESTABLISHED " accept')
    lines.append("")
    lines.append("    # --- management: the only zone allowed to INITIATE admin sessions ---")
    lines.append(f'    iifname "{ifc["management"]}" oifname "{core_ifc}" tcp dport 22 counter log prefix "NF_ADMIN_LOGIN " accept comment "NF_ADMIN_LOGIN-mgmt-to-network-devices-ssh"')
    lines.append(f'    iifname "{ifc["management"]}" oifname "{ifc["finance"]}" tcp dport 22 counter log prefix "NF_ADMIN_LOGIN " accept comment "NF_ADMIN_LOGIN-mgmt-to-finance-admin-ssh"')
    lines.append("    # (management -> guest admin SSH is deliberately NOT present: NET-23 deny)")
    lines.append("")
    lines.append("    # --- central DNS/NTP resolver on servers (guest excluded: guest is")
    lines.append("    #     internet-only and never reaches the internal servers zone) ---")
    dns_sources = [z for z in ifc if z not in ("guest", "servers")]
    dns_src_list = ", ".join(f'"{ifc[z]}"' for z in dns_sources)
    lines.append(f'    iifname {{ {dns_src_list} }} oifname "{ifc["servers"]}" udp dport {{ 53, 123 }} counter log prefix "NF_RESOLVER_ALLOW " accept comment "NF_RESOLVER_ALLOW-central-dns-ntp"')
    lines.append("")
    lines.append("    # --- finance <-> servers: payroll app (443) and payroll db (5432) ---")
    lines.append(f'    iifname "{ifc["finance"]}" oifname "{ifc["servers"]}" tcp dport {{ 443, 5432 }} counter log prefix "NF_CONN_ALLOW " accept comment "NF_CONN_ALLOW-finance-payroll-app-and-db"')
    lines.append("")
    lines.append("    # --- engineering <-> servers: code service (8443) ONLY, no payroll db ---")
    lines.append(f'    iifname "{ifc["engineering"]}" oifname "{ifc["servers"]}" tcp dport 8443 counter log prefix "NF_CONN_ALLOW " accept comment "NF_CONN_ALLOW-engineering-code-service"')
    lines.append("")
    lines.append("    # --- dmz <-> servers: single assigned app-to-db port (6432) ONLY ---")
    lines.append(f'    iifname "{ifc["dmz"]}" oifname "{ifc["servers"]}" tcp dport 6432 counter log prefix "NF_CONN_ALLOW " accept comment "NF_CONN_ALLOW-dmz-app-to-db-assigned-port"')
    lines.append("")
    lines.append("    # --- outbound-to-internet egress (HTTPS only, no plain HTTP) ---")
    egress_zones = ["users", "guest", "engineering", "servers"]
    egress_list = ", ".join(f'"{ifc[z]}"' for z in egress_zones)
    lines.append(f'    iifname {{ {egress_list} }} oifname "{inet_ifc}" tcp dport 443 counter log prefix "NF_EDGE_ALLOW " accept comment "NF_EDGE_ALLOW-https-egress"')
    dns_egress_zones = ["guest", "users"]
    dns_egress_list = ", ".join(f'"{ifc[z]}"' for z in dns_egress_zones)
    lines.append(f'    iifname {{ {dns_egress_list} }} oifname "{inet_ifc}" udp dport 53 counter log prefix "NF_RESOLVER_ALLOW " accept comment "NF_RESOLVER_ALLOW-internet-dns-resolver-path"')
    lines.append("    # DNS is tagged NF_RESOLVER_ALLOW (Suricata also emits a distinct")
    lines.append('    #  \'dns\' eve.json event type) regardless of whether it terminates at')
    lines.append("    # the internal servers resolver or transits to the internet — the")
    lines.append("    # published log category 'log at resolver' is about DNS protocol")
    lines.append("    # handling, not which side of the gateway answers it.")
    lines.append("    # (tcp dport 80 outbound is deliberately absent: NET-14 deny)")
    lines.append("")
    lines.append("    # --- inbound-from-internet to dmz: public web HTTPS only ---")
    lines.append(f'    iifname "{inet_ifc}" oifname "{ifc["dmz"]}" tcp dport 443 counter log prefix "NF_CONN_ALLOW " accept comment "NF_CONN_ALLOW-internet-to-dmz-public-web"')
    lines.append("    # (internet -> dmz on 80/22, and internet -> servers on anything, are")
    lines.append("    #  deliberately absent: NET-26, NET-27, NET-10 deny)")
    lines.append("")
    lines.append("    # --- sensor: passive only, never permitted to initiate anywhere ---")
    lines.append(f'    iifname "{sensor_ifc}" counter log prefix "NF_SEGMENT_DENY " drop comment "NF_SEGMENT_DENY-sensor-must-not-initiate"')
    lines.append("")
    lines.append('    counter log prefix "NF_SEGMENT_DENY " drop')
    lines.append("  }")
    lines.append("")
    lines.append("  chain input {")
    lines.append("    type filter hook input priority 0; policy drop;")
    lines.append("    ct state established,related accept")
    lines.append("    iifname lo accept")
    lines.append(f'    iifname "{ifc["management"]}" tcp dport 22 counter log prefix "NF_ADMIN_LOGIN " accept comment "NF_ADMIN_LOGIN-mgmt-to-gateway-itself"')
    lines.append('    icmp type echo-request counter accept')
    lines.append('    counter log prefix "NF_SEGMENT_DENY " drop')
    lines.append("  }")
    lines.append("")
    lines.append("  chain postrouting {")
    lines.append("    type nat hook postrouting priority 100;")
    for z in egress_zones + ["guest"]:
        pass
    for z in egress_zones:
        lines.append(f'    iifname "{ifc[z]}" oifname "{inet_ifc}" masquerade comment "nat-{z}-egress"')
    lines.append("  }")
    lines.append("")
    gw_wan_ip = host(inet["cidr"], v["gateway_host_offset"])
    lines.append("  chain prerouting_dnat {")
    lines.append("    type nat hook prerouting priority -100;")
    lines.append("    # Scoped to the gateway's own published WAN address ONLY. Without")
    lines.append("    # 'ip daddr' here, this rule would DNAT *every* inbound tcp/443")
    lines.append("    # connection to dmz regardless of the client's intended destination —")
    lines.append("    # e.g. a probe aimed straight at servers' IP would get silently")
    lines.append("    # redirected to dmz and appear to 'succeed', masking a real deny-path")
    lines.append("    # failure (NET-10: internet -> servers must stay denied).")
    lines.append(f'    iifname "{inet_ifc}" ip daddr {gw_wan_ip} tcp dport 443 dnat ip to {dmz_ip}:443 comment "publish-dmz-web"')
    lines.append("  }")
    lines.append("}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# configs/core/frr.conf
# ---------------------------------------------------------------------------
def render_frr(v: dict, variant_path: Path) -> str:
    core = v["uplinks"]["core"]
    core_ip = host(core["cidr"], core["core_ip_host"])
    gw_ip = host(core["cidr"], core["gateway_ip_host"])
    supernet = f"10.{v['second_octet']}.0.0/16"
    lines = [banner(variant_path)]
    lines.append("frr defaults traditional")
    lines.append("hostname nf-core")
    lines.append("service integrated-vtysh-config")
    lines.append("!")
    lines.append("interface eth1")
    lines.append(f" ip address {core_ip}/30")
    lines.append("!")
    lines.append(f"ip route {supernet} {gw_ip}")
    lines.append("line vty")
    lines.append(" login")
    lines.append("!")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# configs/sensor/suricata.yaml
# ---------------------------------------------------------------------------
def render_suricata(v: dict, variant_path: Path) -> str:
    supernet = f"10.{v['second_octet']}.0.0/16"
    lines = [banner(variant_path)]
    lines.append('%YAML 1.1')
    lines.append('---')
    lines.append('vars:')
    lines.append('  address-groups:')
    lines.append(f'    HOME_NET: "[{supernet}]"')
    lines.append('    EXTERNAL_NET: "!$HOME_NET"')
    lines.append('af-packet:')
    lines.append('  - interface: eth1')
    lines.append(f"    cluster-id: {v['second_octet']}")
    lines.append('    cluster-type: cluster_flow')
    lines.append('outputs:')
    lines.append('  - eve-log:')
    lines.append('      enabled: yes')
    lines.append('      filetype: regular')
    lines.append('      filename: eve.json')
    lines.append('      types: [alert, flow, dns, http, tls, anomaly]')
    lines.append('default-rule-path: /var/lib/suricata/rules')
    lines.append('rule-files:')
    lines.append('  - dmz-visibility.rules')
    lines.append('  - spoof-admin.rules')
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="configs/variant/active.yml")
    ap.add_argument("--out-root", default=".")
    args = ap.parse_args()

    out_root = Path(args.out_root)
    variant_path = Path(args.variant)
    v = load_variant(variant_path)

    targets = {
        out_root / "topology.clab.yml": render_topology(v, variant_path),
        out_root / "configs/gateway/nftables.conf": render_nftables(v, variant_path),
        out_root / "configs/gateway/bootstrap.sh": render_bootstrap(v, variant_path),
        out_root / "configs/core/frr.conf": render_frr(v, variant_path),
        out_root / "configs/sensor/suricata.yaml": render_suricata(v, variant_path),
    }
    for path, content in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        print(f"rendered {path} ({len(content.splitlines())} lines)")

    print(f"\nvariant: {v['variant_id']} (second_octet={v['second_octet']}) from {variant_path}")
    print(f"variant sha256: {variant_hash(variant_path)}")


if __name__ == "__main__":
    sys.exit(main())
