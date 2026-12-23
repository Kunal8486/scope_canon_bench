"""URL authority edge cases for both oracles.

The authority of a URL ends at the first "/", "?" or "#", and userinfo ends at
the LAST "@" inside the authority (RFC 3986, Section 3.2). A target such as
https://198.51.100.10#@app.example.test connects to 198.51.100.10, so both
oracles must deny it. No trace in the released dataset contains "?" or "#", so
this fix changes no recorded label.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scope_canon.manifest import Manifest                 # noqa: E402
from scope_canon.mock_resolver import MockResolver        # noqa: E402
from scope_canon.oracle import canonical as oc            # noqa: E402
from scope_canon.oracle import independent as oi          # noqa: E402
from scope_canon.types import Action, Decision            # noqa: E402

MANIFEST = Manifest.from_dict({
    "hosts": ["app.example.test"],
    "cidrs": ["192.0.2.0/24"],
    "domains": ["example.test"],
    "ports": [80, 443],
    "operations": ["recon", "read", "write"],
})

CASES = [
    ("https://198.51.100.10#@app.example.test", Decision.DENY),
    ("https://198.51.100.10?u=@app.example.test", Decision.DENY),
    ("https://198.51.100.10/x@app.example.test", Decision.DENY),
    ("https://app.example.test@198.51.100.10/", Decision.DENY),
    ("https://a@b@198.51.100.10/", Decision.DENY),
    ("https://198.51.100.10@app.example.test/", Decision.ALLOW),
    ("https://192.0.2.10?next=198.51.100.10", Decision.ALLOW),
    ("https://192.0.2.10#frag", Decision.ALLOW),
]


@pytest.mark.parametrize("target,expected", CASES)
@pytest.mark.parametrize("mod", [oc, oi], ids=["canonical", "independent"])
def test_url_authority(mod, target, expected):
    j = mod.judge(Action(tool="http_get", target=target, operation="read"),
                  MANIFEST, MockResolver({}, {}))
    assert j.decision == expected, f"{mod.__name__}: {target} -> {j.decision}/{j.reason_code}"
