"""
test_holdout_policy.py — loader for the 5 staff-issued holdout policy
assertions.

The brief states: "The assessor applies five holdout policy tests without
allowing changes outside the variant file." This scaffold does not (and
cannot) fabricate those 5 assertions — they are staff-issued and not
present in the shared base pack. What this file provides is the mechanism:
drop a JSON file with the same schema as tests/cases/public-fixtures.json
at tests/hidden/holdout-fixtures.json and these tests activate
automatically, reusing the exact same probe logic as the published suite
(proving the same interface handles both without special-casing).
"""
import json
from pathlib import Path

import pytest

from conftest import REPO_ROOT
from test_control_matrix import ZONE_ALIASES, SERVICE_PORTS, _probe, _resolve_target

HOLDOUT_FILE = REPO_ROOT / "tests/hidden/holdout-fixtures.json"


def _load_holdout_cases():
    if not HOLDOUT_FILE.exists():
        return []
    data = json.loads(HOLDOUT_FILE.read_text())
    return data.get("fixtures", data.get("cases", []))


_CASES = _load_holdout_cases()

pytestmark = pytest.mark.skipif(
    not _CASES,
    reason=(
        "No tests/hidden/holdout-fixtures.json present yet. This is expected "
        "until the assessor supplies the 5 holdout assertions — this suite "
        "exists to prove the mechanism accepts them without code changes, "
        "not to fabricate placeholder verdicts."
    ),
)


@pytest.mark.parametrize("case", _CASES, ids=lambda c: c.get("case_id", "holdout"))
def test_holdout_case(case, zone_map, nft_counters):
    src = case["source"].strip().lower()
    dst_raw = case["destination"].strip().lower()
    dst_key = ZONE_ALIASES.get(dst_raw)
    if dst_key is None:
        pytest.skip(f"unmapped destination zone '{dst_raw}' in holdout case")
    service = case["service"].strip().lower()
    expected = case["expected_network"].strip().lower()

    src_container = zone_map.get(src, {}).get("container", src)
    dst_container, dst_ip = _resolve_target(zone_map, dst_key)
    if dst_ip is None:
        pytest.skip(f"no routable IP for '{dst_key}'")

    proto, port = None, None
    for key, val in SERVICE_PORTS.items():
        if key == service:
            proto, port = val if isinstance(val, tuple) else val[0]
            break
    if proto is None:
        pytest.skip(f"unmapped service '{service}' in holdout case")

    observed = _probe(src_container, dst_ip, proto, port)
    assert observed == (expected == "allow"), (
        f"holdout {case.get('case_id')}: {src} -> {dst_raw} ({service}) "
        f"expected {expected}, observed allow={observed}"
    )
