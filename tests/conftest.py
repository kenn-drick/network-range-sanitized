"""
conftest.py — shared fixtures for the acceptance suite.

Everything here assumes a live containerlab deployment (i.e. `make lab` has
already run). Tests do not stand up or tear down the lab themselves — that is
what `make test` orchestrates via the Makefile (`lab` is a prerequisite of
`test`). This keeps `pytest tests/` re-runnable against an already-running
lab during iterative debugging.
"""
import json
import re
import subprocess
import time
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]


def _topology_name() -> str:
    topo = yaml.safe_load((REPO_ROOT / "topology.clab.yml").read_text())
    return topo["name"]


def _container(node: str) -> str:
    return f"clab-{_topology_name()}-{node}"


def sh(cmd: list, timeout: int = 15) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def docker_exec(node: str, *args: str, timeout: int = 15) -> subprocess.CompletedProcess:
    return sh(["docker", "exec", _container(node), *args], timeout=timeout)


@pytest.fixture(scope="session")
def lab_running():
    """Fail fast with a clear message if `make lab` hasn't been run."""
    result = sh(["docker", "ps", "--format", "{{.Names}}"])
    names = result.stdout.splitlines()
    gw = _container("gateway")
    if gw not in names:
        pytest.exit(
            f"Gateway container '{gw}' is not running. Run `make lab` "
            f"before `make test` (or `make clean && make lab && make test` "
            f"for a full clean-state run).",
            returncode=2,
        )
    return True


@pytest.fixture(scope="session")
def zone_map():
    """zone name -> (container, host IP) derived straight from the rendered
    variant, so tests never hard-code addresses."""
    variant = yaml.safe_load((REPO_ROOT / "configs/variant/active.yml").read_text())
    oct_ = variant["second_octet"]
    offset = variant["zone_container_host_offset"]
    result = {}
    for zone in variant["zones"]:
        import ipaddress
        cidr = zone["cidr"].format(oct=oct_)
        ip = str(ipaddress.ip_network(cidr, strict=False).network_address + offset)
        result[zone["name"]] = {"container": zone["name"], "ip": ip}
    return result


@pytest.fixture(scope="session")
def internet_ip():
    """The internet node's real WAN-facing address (uplinks.internet in the
    variant file) -- NOT the container's management-network hostname. The
    'internet' zone lives outside variant['zones'] (it's a point-to-point
    uplink, not a segmented zone), so it needs its own derivation rather
    than falling back to Docker DNS, which only resolves to the mgmt
    network and never actually transits the gateway/firewall path."""
    import ipaddress
    variant = yaml.safe_load((REPO_ROOT / "configs/variant/active.yml").read_text())
    uplink = variant["uplinks"]["internet"]
    net = ipaddress.ip_network(uplink["cidr"], strict=False)
    return str(net.network_address + uplink["internet_ip_host"])


@pytest.fixture
def nft_counters(lab_running):
    """Live snapshot of gateway nftables counters, keyed by log prefix."""
    out = docker_exec("gateway", "nft", "-j", "list", "ruleset").stdout
    data = json.loads(out) if out.strip() else {"nftables": []}
    counters = {}
    for item in data.get("nftables", []):
        rule = item.get("rule")
        if not rule:
            continue
        comment = rule.get("comment", "")
        expr_str = json.dumps(rule.get("expr", []))
        m = re.search(r'"NF_[A-Z_]+ ?"', expr_str)
        prefix = m.group(0).strip('"').strip() if m else None
        for e in rule.get("expr", []):
            if "counter" in e:
                pkts = e["counter"].get("packets", 0)
                key = comment or prefix or "unlabeled"
                counters[key] = counters.get(key, 0) + pkts
    return counters


@pytest.fixture
def sensor_eve(lab_running):
    """Tail of the sensor's eve.json alert log, parsed as a list of dicts."""
    out = docker_exec("sensor", "sh", "-c", "tail -n 500 /var/log/suricata/eve.json 2>/dev/null || true").stdout
    events = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def wait_for(predicate, timeout=10, interval=0.5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()
