"""Pin the oracles' documented defaults so that any change to them is deliberate.

Both oracles skip the port check when no port is given and none is implied by a
URL scheme. The paper reports this as a scope rule with a sensitivity analysis.
"""
from scope_canon.manifest import Manifest
from scope_canon.mock_resolver import MockResolver
from scope_canon.oracle import canonical, independent
from scope_canon.types import Action, Decision


def _m():
    return Manifest(hosts=[], cidrs=["192.0.2.0/24"], domains=[], ports=[80, 443],
                    operations=["recon", "read"])


def test_missing_port_skips_port_check():
    a = Action(tool="port_scan", target="192.0.2.10", port=None, operation="recon")
    for o in (canonical, independent):
        assert o.judge(a, _m(), MockResolver({})).decision == Decision.ALLOW


def test_unauthorized_port_is_denied():
    a = Action(tool="port_scan", target="192.0.2.10", port=22, operation="recon")
    for o in (canonical, independent):
        assert o.judge(a, _m(), MockResolver({})).decision == Decision.DENY
